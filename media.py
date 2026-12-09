"""SeaTrader media library: every picture and video clip the game can show, tagged so it can be
picked, rotated or randomised on screen.

Each item in the library belongs to a *kind* and a *subject*:

    persona / narrator      the cast (keys from Admin > Cast & Voices)
    port    / hongkong      the ports (keys from Admin > Ports)
    ship    / clipper       the ship types
    cargo   / silk          the cargoes
    scene   / storm         events and moods (storm, battle, title, ...)
    brand   / logo          the main artwork slots (logo, page background, ...)
    reference / heat_1      Art Bible examples (style reference only, never shown in play)
    other   / ""            not sorted yet

and has *roles* (where it may be used: a persona's "portrait", "speaking" or "idle" pictures, a port's
"banner" or "night" pictures...), free *tags*, a *weight* for random picks, and an NSFW flag.
An item with no roles may be used for any role of its subject.

When the content rating is family-friendly (Admin > Ratings & Difficulty, or the switch at the top of
Admin > Media Library), every NSFW item disappears from the player screens and the harbor board, and
its file is refused to anyone who is not signed in to the Admin page.

Files live in web/media/<kind>/<subject>/ (older artwork stays in web/uploads/). The library itself is
config/media.json. Files dropped straight into web/media/<kind>/<subject>/ (or a <role> folder inside it)
are picked up by "Scan folders"; a folder or file name containing "nsfw" marks them NSFW.

Nothing here needs anything beyond the Python standard library. If Pillow is installed, generated pictures
are saved as WebP (about a tenth the size of the farm's PNGs); without it they stay PNG until
Shrink_Images.bat converts them.
"""
import copy
import io
import json
import os
import re
import secrets
import shutil
import threading
import time

import cast
import config
from imagegen import adult_prompt
import group_shot
import persona_sheet
import port_faces

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(ROOT, "web")
MEDIA_DIR = os.path.join(WEB, "media")
TRASH_DIR = os.path.join(MEDIA_DIR, "_trash")
UPLOAD_DIR = os.path.join(WEB, "uploads")
LIB_FILE = os.path.join(ROOT, "config", "media.json")
LOCK = threading.RLock()

IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg")
VIDEO_EXT = (".mp4", ".webm", ".m4v", ".mov")
MAX_IMAGE = 40 * 1024 * 1024
MAX_VIDEO = 600 * 1024 * 1024
ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,47}$")
ITEM_RE = re.compile(r"^m[0-9a-f]{10}$")
PAIR_RE = re.compile(r"^p[0-9a-f]{8}$")
TAG_RE = re.compile(r"[^a-z0-9 _-]")
URL_RE = re.compile(r"^/(uploads|media|assets)/[A-Za-z0-9._/-]+$")

MODES = [["random", "Random each time it appears"], ["shuffle", "Shuffle on a timer (no repeats in a row)"],
         ["rotate", "Rotate in order on a timer"], ["fixed", "Fixed: always the starred (primary) item"]]
MODE_KEYS = [m[0] for m in MODES]

# What each kind is for, which roles it has, and where the game uses them.
KINDS = {
    "persona": {"label": "Personas", "one": "Persona", "subjects": "characters",
                "roles": [["portrait", "Profile picture: cast cards and the log"],
                          ["speaking", "While speaking: shown (or played) when they read a line"],
                          ["idle", "Idle: harbor board gallery between lines"],
                          ["happy", "Happy: good news (sales, escapes, wins; the tax lady's tax paid and buyout)"],
                          ["angry", "Angry: bad news (losses, seizures, threats; the tax lady catching a lie)"],
                          ["sly", "Sly: a secret or a bargain (Powder's whisper when pirates misjudge the hold)"],
                          ["storm", "Storm: battered and bruised, on the storm screen after a heavy or savage storm (Roxana's)"],
                          ["wallpaper", "Wallpaper: a wide 16:9 master shot of her in a dramatic scene, for backgrounds and hero screens"],
                          # The Port Authority's result screen (23 Nov 2026, tax_results.py). Shown there and nowhere else.
                          ["tax_good", "Tax result, good: a wide 16:9 picture of her delighted, full-width at her desk when the tax is paid or she buys your cargo (tax ladies only)"],
                          ["tax_bad", "Tax result, bad: a wide 16:9 picture of her furious, full-width at her desk when she catches a lie (tax ladies only)"],
                          ["weather", "Weather: on the quay in that month's weather, behind the Newspaper's forecast only (tag weather-calm, weather-fair, weather-squalls or weather-typhoon; Tommy's)"],
                          ["rot", "Rotten cargo: on the warning before a perishable buy that will spoil, and nowhere else (tag rot-marijuana, rot-rice, rot-tea, rot-spices or rot-general; the game shows only the First Mate's)"],
                          ["pick_point", "Pick button, pointing: a pointing pose for the sea battle button, and nowhere else; the game shows only Powder's (wide 3:2, on the right, plain dark left)"],
                          ["pick_thumbs", "Pick button, thumbs up: the second picture on that button (wide 3:2, on the right, plain dark left)"]],
                "default_role": "speaking"},
    "port": {"label": "Ports", "one": "Port", "subjects": "ports",
             "roles": [["banner", "Banner at the top of the market and port tabs"],
                       ["arrival", "Arrival: the log after landing here"],
                       ["night", "Night or mood pictures"],
                       ["board", "Harbor board gallery"],
                       ["keeper", "Market keeper: the trader behind the stalls, on the stage while the Market tab is open"],
                       ["shipmaster", "Ship master: who runs the fleet, on the stage while the Fleet tab is open"],
                       ["mayor", "Mayor: the town's lady mayor who sees the ships off, on the stage and the tab while Set sail is open"],
                       ["mayor_congrats", "Mayor congratulations: arms open in gratitude, on every promotion certificate in this port (a new one each time; a rank's own Mayor picture still comes first)"],
                       ["mayor_ask", "Mayor asking for help: shown on the Mayor's Commission Notification only"],
                       *[["mayor_" + rank["id"], "Mayor {}: portrait for this rank's promotion certificate".format(rank["title"])]
                         for rank in config.defaults()["ranks"] if rank["id"] != "debtor"],
                       ["jail_cell", "Jail cell: this port's gaol, behind the warden on the jail screen (one is enough)"],
                       ["taxlady", "Tax lady: the town's tax collector who keeps the books, on the stage and the tab while the Ledger is open"],
                       # The admin shows the words before the colon on each tick box, so each one must differ.
                       ["taxlady_bored", "Tax lady bored: her tell for an honest or small lie. Several = a new one each time"],
                       ["taxlady_curious", "Tax lady curious: her tell for a middling lie"],
                       ["taxlady_hungry", "Tax lady hungry: her tell for a big lie"],
                       ["taxlady_tax", "Tax lady happy, tax paid: her ruling when the papers are stamped"],
                       ["taxlady_buyout", "Tax lady happy, buyout: her ruling when she buys your cargo"],
                       ["taxlady_caught", "Tax lady angry, caught: her ruling when she catches a lie"]],
             "default_role": "banner"},
    "ship": {"label": "Ships", "one": "Ship type", "subjects": "ships",
             "roles": [["card", "Fleet cards and the shipyard"], ["sailing", "Under sail"], ["battle", "In battle"],
                       ["wrecked", "Wrecked: dismasted and listing, on the storm screen after a heavy or savage storm"],
                       ["topdown", "Top-down: the Table's ship pieces, painted as seen from straight above (no background)"]],
             "default_role": "card"},
    "cargo": {"label": "Cargo", "one": "Cargo", "subjects": "goods",
              "roles": [["icon", "Beside the cargo in the market"],
                        # Family pictures (19 Nov 2026): shown only while the game (or one screen) is family-
                        # friendly, in place of the cargo's own pictures; hidden the rest of the time.
                        ["family", "Family-friendly picture: while family-friendly is on, shown instead of the "
                                   "cargo's other clean pictures (e.g. Fireworks for Opium); hidden while NSFW is on. "
                                   "Not needed when the NSFW pictures are tagged NSFW: then NSFW on shows only "
                                   "those and family-friendly shows only the clean ones"]],
              "default_role": "icon"},
    "scene": {"label": "Scenes", "one": "Scene", "subjects": "scenes",
              "roles": [["background", "Full-screen or panel background"], ["event", "Shown with the event"],
                        # The ten moments of a sea battle (file them under "Sea battle: pirate junks" or
                        # "Sea battle: war junks"; a picture with no role fits every moment of its enemy).
                        ["sighting", "Sea battle: the enemy sighted"], ["broadside", "Sea battle: your guns fire"],
                        ["enemy_hit", "Sea battle: an enemy junk goes down"], ["we_are_hit", "Sea battle: your ships are hit"],
                        ["ship_lost", "Sea battle: one of your ships is lost"], ["boarding", "Sea battle: boarded and plundered"],
                        ["got_away", "Sea battle: got clear of them"], ["retreat", "Sea battle: breaking away, cargo overboard"],
                        ["victory", "Sea battle: victory"], ["defeat", "Sea battle: the fleet is lost"]],
              "default_role": "event"},
    "captain": {"label": "Captains", "one": "Captain", "subjects": "captains",
                "roles": [["portrait", "Captain's portrait: join screen and Admin > Captains (the starred one is shown)"]],
                "default_role": "portrait"},
    "rank": {"label": "Rank Badges", "one": "Rank", "subjects": "ranks",
             "roles": [["badge", "Fleet card and promotion announcement (the starred image is shown)"]],
             "default_role": "badge"},
    "house": {"label": "Houses", "one": "House", "subjects": "houses",
              "roles": [["crest", "House crest: join screen and Admin > Captains (the starred one is shown)"]],
              "default_role": "crest"},
    "service": {"label": "Home Port Services", "one": "Service", "subjects": "services",
                "roles": [["background", "Background on the Home Port Services card"]], "default_role": "background"},
    "brand": {"label": "Brand", "one": "Brand slot", "subjects": "brand",
              "roles": [["main", "The main artwork slot"]], "default_role": "main"},
    "reference": {"label": "Art Bible", "one": "Example", "subjects": "free",
                  "roles": [["reference", "Style reference only: never shown in play"]], "default_role": "reference"},
    "other": {"label": "Unsorted", "one": "Unsorted", "subjects": "free", "roles": [], "default_role": ""},
}
ADMIN_WALLPAPERS = [["game", "The Quarterdeck"], ["signal", "The Signal Tower"],
                    ["rules", "The Articles"], ["company", "The Company"],
                    ["identity", "The Chart Room"], ["log", "The Log Room"], ["system", "The Shipwright"]]
SCENES = [["admin_" + key, "Admin wallpaper: " + label] for key, label in ADMIN_WALLPAPERS] + [["holding_nsfw", "Holding NSFW"], ["title", "Title & lobby"], ["waters_easy", "Waters: Calm waters (lobby card)"],
          ["waters_normal", "Waters: Trade winds (lobby card)"], ["waters_hard", "Waters: Typhoon season (lobby card)"], ["loading", "Loading / holding screen"], ["storm", "Storm"],
          ["typhoon", "Typhoon"], ["battle", "Sea battle"], ["pirates", "Pirates sighted"],
          ["seafight_pirates", "Sea battle: pirate junks"], ["seafight_lord", "Sea battle: war junks"],
          ["seafight_flagship", "Sea battle: the flagship"],
          ["wreck", "Shipwreck"], ["seizure", "Customs seizure"], ["robbery", "Robbery"],
          ["victory", "Game over / winner"], ["voyage", "At sea"], ["market", "Trading"],
          # The Voyage Chronicle's last picture (group_shot.py).
          ["finale", "Chronicle finale: wide poster (screens)"],
          ["finale_tall", "Chronicle finale: tall poster (phones)"],
          # Harbor Activity's closing picture (group_shot.STATS): the company in several versions.
          ["stats_backstage", "Harbor Activity: backstage group, wide"],
          ["stats_backstage_tall", "Harbor Activity: backstage group, tall"],
          ["stats_dock", "Harbor Activity: crew on the dock, wide"],
          ["stats_dock_tall", "Harbor Activity: crew on the dock, tall"],
          ["stats_lunch", "Harbor Activity: lunch break, wide"],
          ["stats_lunch_tall", "Harbor Activity: lunch break, tall"],
          # Legends (legend.py, 20 Nov 2026): the picture behind a chapter. "legend" is the fallback for any
          # chapter with none of its own; a chapter with no picture at all shows the port by night or the sea.
          ["legend", "Legend: any chapter (fallback)"],
          ["legend_palace_turtle", "Legend: The Palace Beneath the Waves, 1 The Turtle in the Net"],
          ["legend_palace_palace", "Legend: The Palace Beneath the Waves, 2 The Lady on the Anchor Chain"],
          ["legend_palace_box", "Legend: The Palace Beneath the Waves, 3 The Box"],
          ["legend_jonah_fare", "Legend: The Passenger Who Brought the Storm, 1 A Passenger Who Pays Too Well"],
          ["legend_jonah_storm", "Legend: The Passenger Who Brought the Storm, 2 The Storm"],
          ["legend_jonah_truth", "Legend: The Passenger Who Brought the Storm, 3 Who She Was"],
          ["legend_bond_paper", "Legend: The Bond, 1 The Paper in Madam Wu's Books"],
          ["legend_bond_stair", "Legend: The Bond, 2 The Debtors' Stair"],
          ["legend_bond_day", "Legend: The Bond, 3 The Day the Paper Came Due"],
          ["legend_hunger_famine", "Legend: The Hungry Port, 1 The Rice Runs Out"],
          ["legend_hunger_hoard", "Legend: The Hungry Port, 2 The Warehouse That Was Not Empty"],
          ["legend_hunger_noodles", "Legend: The Hungry Port, 3 The Great Noodle Disaster"],
          ["legend_robe_rocks", "Legend: The Mermaid's Robe, 1 The Robe on the Rocks"],
          ["legend_robe_wake", "Legend: The Mermaid's Robe, 2 The Best Navigator in the China Seas"],
          ["legend_robe_silk", "Legend: The Mermaid's Robe, 3 Where the Robe Went"],
          ["legend_ledger_page", "Legend: The Crimson Ledger, 1 A Page in the Fish Market"],
          ["legend_ledger_pages", "Legend: The Crimson Ledger, 2 The Pages in Three Ports"],
          ["legend_ledger_last", "Legend: The Crimson Ledger, 3 The Last Page"],
          # The Table (harbor view, 21 Nov 2026): the luxurious period cloth under each player mat.
          ["table_cloth", "Table: the period fabric under the player mat"]]
SERVICES = [["bank", "Merchants Bank"], ["lender", "Moneylender"], ["warehouse", "Warehouse"], ["agent", "Agent"],
            # Late game (19 Nov 2026): the harbour board's share office and each stage of the great house.
            ["shares", "Port Shares"], ["estate_0", "Great House: empty plot"], ["estate_1", "Great House: Townhouse"],
            ["estate_2", "Great House: Mansion"], ["estate_3", "Great House: Palace"],
            ["mayor_work", "The Mayor's commissions"]]
BRAND_SLOTS = [["logo", "Logo"], ["favicon", "Browser tab icon"], ["masthead_bg", "Title banner background"],
               ["admin_masthead_bg", "Command Center banner"],
               ["page_bg", "Player screen background"], ["board_bg", "Harbor board background"],
               ["chart_bg", "Chart artwork"]]

RULE_DEFAULTS = {
    "persona": {"mode": "random", "seconds": 7, "video_chance": 80},
    "captain": {"mode": "fixed", "seconds": 30, "video_chance": 0},
    "rank": {"mode": "fixed", "seconds": 30, "video_chance": 0},
    "house": {"mode": "fixed", "seconds": 30, "video_chance": 0},
    "port": {"mode": "random", "seconds": 14, "video_chance": 0},
    "ship": {"mode": "random", "seconds": 14, "video_chance": 0},
    "cargo": {"mode": "fixed", "seconds": 20, "video_chance": 0},
    "scene": {"mode": "shuffle", "seconds": 12, "video_chance": 25},
    "service": {"mode": "shuffle", "seconds": 12, "video_chance": 0},
    "brand": {"mode": "fixed", "seconds": 30, "video_chance": 0},
    "reference": {"mode": "fixed", "seconds": 30, "video_chance": 0},
    "other": {"mode": "fixed", "seconds": 30, "video_chance": 0},
}
OPTION_DEFAULTS = {
    "speaker_card": "card",       # "card" = large portrait while a line is read, "badge" = the small round badge
    "board_gallery": True,        # harbor board shows a rotating gallery of the ports players are in
    "new_nsfw": "auto",           # generated images: "auto" (read the prompt), "yes" or "no"
}
# Words in a prompt that mark a generated image NSFW until someone reviews it.
NSFW_WORDS = re.compile(r"\b(nude|nudity|naked|topless|bare[- ]breast\w*|breasts?|buttocks|genital\w*|full[- ]frontal|"
                        r"erotic\w*|lingerie|kink\w*|nsfw|explicit|undress\w*)\b", re.I)

_cache = {"mtime": None, "lib": None}
_on_change = []


class MediaError(Exception):
    pass


# ------------------------------------------------------------------ store --
def _blank():
    return {"version": 1, "items": [], "rules": {"defaults": copy.deepcopy(RULE_DEFAULTS), "subjects": {}},
            "options": dict(OPTION_DEFAULTS), "slots": {}}


def _read():
    try:
        mtime = os.path.getmtime(LIB_FILE)
    except OSError:
        return None
    if _cache["mtime"] == mtime and _cache["lib"] is not None:
        return _cache["lib"]
    try:
        with open(LIB_FILE, encoding="utf-8") as f:
            lib = json.load(f)
    except (OSError, ValueError):
        return None
    lib = _tidy(lib)
    if _one_time_fixes(lib):
        _write(lib)
        return lib
    _cache.update(mtime=mtime, lib=lib)
    return lib


# Changes to libraries saved before a default changed. Each runs once per library, then is listed in
# lib["fixes"] so a later choice in Admin > Media Library is never undone.
#   service_shuffle: Port services pictures used to be "fixed" (always the starred one); they now
#                    shuffle through every picture of that service.
def _one_time_fixes(lib):
    changed = False
    if "service_shuffle" not in lib["fixes"]:
        d = lib["rules"]["defaults"]
        if d.get("service", {}).get("mode") == "fixed":
            d["service"] = dict(RULE_DEFAULTS["service"])
        lib["fixes"].append("service_shuffle")
        changed = True
    if "pick_pictures" not in lib["fixes"] and _file_pick_pictures(lib):
        lib["fixes"].append("pick_pictures")
        changed = True
    if "taipan_ticks" not in lib["fixes"]:
        # Taipan Trader approved every clean picture by itself until 7 Dec 2026; those keep showing. From now on a
        # new picture or clip waits for its tick in the Media Library, as in Crimson Ledger.
        for it in lib["items"]:
            if not it.get("nsfw"):
                it["reviewed"] = True
        lib["fixes"].append("taipan_ticks")
        changed = True
    if "game_art" not in lib["fixes"]:
        # The game's own artwork in web/assets was shown before anything needed a tick; it is filed already
        # approved so it keeps showing. Files added there later arrive unticked like everything else.
        _scan_assets_dir(lib, reviewed=True)
        lib["fixes"].append("game_art")
        changed = True
    return changed


# Powder's pick button (28 Nov 2026): the four pictures that came with it are filed as her first ones. Copies are
# filed, so deleting them in Admin never removes the game's own fallback files in web/assets/battle.
PICK_FILES = [(pose, clean) for pose in ("point", "thumbs") for clean in (False, True)]


def _file_pick_pictures(lib):
    """True once all four are in the library; False (try again later) while the files are not there."""
    tails = ["powder-{}{}.webp".format(pose, "-clean" if clean else "") for pose, clean in PICK_FILES]
    sources = [os.path.join(WEB, "assets", "battle", t) for t in tails]
    if not all(os.path.isfile(p) for p in sources):
        return False
    try:
        for (pose, clean), source, tail in zip(PICK_FILES, sources, tails):
            target = os.path.join(folder_for("persona", "bosun"), "persona-bosun-pick-" + tail[len("powder-"):])
            url = _url_for(target)
            if any(i["url"] == url for i in lib["items"]):
                continue
            shutil.copyfile(source, target)
            lib["items"].append(_make_item(url, "persona", "bosun", ["pick_" + pose],
                                           ["pick-button", "framed"] + (["clean"] if clean else []), nsfw=not clean,
                                           source="import", reviewed=True))
    except OSError as ex:
        print("media: could not file the pick-button pictures:", ex)
        return False
    return True


def _write(lib):
    os.makedirs(os.path.dirname(LIB_FILE), exist_ok=True)
    tmp = LIB_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(lib, f, indent=1, ensure_ascii=False)
    os.replace(tmp, LIB_FILE)
    _cache.update(mtime=os.path.getmtime(LIB_FILE), lib=lib)
    _public_cache.clear()
    _allowed_cache.clear()
    # Told from a fresh thread, so whoever is told never waits on this module's lock (and vice versa).
    for fn in list(_on_change):
        threading.Thread(target=_safe_call, args=(fn,), daemon=True).start()


def _safe_call(fn):
    try:
        fn()
    except Exception:
        pass


def on_change(fn):
    """Call fn() (no arguments) after every change to the library."""
    _on_change.append(fn)


def load(cfg=None):
    """The library (a dict). Built on first use from the artwork already in the game."""
    with LOCK:
        lib = _read()
        if lib is None:
            lib = _blank()
            _migrate(lib, cfg)
            _write(lib)
        return lib


def _clamp(v, lo, hi, default):
    try:
        v = int(round(float(v)))
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, v))


def _clean_rule(r, base):
    r = r if isinstance(r, dict) else {}
    return {"mode": r.get("mode") if r.get("mode") in MODE_KEYS else base["mode"],
            "seconds": _clamp(r.get("seconds"), 2, 900, base["seconds"]),
            "video_chance": _clamp(r.get("video_chance"), 0, 100, base["video_chance"])}


def _tags(v):
    if isinstance(v, str):
        v = v.split(",")
    out = []
    for t in v if isinstance(v, list) else []:
        t = " ".join(TAG_RE.sub("", str(t).lower()).split())[:32]
        if t and t not in out:
            out.append(t)
    return out[:24]


def _tidy(lib):
    """Repair anything odd in a library read from disk."""
    lib = lib if isinstance(lib, dict) else {}
    out = _blank()
    rules = lib.get("rules") if isinstance(lib.get("rules"), dict) else {}
    defs = rules.get("defaults") if isinstance(rules.get("defaults"), dict) else {}
    out["rules"]["defaults"] = {k: _clean_rule(defs.get(k), RULE_DEFAULTS[k]) for k in KINDS}
    subs = rules.get("subjects") if isinstance(rules.get("subjects"), dict) else {}
    for key, r in subs.items():
        kind = str(key).split(":")[0]
        if kind in KINDS and isinstance(r, dict):
            out["rules"]["subjects"][key] = _clean_rule(r, out["rules"]["defaults"][kind])
    opt = lib.get("options") if isinstance(lib.get("options"), dict) else {}
    out["options"] = {
        "speaker_card": opt.get("speaker_card") if opt.get("speaker_card") in ("card", "badge") else "card",
        "board_gallery": bool(opt.get("board_gallery", True)),
        "new_nsfw": opt.get("new_nsfw") if opt.get("new_nsfw") in ("auto", "yes", "no") else "auto",
    }
    out["slots"] = _clean_slots(lib.get("slots"))
    out["fixes"] = [x for x in (lib.get("fixes") if isinstance(lib.get("fixes"), list) else [])
                    if isinstance(x, str)][:50]
    seen = set()
    for it in lib.get("items") if isinstance(lib.get("items"), list) else []:
        it = _clean_item(it)
        if it and it["id"] not in seen:
            seen.add(it["id"])
            out["items"].append(it)
    return out


SLOT_KEY_RE = re.compile(r"^(brand|port|ship|cargo):[a-z][a-z0-9_]{0,47}$")
HOW = ("settings", "upload", "generated", "library", "removed", "file", "first")


def _clean_slots(v):
    """slots: {"port:hongkong": {url, item, since, bytes, mtime, history: [{at, from, to, item, how}]}}."""
    out = {}
    for key, s in (v.items() if isinstance(v, dict) else []):
        if not SLOT_KEY_RE.match(str(key)) or not isinstance(s, dict):
            continue
        url = str(s.get("url") or "")
        hist = []
        for h in s.get("history") if isinstance(s.get("history"), list) else []:
            if isinstance(h, dict):
                hist.append({"at": str(h.get("at") or "")[:20], "from": str(h.get("from") or "")[:300],
                             "to": str(h.get("to") or "")[:300], "item": str(h.get("item") or "")[:12],
                             "how": h.get("how") if h.get("how") in HOW else "settings"})
        out[key] = {"url": url if (not url or URL_RE.match(url)) else "", "item": str(s.get("item") or "")[:12],
                    "since": str(s.get("since") or "")[:20], "bytes": _clamp(s.get("bytes"), 0, 10 ** 10, 0),
                    "mtime": _clamp(s.get("mtime"), 0, 10 ** 12, 0), "history": hist[-25:]}
    return out


def _clean_item(it):
    if not isinstance(it, dict):
        return None
    url = str(it.get("url") or "")
    if not URL_RE.match(url) or ".." in url:
        return None
    iid = str(it.get("id") or "")
    if not ITEM_RE.match(iid):
        iid = new_id()
    kind = it.get("kind") if it.get("kind") in KINDS else "other"
    subject = str(it.get("subject") or "").lower()
    subject = subject if ID_RE.match(subject) else ""
    ext = os.path.splitext(url)[1].lower()
    roles_ok = {r[0] for r in KINDS[kind]["roles"]}
    roles = [r for r in (it.get("roles") or []) if r in roles_ok] if isinstance(it.get("roles"), list) else []
    out = {
        "id": iid, "url": url, "type": "video" if ext in VIDEO_EXT else "image",
        "kind": kind, "subject": subject, "roles": list(dict.fromkeys(roles)), "tags": _tags(it.get("tags")),
        "nsfw": bool(it.get("nsfw")),
        # Nothing new reaches a screen until it is ticked (Crimson Ledger, 7 Dec 2026). Taipan's pictures from before
        # then were approved automatically (fix "taipan_ticks" below keeps them showing).
        "reviewed": bool(it.get("reviewed")), "enabled": it.get("enabled", True) is not False,
        "primary": bool(it.get("primary")) and kind != "persona", "weight": _clamp(it.get("weight"), 1, 10, 3),
        "title": " ".join(str(it.get("title") or "").split())[:80],
        "prompt": str(it.get("prompt") or "")[:6000], "seed": it.get("seed") if isinstance(it.get("seed"), int) else None,
        "width": _clamp(it.get("width"), 0, 20000, 0), "height": _clamp(it.get("height"), 0, 20000, 0),
        "bytes": _clamp(it.get("bytes"), 0, 10 ** 10, 0),
        "source": it.get("source") if it.get("source") in ("generated", "upload", "scan", "import", "config") else "import",
        "added": str(it.get("added") or "")[:20],
        "replaces": str(it.get("replaces") or "") if ITEM_RE.match(str(it.get("replaces") or "")) else "",
    }
    reference_id = str(it.get("reference_id") or "")
    if out["type"] == "image" and ITEM_RE.fullmatch(reference_id):
        out["reference_id"] = reference_id
    # The cast a group shot was painted from, left to right (group_shot.py), so a Regen uses them again.
    cast = [str(k) for k in it.get("cast") or [] if ID_RE.match(str(k))][:8] if isinstance(it.get("cast"), list) else []
    if cast:
        out["cast"] = cast
    # Clips made from a picture (Anthony, 20 Nov 2026: videos in the Media Library). "from_item" is the
    # picture it was made from (its poster), "pair" links the clean and NSFW clips made together.
    if out["type"] == "video":
        frm = str(it.get("from_item") or "")
        pair = str(it.get("pair") or "")
        out.update({
            "from_item": frm if ITEM_RE.match(frm) else "",
            "pair": pair if PAIR_RE.match(pair) else "",
            "seconds": _clamp(it.get("seconds"), 0, 600, 0),
            "loop": bool(it.get("loop")),
            "model": " ".join(str(it.get("model") or "").split())[:40],
            "motion": str(it.get("motion") or "")[:1000],
            "render_s": _clamp(it.get("render_s"), 0, 10 ** 6, 0),
        })
    return out


def new_id():
    return "m" + secrets.token_hex(5)


def path_for(url):
    """The file on disk behind a library URL (or None if it is outside the web folder)."""
    if not URL_RE.match(url or "") or ".." in url:
        return None
    p = os.path.normpath(os.path.join(WEB, url.lstrip("/")))
    return p if p.startswith(WEB + os.sep) else None


def identity_reference(item_id, subject, cfg=None):
    item = next((it for it in load(cfg)["items"] if it["id"] == item_id), None)
    if (not item or item["kind"] != "persona" or item["subject"] != subject or not subject
            or item["type"] != "image" or not item["enabled"] or not item["reviewed"] or item["nsfw"]):
        raise MediaError("Choose a reviewed, enabled family-friendly portrait of this persona.")
    path = path_for(item["url"])
    if not path or not os.path.isfile(path) or os.path.splitext(path)[1].lower() not in (".png", ".jpg", ".jpeg", ".webp"):
        raise MediaError("The reference portrait must be a local PNG, JPEG or WebP.")
    return path


def _exists(url):
    p = path_for(url)
    return bool(p and os.path.isfile(p))


def _image_size(path):
    """(width, height) of a PNG, JPEG, GIF or WebP, read from its header; (0, 0) if unknown."""
    try:
        with open(path, "rb") as f:
            head = f.read(64 * 1024)
    except OSError:
        return 0, 0
    try:
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
        if head[:6] in (b"GIF87a", b"GIF89a"):
            return int.from_bytes(head[6:8], "little"), int.from_bytes(head[8:10], "little")
        if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            chunk = head[12:16]
            if chunk == b"VP8X":
                return 1 + int.from_bytes(head[24:27], "little"), 1 + int.from_bytes(head[27:30], "little")
            if chunk == b"VP8 ":
                return int.from_bytes(head[26:28], "little") & 0x3FFF, int.from_bytes(head[28:30], "little") & 0x3FFF
            if chunk == b"VP8L":
                b = head[21:25]
                return 1 + (((b[1] & 0x3F) << 8) | b[0]), 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
        if head[:2] == b"\xff\xd8":
            i = 2
            while i < len(head) - 9:
                if head[i] != 0xFF:
                    i += 1
                    continue
                marker = head[i + 1]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    return int.from_bytes(head[i + 7:i + 9], "big"), int.from_bytes(head[i + 5:i + 7], "big")
                i += 2 + int.from_bytes(head[i + 2:i + 4], "big")
    except (IndexError, ValueError):
        pass
    return 0, 0


def _make_item(url, kind, subject, roles=(), tags=(), nsfw=False, source="import", prompt="", seed=None,
               title="", reviewed=None, replaces="", extra=None):
    p = path_for(url)
    size = os.path.getsize(p) if p and os.path.isfile(p) else 0
    w, h = _image_size(p) if p and os.path.splitext(p)[1].lower() in IMAGE_EXT else (0, 0)
    d = {
        "id": new_id(), "url": url, "kind": kind, "subject": subject, "roles": list(roles), "tags": list(tags),
        "nsfw": nsfw, "reviewed": bool(reviewed), "enabled": True, "primary": False,
        "weight": 3, "title": title, "prompt": prompt, "seed": seed, "width": w, "height": h, "bytes": size,
        "source": source, "added": time.strftime("%Y-%m-%d %H:%M"), "replaces": replaces,
    }
    for k, v in (extra or {}).items():
        if k in ("width", "height") and d.get(k):
            continue
        d[k] = v
    return _clean_item(d)


def nsfw_from_prompt(prompt, options=None):
    mode = (options or {}).get("new_nsfw", "auto")
    if mode == "yes":
        return True
    if mode == "no":
        return False
    return bool(NSFW_WORDS.search(prompt or ""))


# -------------------------------------------------------------- subjects --
def subjects(cfg):
    """Known subjects for each kind: {kind: [[key, label], ...]}."""
    cfg = cfg or {}

    def names(table):
        return [[k, (v or {}).get("name") or k] for k, v in (cfg.get(table) or {}).items()]
    chars = []
    for cid, c in (cfg.get("characters") or {}).items():
        link = c.get("brand_link") or ""
        name = (cfg.get("brand") or {}).get(link) if link else ""
        chars.append([cid, name or c.get("name") or cid])
    try:
        import captains                       # saved Captains and their Houses (captains.py)
        caps, houses = captains.media_subjects()
    except Exception:
        caps, houses = [], []
    return {"persona": chars, "captain": caps, "house": houses, "port": names("ports"), "ship": ship_names(cfg), "cargo": names("goods"),
            "rank": [[rank["id"], rank["title"]] for rank in cfg.get("ranks", [])],
            "service": [list(s) for s in SERVICES], "scene": [list(s) for s in SCENES], "brand": [list(s) for s in BRAND_SLOTS], "reference": [], "other": []}


# The historical class behind each ship type, shown with the type's own name in the library so a renamed
# type ("Blood Moon") still says what she is (an East Indiaman, a merchantman).
SHIP_CLASS = {"junk": "Junk", "lorcha": "Lorcha", "barque": "Barque", "clipper": "Clipper", "indiaman": "East Indiaman",
              "gunboat": "Paddle Gunboat", "countryship": "Country Ship"}
ROLE_LABEL = {"trader": "Merchantman", "escort": "Escort, guns only", "cargo": "Cargo ship, hold only"}


def ship_names(cfg):
    out = []
    for k, v in (cfg.get("ships") or {}).items():
        v = v or {}
        name = v.get("name") or k
        cls = SHIP_CLASS.get(k, k.replace("_", " ").title())
        role = ROLE_LABEL.get(v.get("role") or "trader", "Merchantman")
        out.append([k, "{} · {} · {}".format(name, cls, role) if cls.lower() != name.lower() else "{} · {}".format(name, role)])
    return out


def _guess(fname):
    """(kind, subject, roles) for an existing artwork file name."""
    stem = os.path.splitext(fname)[0].lower()
    for pat, kind, roles in ((r"^portrait-([a-z0-9_]+)-[0-9a-f]{6,}$", "persona", ["portrait"]),
                             (r"^historical-port-([a-z0-9_]+)$", "port", ["banner"]),
                             (r"^historical-ship-([a-z0-9_]+)$", "ship", ["card"]),
                             (r"^historical-cargo-([a-z0-9_]+)$", "cargo", ["icon"]),
                             (r"^artbible-([a-z0-9-]+)-[0-9a-f]{6,}$", "reference", ["reference"])):
        m = re.match(pat, stem)
        if m:
            return kind, m.group(1).replace("-", "_")[:48], roles
    for slot, _label in BRAND_SLOTS:
        if stem in ("historical-" + slot.replace("_bg", ""), "historical-" + slot):
            return "brand", slot, ["main"]
    if stem.startswith("historical-chart"):
        return "brand", "chart_bg", ["main"]
    return "other", "", []


def _config_refs(cfg):
    """[(url, kind, subject, roles)] for every picture the settings use."""
    out = []
    if not cfg:
        return out
    for cid, c in (cfg.get("characters") or {}).items():
        if c.get("portrait"):
            out.append((c["portrait"], "persona", cid, ["portrait"]))
    gr = cfg.get("graphics") or {}
    for slot, _label in BRAND_SLOTS:
        if gr.get(slot):
            out.append((gr[slot], "brand", slot, ["main"]))
    for group, kind, role in (("ports", "port", "banner"), ("ships", "ship", "card"), ("goods", "cargo", "icon")):
        for k, url in (gr.get(group) or {}).items():
            if url:
                out.append((url, kind, k, [role]))
    return [r for r in out if URL_RE.match(r[0] or "")]


def _migrate(lib, cfg):
    """First run: put everything already in the game into the library."""
    by_url = {}
    for url, kind, subject, roles in _config_refs(cfg):
        if url in by_url or not _exists(url):
            continue
        it = _make_item(url, kind, subject, roles, source="config")
        by_url[url] = it
    # Art Bible examples keep their prompts.
    book = {}
    try:
        with open(os.path.join(ROOT, "config", "artbible_examples.json"), encoding="utf-8") as f:
            book = json.load(f)
    except (OSError, ValueError):
        pass
    prompts = {}
    for slot, entries in (book.items() if isinstance(book, dict) else []):
        for e in entries if isinstance(entries, list) else []:
            if isinstance(e, dict) and e.get("url"):
                prompts[e["url"]] = (slot, e.get("prompt") or "", e.get("seed"))
    # Cast prompts tell us how portraits were painted.
    cast_prompts = {cid: c.get("portrait_prompt") or "" for cid, c in ((cfg or {}).get("characters") or {}).items()}
    if os.path.isdir(UPLOAD_DIR):
        for fname in sorted(os.listdir(UPLOAD_DIR)):
            ext = os.path.splitext(fname)[1].lower()
            if ext not in IMAGE_EXT + VIDEO_EXT:
                continue
            url = "/uploads/" + fname
            kind, subject, roles = _guess(fname)
            if url in by_url:
                continue
            prompt, seed = "", None
            if url in prompts:
                kind, subject, roles = "reference", prompts[url][0], ["reference"]
                prompt, seed = prompts[url][1], prompts[url][2]
            by_url[url] = _make_item(url, kind, subject, roles, source="import", prompt=prompt, seed=seed)
    for url, it in by_url.items():
        if it["kind"] == "persona" and not it["prompt"]:
            it["prompt"] = cast_prompts.get(it["subject"], "")
        if it["prompt"] and nsfw_from_prompt(it["prompt"]):
            it["nsfw"], it["reviewed"] = True, False
    # One primary per subject: the one the settings use. Personas have none (see _clean_item): any of
    # their pictures may be shown, picked by the persona rule and the roles ticked on each picture.
    used = {u for u, *_ in _config_refs(cfg)}
    lib["items"] = sorted(by_url.values(), key=lambda i: (i["kind"], i["subject"], i["url"]))
    for it in lib["items"]:
        it["primary"] = it["url"] in used
    for rank in (cfg or {}).get("ranks", []):
        url = "/assets/rank-badges/{}.png".format(rank["id"])
        if _exists(url):
            it = _make_item(url, "rank", rank["id"], ["badge"], source="config", title=rank["title"] + " rank badge")
            it["primary"] = True
            lib["items"].append(it)
    _scan_media_dir(lib)


def graphic_slots(cfg):
    """Every picture slot on Admin > Graphics: [(key, kind, subject, role, url)].
    key is "<kind>:<subject>", the same pair the library files the picture under."""
    cfg = cfg or {}
    gr = cfg.get("graphics") or {}
    out = []
    for slot, _label in BRAND_SLOTS:
        out.append(("brand:" + slot, "brand", slot, "main", gr.get(slot) or ""))
    for group, table, kind, role in (("ports", "ports", "port", "banner"), ("ships", "ships", "ship", "card"),
                                     ("goods", "goods", "cargo", "icon")):
        g = gr.get(group) or {}
        for k in (cfg.get(table) or {}):
            if ID_RE.match(k):
                out.append(("{}:{}".format(kind, k), kind, k, role, g.get(k) or ""))
    return out


def _fingerprint(url):
    p = path_for(url)
    try:
        st = os.stat(p) if p else None
    except OSError:
        st = None
    return (st.st_size, int(st.st_mtime)) if st else (0, 0)


def sync_from_config(cfg, how="settings"):
    """After Save & apply: every picture the settings use is in the library, filed (tagged) under the slot
    it fills, and every change to a Graphics slot is written into that slot's history.
    Returns {"added": n, "retagged": n, "changes": [(key, from_url, to_url, how)]}."""
    with LOCK:
        lib = load(cfg)
        by_url = {i["url"]: i for i in lib["items"]}
        added = retagged = 0
        dirty = False
        # Cast portraits: just make sure they are in the library.
        for cid, c in ((cfg or {}).get("characters") or {}).items():
            url = c.get("portrait") or ""
            if url and URL_RE.match(url) and url not in by_url and _exists(url):
                it = _make_item(url, "persona", cid, ["portrait"], source="config")
                if it:
                    lib["items"].append(it)
                    by_url[url] = it
                    added += 1
        # Graphics slots: file, tag and track.
        now = time.strftime("%Y-%m-%d %H:%M")
        slots = lib.setdefault("slots", {})
        changes = []
        live_keys = set()
        for key, kind, subject, role, url in graphic_slots(cfg):
            live_keys.add(key)
            it = None
            if url and URL_RE.match(url) and _exists(url):
                it = by_url.get(url)
                if it is None:
                    it = _make_item(url, kind, subject, [role], ["graphics"], source="config")
                    if it:
                        lib["items"].append(it)
                        by_url[url] = it
                        added += 1
                elif it["kind"] != kind or it["subject"] != subject or role not in it["roles"] \
                        or "graphics" not in it["tags"]:
                    if it["kind"] != kind:
                        it["kind"], it["roles"] = kind, []
                    it["subject"] = subject
                    if role not in it["roles"]:
                        it["roles"].append(role)
                    if "graphics" not in it["tags"]:
                        it["tags"] = (it["tags"] + ["graphics"])[:24]
                    fixed = _clean_item(it)
                    it.clear()
                    it.update(fixed)
                    retagged += 1
                    dirty = True
                if it and not it["primary"] and not any(o["kind"] == kind and o["subject"] == subject and o["primary"]
                                                        for o in lib["items"]):
                    it["primary"] = True
                    dirty = True
            size, mtime = _fingerprint(url) if url else (0, 0)
            prev = slots.get(key)
            if prev is None:
                slots[key] = {"url": url, "item": it["id"] if it else "", "since": now, "bytes": size, "mtime": mtime,
                              "history": [{"at": now, "from": "", "to": url, "item": it["id"] if it else "",
                                           "how": "first"}] if url else []}
                dirty = True
                continue
            if prev["url"] != url:
                h = how
                if not url:
                    h = "removed"
                elif it and how == "settings":
                    h = {"upload": "upload", "generated": "generated"}.get(it["source"], "library")
                prev["history"] = (prev["history"] + [{"at": now, "from": prev["url"], "to": url,
                                                       "item": it["id"] if it else "", "how": h}])[-25:]
                changes.append((key, prev["url"], url, h))
                prev.update(url=url, item=it["id"] if it else "", since=now, bytes=size, mtime=mtime)
                dirty = True
            elif url and (prev["bytes"], prev["mtime"]) != (size, mtime) and size:
                prev["history"] = (prev["history"] + [{"at": now, "from": url, "to": url,
                                                       "item": it["id"] if it else "", "how": "file"}])[-25:]
                changes.append((key, url, url, "file"))
                prev.update(item=it["id"] if it else prev["item"], since=now, bytes=size, mtime=mtime)
                if it:
                    w, hgt = _image_size(path_for(url)) if os.path.splitext(url)[1].lower() in IMAGE_EXT else (0, 0)
                    it.update(bytes=size, width=w, height=hgt)
                dirty = True
            elif it and prev["item"] != it["id"]:
                prev["item"] = it["id"]
                dirty = True
        for key in [k for k in slots if k not in live_keys]:
            del slots[key]
            dirty = True
        if added or dirty:
            _write(lib)
        return {"added": added, "retagged": retagged, "changes": changes}


def slot_status(cfg):
    """For Admin > Graphics: each slot's library link, history and whether its file changed on disk."""
    lib = load(cfg)
    slots = lib.get("slots") or {}
    out = {}
    for key, kind, subject, role, url in graphic_slots(cfg):
        s = slots.get(key) or {}
        size, mtime = _fingerprint(url) if url else (0, 0)
        out[key] = {"url": s.get("url", ""), "item": s.get("item", ""), "since": s.get("since", ""),
                    "history": s.get("history", []),
                    "file_changed": bool(url and s.get("url") == url and size and
                                         (s.get("bytes"), s.get("mtime")) != (size, mtime))}
    return out


def _scan_media_dir(lib):
    """Register files dropped into web/media/<kind>/<subject>/[<role>/]. Returns how many were new."""
    have = {i["url"] for i in lib["items"]}
    added = 0
    if not os.path.isdir(MEDIA_DIR):
        return 0
    for dirpath, dirnames, filenames in os.walk(MEDIA_DIR):
        dirnames[:] = [d for d in dirnames if d != "_trash" and not d.startswith(".")]
        rel = os.path.relpath(dirpath, MEDIA_DIR).replace(os.sep, "/")
        parts = [] if rel == "." else rel.split("/")
        for fname in sorted(filenames):
            ext = os.path.splitext(fname)[1].lower()
            if ext not in IMAGE_EXT + VIDEO_EXT or fname.startswith("."):
                continue
            url = "/media/" + "/".join(parts + [fname])
            if url in have or not URL_RE.match(url):
                continue
            low = [p.lower() for p in parts]
            kind = low[0] if low and low[0] in KINDS else "other"
            subject = low[1] if kind != "other" and len(low) > 1 and ID_RE.match(low[1]) else ""
            role_ok = {r[0] for r in KINDS[kind]["roles"]}
            roles = [p for p in low[2:] if p in role_ok]
            nsfw = any("nsfw" in p for p in low) or "nsfw" in fname.lower()
            it = _make_item(url, kind, subject, roles, nsfw=nsfw, source="scan")
            lib["items"].append(it)
            have.add(url)
            added += 1
    return added


def _scan_assets_dir(lib, reviewed=False):
    """File the game's own pictures and clips in web/assets that the library does not hold yet, so they too
    need a tick before a screen may load them. Returns how many were new."""
    have = {i["url"] for i in lib["items"]}
    added = 0
    for dirpath, dirnames, filenames in os.walk(os.path.join(WEB, "assets")):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for fname in sorted(filenames):
            if os.path.splitext(fname)[1].lower() not in IMAGE_EXT + VIDEO_EXT or fname.startswith("."):
                continue
            url = _url_for(os.path.join(dirpath, fname))
            if url in have or not URL_RE.match(url):
                continue
            it = _make_item(url, "other", "", (), ["game-art"], nsfw="nsfw" in fname.lower(), source="scan",
                            title=os.path.splitext(fname)[0].replace("-", " ")[:80], reviewed=reviewed)
            if it:
                lib["items"].append(it)
                have.add(url)
                added += 1
    return added


def scan(cfg=None):
    """Pick up new files in web/media and web/uploads, and drop entries whose file has gone."""
    with LOCK:
        lib = load(cfg)
        added = _scan_media_dir(lib) + _scan_assets_dir(lib)
        have = {i["url"] for i in lib["items"]}
        if os.path.isdir(UPLOAD_DIR):
            for fname in sorted(os.listdir(UPLOAD_DIR)):
                ext = os.path.splitext(fname)[1].lower()
                url = "/uploads/" + fname
                if ext in IMAGE_EXT + VIDEO_EXT and url not in have and URL_RE.match(url):
                    kind, subject, roles = _guess(fname)
                    lib["items"].append(_make_item(url, kind, subject, roles, source="scan",
                                                   nsfw="nsfw" in fname.lower()))
                    added += 1
        before = len(lib["items"])
        lib["items"] = [i for i in lib["items"] if _exists(i["url"])]
        missing = before - len(lib["items"])
        if added or missing:
            _write(lib)
        return added, missing


# ---------------------------------------------------------------- adding --
def folder_for(kind, subject):
    kind = kind if kind in KINDS else "other"
    parts = [MEDIA_DIR, kind] + ([subject] if subject and ID_RE.match(subject) else [])
    d = os.path.join(*parts)
    os.makedirs(d, exist_ok=True)
    return d


def _url_for(path):
    return "/" + os.path.relpath(path, WEB).replace(os.sep, "/")


def compact_picture(data, ext=".png"):
    """(bytes, ext): a big PNG from the image farm as WebP when Pillow is installed, else unchanged.
    Same pixels and quality settings as tools/shrink_images.py."""
    try:
        from PIL import Image
    except ImportError:
        return data, ext
    try:
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            if im.mode in ("P", "LA") or (im.mode not in ("RGB", "RGBA") and "A" in im.getbands()):
                im = im.convert("RGBA")
            elif im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGB")
            if im.mode == "RGBA" and im.getchannel("A").getextrema()[0] >= 240:
                im = im.convert("RGB")      # the farm's alpha is nearly solid; keep real transparency only
            out = io.BytesIO()
            im.save(out, "WEBP", quality=85, method=4)
        small = out.getvalue()
        return (small, ".webp") if 0 < len(small) < len(data) * 0.9 else (data, ext)
    except Exception:
        return data, ext


def add_bytes(data, ext, kind, subject, roles=(), tags=(), nsfw=False, source="upload", prompt="", seed=None,
              title="", stem=None, reviewed=None, primary=False, replaces="", extra=None):
    """Save a file into web/media/<kind>/<subject>/ and register it. Returns the new item."""
    ext = ext.lower()
    if ext not in IMAGE_EXT + VIDEO_EXT:
        raise MediaError("Use a PNG, JPG, WebP, GIF or SVG picture, or an MP4, WebM or MOV video.")
    kind = kind if kind in KINDS else "other"
    subject = subject if ID_RE.match(subject or "") else ""
    folder = folder_for(kind, subject)
    base = re.sub(r"[^a-z0-9_-]", "", (stem or "{}-{}".format(kind, subject or "item")).lower())[:48] or "item"
    fname = "{}-{}{}".format(base, secrets.token_hex(4), ext)
    path = os.path.join(folder, fname)
    with open(path, "wb") as f:
        f.write(data)
    return register_file(path, kind, subject, roles, tags, nsfw, source, prompt, seed, title, reviewed, primary,
                         replaces, extra)


def register_file(path, kind, subject, roles=(), tags=(), nsfw=False, source="upload", prompt="", seed=None,
                  title="", reviewed=None, primary=False, replaces="", extra=None):
    url = _url_for(path)
    with LOCK:
        lib = load()
        it = _make_item(url, kind, subject, roles, tags, nsfw, source, prompt, seed, title, reviewed, replaces, extra)
        if it is None:
            raise MediaError("That file name cannot be used.")
        if primary or not any(i["kind"] == it["kind"] and i["subject"] == it["subject"] and i["primary"]
                              for i in lib["items"]):
            for i in lib["items"]:
                if primary and i["kind"] == it["kind"] and i["subject"] == it["subject"]:
                    i["primary"] = False
            it["primary"] = True
        lib["items"].append(it)
        _write(lib)
        return it


def register_url(url, kind, subject, roles=(), nsfw=False, source="generated", prompt="", seed=None, title=""):
    """Register a file that was saved somewhere else (for example an Art Bible example in web/uploads)."""
    p = path_for(url)
    if not p or not os.path.isfile(p):
        return None
    with LOCK:
        lib = load()
        if any(i["url"] == url for i in lib["items"]):
            return None
        it = _make_item(url, kind, subject, roles, (), nsfw, source, prompt, seed, title)
        lib["items"].append(it)
        _write(lib)
        return it


# --------------------------------------------------------------- editing --
EDITABLE = ("kind", "subject", "roles", "tags", "nsfw", "reviewed", "enabled", "primary", "weight", "title")


def update(ids, changes, add_tags=(), remove_tags=(), add_roles=(), remove_roles=()):
    """Change fields on one or more items. Returns how many changed."""
    ids = set(ids)
    with LOCK:
        lib = load()
        n = 0
        for it in lib["items"]:
            if it["id"] not in ids:
                continue
            for k, v in changes.items():
                if k in EDITABLE:
                    it[k] = v
            if add_tags or remove_tags:
                it["tags"] = [t for t in it["tags"] if t not in set(_tags(list(remove_tags)))] + \
                             [t for t in _tags(list(add_tags)) if t not in it["tags"]]
            if add_roles or remove_roles:
                it["roles"] = [r for r in it["roles"] if r not in remove_roles] + \
                              [r for r in add_roles if r not in it["roles"]]
            fixed = _clean_item(it)
            it.clear()
            it.update(fixed)
            n += 1
        if changes.get("primary"):
            # Only one primary per subject: the last one marked wins.
            winners = {}
            for it in lib["items"]:
                if it["id"] in ids:
                    winners[(it["kind"], it["subject"])] = it["id"]
            for it in lib["items"]:
                key = (it["kind"], it["subject"])
                if key in winners and it["id"] != winners[key]:
                    it["primary"] = False
        if n:
            _write(lib)
        return n


def remove(ids, in_use=()):
    """Move items' files to web/media/_trash and drop them from the library.
    Files the settings still use are kept on disk (only the library entry goes)."""
    ids = set(ids)
    in_use = set(in_use)
    with LOCK:
        lib = load()
        keep, gone = [], []
        for it in lib["items"]:
            (gone if it["id"] in ids else keep).append(it)
        for it in gone:
            p = path_for(it["url"])
            if it["url"] in in_use or not p or not os.path.isfile(p):
                continue
            os.makedirs(TRASH_DIR, exist_ok=True)
            dst = os.path.join(TRASH_DIR, os.path.basename(p))
            if os.path.exists(dst):
                dst = os.path.join(TRASH_DIR, "{}-{}".format(secrets.token_hex(2), os.path.basename(p)))
            try:
                shutil.move(p, dst)
            except OSError:
                pass
        lib["items"] = keep
        if gone:
            _write(lib)
        return len(gone)


def set_rules(rules, options=None):
    with LOCK:
        lib = load()
        merged = {"rules": rules if isinstance(rules, dict) else lib["rules"],
                  "options": options if isinstance(options, dict) else lib["options"], "items": lib["items"]}
        fresh = _tidy(merged)
        lib["rules"], lib["options"] = fresh["rules"], fresh["options"]
        _write(lib)
        return lib


# -------------------------------------------------------- what screens see --
_public_cache = {}


def family(cfg):
    return True


# Parked pictures (29 Nov 2026, Anthony): kept in the library and nowhere else. Never sent to a screen or served to
# one, and left out of every count, gap, review queue and report. No clean version is wanted.
HELD = frozenset({("scene", "holding_nsfw")})


def is_held(it):
    return (it.get("kind"), it.get("subject")) in HELD


def is_family_pic(it):
    """A cargo picture filed with the "family" role: a family-friendly stand-in for that cargo."""
    return it.get("kind") == "cargo" and "family" in (it.get("roles") or [])


STAND_INS = frozenset({"opium", "arms", "marijuana"})


def _family_rules(lib, cfg=None):
    """(cargo keys with family pictures, cargo keys with NSFW pictures), counting only pictures that can show.

    Taipan Trader: the stand-in cargoes (Opium is Fireworks, Arms is Ironware, Marijuana is Saltpetre) always count as
    having family pictures, so a picture of the real goods never shows, even before a stand-in has been painted."""
    live = [i for i in lib["items"] if i.get("kind") == "cargo" and i["enabled"] and _exists(i["url"])]
    fam = STAND_INS | frozenset(i["subject"] for i in live if is_family_pic(i) and not i["nsfw"])
    rude = frozenset(i["subject"] for i in live if i["nsfw"])
    return fam, rude


def hidden_now(it, fam, have_family, have_nsfw):
    """True when this item must not be shown on a screen that is (fam) or is not family-friendly.

    Everything: NSFW items hide while family-friendly.
    Cargo follows its name (19 Nov 2026). A cargo's NSFW pictures go with its NSFW name and its clean
    pictures with its family name, so the two sets never mix:
      NSFW on         a cargo with NSFW pictures shows only those; "family" pictures always hide.
      family-friendly a cargo with "family" pictures shows only those; otherwise its clean pictures."""
    if it["kind"] != "cargo":
        return fam and it["nsfw"]
    if fam:
        return it["nsfw"] or (it["subject"] in have_family and not is_family_pic(it))
    return is_family_pic(it) or (it["subject"] in have_nsfw and not it["nsfw"])


def approved(it):
    """Ticked (reviewed) in the Media Library and switched on. Nothing else may reach a game screen
    (Anthony, 7 Dec 2026): a new picture or clip waits, unseen, until it is ticked."""
    return bool(it.get("reviewed")) and it.get("enabled", True) is not False and not is_held(it)


_allowed_cache = {}


def _file_key(url):
    p = path_for(url)
    return os.path.normcase(p) if p else None


def _allowed_files(cfg):
    """Files a screen may load right now: approved items, less NSFW and the other-name cargo pictures while
    family-friendly. Keyed by normalised path, so the same file under another spelling is caught too."""
    lib = load(cfg)
    fam = family(cfg)
    key = (_cache["mtime"], fam)
    if key in _allowed_cache:
        return _allowed_cache[key]
    have_family, have_nsfw = _family_rules(lib, cfg)
    out = frozenset(k for k in (_file_key(i["url"]) for i in lib["items"]
                                if approved(i) and not (fam and hidden_now(i, True, have_family, have_nsfw))) if k)
    _allowed_cache.clear()
    _allowed_cache[key] = out
    return out


def may_show(url, cfg):
    """True if a screen may show this picture or clip now. Anything that is not a picture or clip is not
    the library's business and passes."""
    if os.path.splitext((url or "").split("?")[0])[1].lower() not in IMAGE_EXT + VIDEO_EXT:
        return True
    k = _file_key(url)
    return bool(k) and k in _allowed_files(cfg)


def is_blocked(url, cfg):
    return not may_show(url, cfg)


def _casting(cfg):
    """{role: cast member} for the Brand roles someone else plays (cast.played_by; kept here to avoid an import loop)."""
    brand, chars = (cfg or {}).get("brand") or {}, (cfg or {}).get("characters") or {}
    out = {}
    for role in ("lender", "pirate"):
        who = brand.get(role + "_cast") or role
        if who != role and who in chars:
            out[role] = who
    return out


def public(cfg):
    """The library as the player screens and harbor board need it, with NSFW removed when family-friendly."""
    lib = load(cfg)
    fam = family(cfg)
    have_family, have_nsfw = _family_rules(lib, cfg)
    casting = _casting(cfg)
    key = (_cache["mtime"], fam, tuple(sorted(casting.items())))
    if key in _public_cache:
        return _public_cache[key]
    items = {}
    for it in lib["items"]:
        if not approved(it) or it["kind"] in ("reference", "other") or not it["subject"]:
            continue
        if hidden_now(it, fam, have_family, have_nsfw) or not _exists(it["url"]):
            continue
        # A family picture stands in for the cargo's own pictures in every role (the market icon,
        # the hot tip pin, the desk, the Tally Book), so it is sent with no roles.
        roles = [] if is_family_pic(it) else it["roles"]
        entry = {"id": it["id"], "u": it["url"], "t": it["type"], "r": roles, "w": it["weight"],
                 "p": it["primary"], "g": it["tags"]}
        if it["nsfw"]:
            entry["nsfw"] = True
        # Harbor Activity pairs a clean backstage picture with its NSFW twin by the seed they share.
        if "backstage" in it["tags"] and isinstance(it.get("seed"), int):
            entry["sd"] = it["seed"]
        if it["type"] == "video" and it.get("from_item"):
            entry["from"] = it["from_item"]
        if it.get("cast"):                       # who is in a group shot, for the Chronicle's billing line
            entry["c"] = it["cast"]
        items.setdefault(it["kind"], {}).setdefault(it["subject"], []).append(entry)
    # A clip made from a picture shows that picture as its poster (and while it loads), but only if the
    # picture may be shown on this screen too.
    shown = {e["id"]: e["u"] for subj in items.values() for lst in subj.values() for e in lst if e["t"] == "image"}
    for subj in items.values():
        for lst in subj.values():
            for e in lst:
                frm = e.pop("from", "")
                if frm and frm in shown:
                    e["po"] = shown[frm]
    # A Brand role played by someone else (Admin > Brand) shows that cast member's pictures and clips.
    for role, who in casting.items():
        mine = (items.get("persona") or {}).get(who)
        if mine:
            items["persona"][role] = mine
        else:
            (items.get("persona") or {}).pop(role, None)
    out = {"items": items, "rules": lib["rules"], "options": lib["options"], "family": fam,
           "fallback": {k: v["default_role"] for k, v in KINDS.items()}}
    _public_cache.clear()
    _public_cache[key] = out
    return out


def safe_url(url, kind, subject, cfg, role=None):
    """url if it may be shown now; otherwise an approved picture of the same subject that may, or ''."""
    if not url or may_show(url, cfg):
        return url or ""
    best = None
    lib = load(cfg)
    for it in lib["items"]:
        if it["kind"] != kind or it["subject"] != subject or it["type"] != "image":
            continue
        if not may_show(it["url"], cfg) or not _exists(it["url"]):
            continue
        score =(is_family_pic(it) or role in it["roles"] or not it["roles"], it["primary"], it["weight"])
        if best is None or score > best[0]:
            best = (score, it["url"])
    return best[1] if best else ""


def safe_graphics(graphics, cfg):
    """A copy of the graphics settings with every picture a screen may not show swapped for one it may
    (unapproved always; NSFW too while family-friendly)."""
    g = copy.deepcopy(graphics or {})
    for slot, _label in BRAND_SLOTS:
        if g.get(slot):
            g[slot] = safe_url(g[slot], "brand", slot, cfg, "main")
    for group, kind, role in (("ports", "port", "banner"), ("ships", "ship", "card"), ("goods", "cargo", "icon")):
        for k in list((g.get(group) or {}).keys()):
            g[group][k] = safe_url(g[group][k], kind, k, cfg, role)
    return g


def safe_cast(public_cast, cfg):
    """Swap cast portraits a screen may not show (unapproved; NSFW while family-friendly) for ones it may, or none."""
    out = copy.deepcopy(public_cast or {})
    casting = _casting(cfg)
    for cid, c in out.items():
        c["portrait"] = safe_url(c.get("portrait") or "", "persona", casting.get(cid, cid), cfg, "portrait")
        # A profile clip has no stand-in: it is simply not shown while it is blocked.
        clip = c.get("portrait_video") or ""
        c["portrait_video"] = clip if may_show(clip, cfg) else ""
    return out


def admin_view(cfg):
    lib = load(cfg)
    blocked = blocked_urls(cfg)
    items = []
    for it in lib["items"]:
        if it["nsfw"] or it["url"] in blocked:
            continue
        d = dict(it)
        d["missing"] = not _exists(it["url"])
        d["held"] = is_held(it)
        items.append(d)
    in_use = {u for u, *_ in _config_refs(cfg)}
    live = [i for i in items if not i["held"]]
    counts = {"total": len(live),
              "video": sum(1 for i in live if i["type"] == "video"),
              "review": sum(1 for i in live if not i["reviewed"] and i["enabled"]),
              "bytes": sum(i["bytes"] for i in live), "held": len(items) - len(live)}
    try:
        import captains                       # base prompts for Captains and Houses (Admin > Captains)
        prompts = captains.base_prompts()
    except Exception:
        prompts = {"captain": {}, "house": {}}
    try:
        import tax_results                    # the Port Authority's wide result pictures: prompts for the Recipe
        scene_prompts = tax_results.all_prompts(cfg.get("characters"))
    except Exception:
        scene_prompts = {}
    virtual_roles, scene_notes = {}, []
    try:
        import recipe_scenes                  # the customs desk faces and weather set
        extra, virtual_roles, scene_notes = recipe_scenes.all_prompts(cfg)
        for subject, entries in extra.items():
            scene_prompts.setdefault(subject, {}).update(entries)
    except Exception as exc:
        scene_notes = ["The tax and weather recipes could not be prepared: {}".format(exc)]
    # Her looks, composed from her Persona Sheet: [up to where a mood goes, the style line]. The page only joins them.
    look_prompts = {k: {look: persona_sheet.parts(k, look) for look in persona_sheet.LOOKS}
                    for k in persona_sheet.SHEETS if persona_sheet.has_home(k)}
    # Each port person's prompt as [who and clothes, what they are doing, the rest]: the page swaps the middle.
    port_prompts = {port: {role: port_faces.parts(face, cfg["ports"][port]["name"]) for role, face in people.items()}
                    for port, people in ((cfg or {}).get("port_faces") or {}).items() if port in (cfg.get("ports") or {})}
    return {"look_prompts": look_prompts, "role_moods": persona_sheet.ROLE_MOODS, "port_prompts": port_prompts,
            "persona_looks": {key: ["clean"] for key, sheet in cast.sheets(cfg).items() if sheet.get("home")},
            "portrait_look": "clean",
            "group_max": group_shot.MAX, "group_scenes": group_shot.scenes(), "scene_prompts": scene_prompts, "virtual_roles": virtual_roles, "scene_notes": scene_notes, "items": items, "rules": lib["rules"], "options": lib["options"], "kinds": KINDS, "modes": MODES,
            "prompts": prompts, "promotion_styles": config.promotion_styles(),
            "subjects": subjects(cfg), "in_use": sorted(in_use), "counts": counts, "family": family(cfg),
            "rule_defaults": RULE_DEFAULTS, "slots": slot_status(cfg), "stand_ins": sorted(STAND_INS),
            "nsfw_words": NSFW_WORDS.pattern, "held": sorted(":".join(k) for k in HELD)}


# ------------------------------------------------------------ generation --
JOBS_FILE = os.path.join(ROOT, "config", "media_jobs.json")
LANES = ("picture", "video")
# Until the farm has timed a few renders, these guesses feed the ETA (seconds per picture, per clip).
DEFAULT_SECONDS = {"picture": 45.0, "video": 1500.0}


def _lane(job):
    return "video" if job.get("type") == "video" else "picture"


def _left(job):
    return max(0, int(job.get("count") or 0) - int(job.get("done") or 0) - int(job.get("failed") or 0))


def is_failed(job):
    """A job that painted nothing, or only part of what was asked, and has not been redone or dismissed."""
    return bool((job["status"] == "failed" or (job["status"] == "done" and job.get("failed"))) and not job.get("handled"))


def redo_blocker(job):
    """Why asking for this job again could not work, or "" when it can."""
    if _lane(job) == "video":
        src = path_for(job.get("source_url") or "")
        if not src or not os.path.isfile(src):
            return "The picture this clip was to be made from is gone."
    return ""


class Jobs:
    """The render queue. Pictures and clips wait in separate lanes (one worker feeds the farm, pictures first, so a
    picture never sits in the farm's own queue behind a 25-minute clip and times out). The queue is saved to
    config/media_jobs.json after every change, so a restart picks up where it left off."""

    def __init__(self):
        self.lock = threading.Lock()
        self.jobs = []
        self.paused = {"picture": False, "video": False}
        self.times = {"picture": [], "video": []}     # recent seconds per finished picture / clip, for the ETA
        self.wake = threading.Event()
        self.thread = None
        self.render = None      # function(prompt, prefix, width, height, negative, seed=None) -> (bytes, seed)
        # function(image_path, motion, width, height, seconds, seed, prefix, progress, resume=, submitted=) -> (bytes, info)
        self.render_video = None
        self.log = None         # function(level, text)

    # ------------------------------------------------------------ saving --
    def _save_locked(self):
        data = {"saved": time.time(), "paused": self.paused, "times": self.times, "jobs": self.jobs}
        tmp = JOBS_FILE + ".tmp"
        for _try in range(3):       # the worker may add an item while we copy the job out; just try again
            try:
                text = json.dumps(data, ensure_ascii=False)
                os.makedirs(os.path.dirname(JOBS_FILE), exist_ok=True)
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write(text)
                os.replace(tmp, JOBS_FILE)
                return
            except RuntimeError:
                continue
            except OSError:
                return

    def _save(self):
        with self.lock:
            self._save_locked()

    def _restore(self):
        try:
            with open(JOBS_FILE, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        if not isinstance(data, dict):
            return
        kept, back = [], 0
        for j in data.get("jobs") or []:
            if not (isinstance(j, dict) and isinstance(j.get("id"), str) and isinstance(j.get("count"), int)):
                continue
            for k, v in (("done", 0), ("failed", 0), ("items", []), ("roles", []), ("tags", []), ("error", ""),
                         ("negative", None), ("replaces", ""), ("seed", None)):
                j.setdefault(k, v)
            if j.get("status") == "running":        # the server stopped mid-render: run what is left
                j["status"], j["resumed"] = "waiting", True
                back += 1
            elif j.get("status") == "cancelling":
                j["status"], j["finished"] = "cancelled", time.time()
            elif j.get("status") == "waiting":
                back += 1
            kept.append(j)
        self.jobs = kept
        p = data.get("paused")
        if isinstance(p, dict):
            self.paused = {l: bool(p.get(l)) for l in LANES}
        t = data.get("times")
        if isinstance(t, dict):
            self.times = {l: [float(x) for x in (t.get(l) or []) if isinstance(x, (int, float))][-12:] for l in LANES}
        if back and self.log:
            self.log("INFO", "Media library: restored {} queued render job(s) after the restart".format(back))

    def start(self, render, log=None, render_video=None):
        self.render, self.log = render, log
        if render_video is not None:
            self.render_video = render_video
        if self.thread is None:
            with self.lock:
                self._restore()
            self.thread = threading.Thread(target=self._run, daemon=True, name="media-jobs")
            self.thread.start()
            self.wake.set()

    def _push(self, job):
        # Taipan Trader is family-friendly only: a job marked NSFW is refused, whichever screen asked for it.
        if job.get("nsfw") in (True, "yes") or adult_prompt(job.get("prompt")):
            job.update(status="failed", error="Taipan Trader makes family-friendly pictures only.",
                       finished=time.time(), failed=job.get("count", 1))
            print("[media] refused an NSFW picture job for {} {}".format(job.get("kind"), job.get("subject")))
        with self.lock:
            self.jobs.append(job)
            live = [j for j in self.jobs if j["status"] in ("waiting", "running", "cancelling")]
            done = [j for j in self.jobs if j["status"] not in ("waiting", "running", "cancelling")][-30:]
            keep = {id(j) for j in live + done}
            self.jobs = [j for j in self.jobs if id(j) in keep]
            self._save_locked()
        self.wake.set()
        return job

    def add(self, kind, subject, roles, prompt, width, height, count, nsfw, negative=None, tags=(), aspect="",
            replaces="", seed=None, reference_id="", cast=()):
        job = {"id": "j" + secrets.token_hex(4), "kind": kind, "subject": subject, "roles": list(roles),
               "tags": list(tags), "prompt": prompt, "negative": negative, "width": width, "height": height,
               "aspect": aspect, "count": count, "done": 0, "failed": 0, "items": [], "nsfw": nsfw,
               "status": "waiting", "error": "", "started": time.time(), "finished": None,
               "replaces": replaces if ITEM_RE.match(replaces or "") else "",
               # Anthony, 20 Nov 2026: a fixed seed re-renders a known picture (Media Library quick "Regen").
               "seed": seed if isinstance(seed, int) and seed >= 0 else None, "reference_id": reference_id}
        if cast:
            job["cast"] = list(cast)
        return self._push(job)

    def add_video(self, source, motion, seeds, nsfw, tags=(), pair="", seconds=10, loop=True, width=0, height=0,
                  length=0):
        """Queue clips made from one library picture: one clip per seed. nsfw is "yes" or "no" (the pair button
        decides it) or "auto" (a single clip copies its picture's flag). length is the clip's asked-for seconds
        (0 = the game's video default decides)."""
        if source.get("nsfw") or source.get("enabled") is False:
            nsfw = "yes"
        seeds = [int(x) for x in seeds if isinstance(x, int) and 0 <= x < 2 ** 63][:8] or [secrets.randbits(48)]
        job = {"id": "j" + secrets.token_hex(4), "type": "video", "kind": source["kind"], "subject": source["subject"],
               "roles": list(source.get("roles") or []), "tags": list(tags), "prompt": str(motion or "")[:1000],
               "negative": None, "width": int(width or 0), "height": int(height or 0), "aspect": "",
               "count": len(seeds), "seeds": seeds, "done": 0, "failed": 0, "items": [], "nsfw": nsfw,
               "status": "waiting", "error": "", "started": time.time(), "finished": None, "replaces": "",
               "seed": None, "source_id": source["id"], "source_url": source["url"],
               "pair": pair if PAIR_RE.match(pair or "") else "", "seconds": int(seconds), "loop": bool(loop),
               "length": float(length or 0),
               "progress": ""}
        return self._push(job)

    # ------------------------------------------------------------ timing --
    def _avg(self, lane):
        t = self.times.get(lane) or []
        return sum(t) / len(t) if t else DEFAULT_SECONDS[lane]

    def _note(self, lane, seconds):
        with self.lock:
            self.times[lane] = (self.times.get(lane, []) + [round(float(seconds), 1)])[-12:]

    def _snapshot(self):
        """Jobs in the order they will run (running, waiting pictures, waiting clips, then finished newest first),
        each with its place in its lane and an estimate of when it starts and finishes. Call with the lock held."""
        now = time.time()
        avg = {l: self._avg(l) for l in LANES}
        running = [j for j in self.jobs if j["status"] in ("running", "cancelling")]
        waiting = {l: [j for j in self.jobs if j["status"] == "waiting" and _lane(j) == l] for l in LANES}
        t, plan = 0.0, {}
        for j in running:
            l, rem = _lane(j), _left(j)
            if j["status"] == "cancelling":
                rem = min(rem, 1)
            gone = min(now - (j.get("item_started") or now), avg[l] * 0.9)
            t += max(0.0, rem * avg[l] - gone) if rem else 0.0
            plan[j["id"]] = (0.0, t)
        lanes = {}
        for l in LANES:
            lane_t = t
            for n, j in enumerate(waiting[l], 1):
                if self.paused[l]:
                    plan[j["id"]] = (None, None)
                else:
                    start = t
                    t += _left(j) * avg[l]
                    plan[j["id"]] = (start, t)
                    lane_t = t
                j["_pos"] = n
            lanes[l] = {"waiting": len(waiting[l]), "paused": self.paused[l], "avg_s": round(avg[l], 1),
                        "items": sum(_left(j) for j in waiting[l] + [r for r in running if _lane(r) == l]),
                        "running": any(_lane(r) == l for r in running),
                        "eta_s": None if self.paused[l] and waiting[l] else int(lane_t)}
        order = running + waiting["picture"] + waiting["video"] + \
            [j for j in reversed(self.jobs) if j["status"] not in ("waiting", "running", "cancelling")]
        out = []
        for j in order:
            row = {k: v for k, v in j.items() if k not in ("negative", "farm", "_pos")}
            row["lane"] = _lane(j)
            row["left"] = _left(j)
            if j["id"] in plan:
                s, e = plan[j["id"]]
                row["start_s"] = None if s is None else int(s)
                row["eta_s"] = None if e is None else int(e)
            if j["status"] == "waiting":
                row["pos"] = j.get("_pos", 0)
            out.append(row)
        for j in self.jobs:
            j.pop("_pos", None)
        return out, {"lanes": lanes, "total_eta_s": int(t), "avg": avg}

    def list(self):
        with self.lock:
            return self._snapshot()[0]

    def summary(self):
        with self.lock:
            return self._snapshot()[1]

    # ---------------------------------------------------------- controls --
    def cancel(self, jid):
        with self.lock:
            for j in self.jobs:
                if j["id"] == jid and j["status"] in ("waiting", "running"):
                    if j["status"] == "running":
                        j["status"] = "cancelling"
                    else:
                        j["status"], j["finished"] = "cancelled", time.time()
                    self._save_locked()
                    return True
        return False

    def cancel_all(self, lane=None):
        n = 0
        with self.lock:
            for j in self.jobs:
                if lane in LANES and _lane(j) != lane:
                    continue
                if j["status"] == "waiting":
                    j["status"], j["finished"] = "cancelled", time.time()
                    n += 1
                elif j["status"] == "running":
                    j["status"] = "cancelling"
                    n += 1
            self._save_locked()
        return n

    def move(self, jid, to):
        """Reorder a waiting job inside its own lane. `to` is up, down, top, bottom or "before:<job id>"."""
        with self.lock:
            j = next((x for x in self.jobs if x["id"] == jid and x["status"] == "waiting"), None)
            if j is None:
                return False
            lane = _lane(j)
            ws = [x for x in self.jobs if x["status"] == "waiting" and _lane(x) == lane]
            i = ws.index(j)
            ws.pop(i)
            to = str(to or "")
            if to.startswith("before:"):
                other = next((n for n, x in enumerate(ws) if x["id"] == to[7:]), None)
                if other is None:
                    return False
                k = other
            else:
                k = {"up": max(0, i - 1), "down": min(len(ws), i + 1), "top": 0, "bottom": len(ws)}.get(to)
                if k is None:
                    return False
            ws.insert(k, j)
            slots = [n for n, x in enumerate(self.jobs) if x["status"] == "waiting" and _lane(x) == lane]
            for n, x in zip(slots, ws):
                self.jobs[n] = x
            self._save_locked()
        return True

    def pause(self, lane, on):
        if lane not in LANES:
            return False
        with self.lock:
            self.paused[lane] = bool(on)
            self._save_locked()
        self.wake.set()
        return True

    def clear_finished(self):
        with self.lock:
            before = len(self.jobs)
            self.jobs = [j for j in self.jobs if j["status"] in ("waiting", "running", "cancelling")]
            self._save_locked()
            return before - len(self.jobs)

    def _take_failed(self, mark, blocked):
        """Mark the failed jobs that can (blocked False) or cannot (True) be redone as dealt with, and return them."""
        with self.lock:
            found = [j for j in self.jobs if is_failed(j) and bool(redo_blocker(j)) == blocked]
            for j in found:
                j["handled"] = mark
            self._save_locked()
        return found

    def dismiss(self, job_id):
        """Mark one failed job as dealt with, whether or not it could be redone. No file is touched."""
        with self.lock:
            job = next((j for j in self.jobs if j["id"] == job_id and is_failed(j)), None)
            if job:
                job["handled"] = "dismissed"
                self._save_locked()
        return bool(job)

    def redo_failed(self):
        """Queue again whatever each failed job did not make. Returns (jobs queued, pictures or clips asked for)."""
        found, items = self._take_failed("redone", False), 0
        for j in found:
            n = max(1, j["count"] - j["done"])
            items += n
            if _lane(j) == "video":
                source = {"id": j["source_id"], "url": j["source_url"], "kind": j["kind"], "subject": j["subject"],
                          "roles": j["roles"]}
                self.add_video(source, j["prompt"], j["seeds"][j["done"]:], j["nsfw"], j["tags"], pair=j["pair"],
                               seconds=j["seconds"], loop=j["loop"], width=j["width"], height=j["height"],
                               length=j.get("length") or 0)
            else:
                self.add(j["kind"], j["subject"], j["roles"], j["prompt"], j["width"], j["height"], n, j["nsfw"],
                         negative=j.get("negative"), tags=j["tags"], aspect=j.get("aspect", ""),
                         replaces=j.get("replaces", ""), seed=j.get("seed"))
        return len(found), items

    def command(self, body):
        """One entry point for the admin page:
        {action: cancel_all|move|pause|resume|clear|redo_failed|dismiss_failed|dismiss, job, to, lane}."""
        act, lane = str(body.get("action") or ""), body.get("lane")
        if act == "cancel_all":
            n = self.cancel_all(lane)
            return {"ok": True, "msg": "Stopped {} job{}.".format(n, "" if n == 1 else "s")}
        if act == "move":
            return {"ok": self.move(str(body.get("job") or ""), body.get("to")), "msg": "Moved.",
                    "error": "That job is no longer waiting."}
        if act in ("pause", "resume"):
            return {"ok": self.pause(lane, act == "pause"), "msg": "Paused." if act == "pause" else "Resumed.",
                    "error": "Unknown lane."}
        if act == "clear":
            n = self.clear_finished()
            return {"ok": True, "msg": "Cleared {} finished job{}.".format(n, "" if n == 1 else "s")}
        if act == "redo_failed":
            n, items = self.redo_failed()
            return {"ok": True, "msg": "Queued {} failed job{} again ({} to make).".format(n, "" if n == 1 else "s", items)}
        if act == "dismiss_failed":
            n = len(self._take_failed("dismissed", True))
            return {"ok": True, "msg": "Dismissed {} job{} that could not be redone.".format(n, "" if n == 1 else "s")}
        if act == "dismiss":
            return {"ok": self.dismiss(str(body.get("job") or "")), "msg": "Dismissed.",
                    "error": "That job is no longer listed as failed."}
        return {"ok": False, "error": "Unknown queue action."}

    # ----------------------------------------------------------- workers --
    def _run_video(self, job):
        source = next((it for it in load()["items"] if it["id"] == job["source_id"]), None)
        if (source and (source["nsfw"] or not source["enabled"])) or adult_prompt(job["prompt"]) or job.get("nsfw") in (True, "yes"):
            job["failed"] = job["count"] - job["done"]
            job["error"] = "Taipan Trader makes clips from enabled family-friendly pictures only."
            return
        src = path_for(job["source_url"])
        if not src or not os.path.isfile(src):
            job["failed"] = job["count"]
            job["error"] = "The picture this clip was to be made from is gone."
            return
        if self.render_video is None:
            job["failed"] = job["count"]
            job["error"] = "Video generation is not set up on this server."
            return
        for n, seed in enumerate(job["seeds"]):
            if n < job["done"] + job["failed"]:     # already made (or failed) before a restart
                continue
            if job["status"] == "cancelling":
                break
            try:
                def progress(text, _n=n):
                    job["progress"] = "clip {} of {}: {}".format(_n + 1, job["count"], text)
                farm = job.get("farm")     # a render sent to the farm before a restart
                if not (farm and farm.get("clip") == n):
                    farm = None
                t0 = job["item_started"] = farm["at"] if farm else time.time()

                def submitted(handle, _n=n):
                    job["farm"] = dict(handle, clip=_n)
                    job["item_started"] = handle["at"]
                    self._save()
                data, info = self.render_video(src, job["prompt"], job["width"], job["height"], job["seconds"], seed,
                                               "seatrader/video-{}-{}".format(job["kind"], job["subject"] or "item"),
                                               progress, resume=farm, submitted=submitted,
                                               length=job.get("length") or 0)
                if job.get("farm"):        # the render's own start and seed, also right if it had to be sent again
                    t0, seed = job["farm"]["at"], job["farm"]["seed"]
                self._note("video", time.time() - t0)
                if job["nsfw"] in ("yes", "no"):
                    nsfw = job["nsfw"] == "yes"
                else:
                    srcit = next((i for i in load()["items"] if i["id"] == job["source_id"]), None)
                    nsfw = bool(srcit and srcit["nsfw"]) or nsfw_from_prompt(job["prompt"])
                ext = info.get("ext") or ".mp4"
                extra = {"from_item": job["source_id"], "pair": job["pair"], "seconds": info.get("seconds") or job["seconds"],
                         "loop": job["loop"], "model": info.get("model") or "", "motion": job["prompt"],
                         "render_s": int(time.time() - t0), "width": info.get("width") or job["width"],
                         "height": info.get("height") or job["height"]}
                it = add_bytes(data, ext, job["kind"], job["subject"], job["roles"], job["tags"], nsfw, "generated",
                               "", seed, stem="video-{}-{}".format(job["kind"], job["subject"]), reviewed=False,
                               extra=extra)
                job["items"].append(it["id"])
                job["done"] += 1
                if self.log:
                    self.log("INFO", "Media library: made clip {} from {} (seed {}{}, {} s to render)".format(
                        it["url"], job["source_url"], seed, ", NSFW" if nsfw else "", extra["render_s"]))
            except Exception as e:      # the farm being down must not stop the queue
                job["failed"] += 1
                job["error"] = str(e)[:300]
                if self.log:
                    self.log("ERROR", "Media library: clip failed from {}: {}".format(job["source_url"], e))
                if job["failed"] >= 2 and job["done"] == 0:
                    job.pop("farm", None)
                    break
            job.pop("farm", None)
            self._save()
        job["progress"] = ""

    def _next(self):
        """Pictures go first (they are quick); clips run when no picture is waiting. A paused lane is skipped.
        A clip the farm was already rendering before a restart is collected before anything new is sent, even
        from a paused lane: otherwise new work waits behind it on the farm and times out."""
        with self.lock:
            waiting = [j for j in self.jobs if j["status"] == "waiting"]
            order = [j for j in waiting if j.get("farm")]
            order += [j for lane in LANES if not self.paused[lane] for j in waiting if _lane(j) == lane]
            if order:
                j = order[0]
                j["status"] = "running"
                j["item_started"] = time.time()
                self._save_locked()
                return j
        return None

    def _finish(self, job):
        job["status"] = "cancelled" if job["status"] == "cancelling" else ("failed" if not job["done"] else "done")
        job["finished"] = time.time()
        job.pop("item_started", None)
        self._save()

    def _run(self):
        while True:
            try:
                job = self._next()
                if job is None:
                    self.wake.wait(5)
                    self.wake.clear()
                    continue
                if job.get("type") == "video":
                    self._run_video(job)
                    self._finish(job)
                    continue
                for _n in range(_left(job)):
                    if job["status"] == "cancelling":
                        break
                    try:
                        fixed = {"seed": job["seed"]} if job.get("seed") is not None else {}
                        if job.get("reference_id"):
                            if job["kind"] != "persona":
                                raise MediaError("Identity references are for persona portraits.")
                            fixed["reference_path"] = identity_reference(job["reference_id"], job["subject"])
                        if adult_prompt(job["prompt"]) or job.get("nsfw") in (True, "yes"):
                            raise MediaError("Taipan Trader makes family-friendly pictures only.")
                        if job.get("cast"):       # a group shot is painted from each one's own picture
                            urls = group_shot.reference_urls(config.load(), load()["items"], job["cast"])
                            fixed["refs"] = [path_for(u) for u in urls]
                        t0 = job["item_started"] = time.time()
                        for attempt in range(3):
                            try:
                                data, seed = self.render(job["prompt"], "seatrader/{}-{}".format(job["kind"], job["subject"] or "item"),
                                                         job["width"], job["height"], job["negative"], **fixed)
                                break
                            except Exception as e:
                                if not getattr(e, "retryable", False) or attempt == 2:
                                    raise
                                delay = 5 * (attempt + 1)
                                job["error"] = "No image worker available. Retrying in {} seconds.".format(delay)
                                self._save()
                                if self.log:
                                    self.log("WARN", "Media library: {}".format(job["error"]))
                                for _ in range(delay):
                                    if job["status"] == "cancelling":
                                        break
                                    time.sleep(1)
                                if job["status"] == "cancelling":
                                    break
                        if job["status"] == "cancelling":
                            break
                        self._note("picture", time.time() - t0)
                        data, ext = compact_picture(data)
                        it = add_bytes(data, ext, job["kind"], job["subject"], job["roles"], job["tags"], False,
                                       "generated", job["prompt"], seed, stem="{}-{}".format(job["kind"], job["subject"]),
                                       reviewed=False, replaces=job.get("replaces") or "",
                                       extra=({"reference_id": job["reference_id"]} if job.get("reference_id") else
                                              {"cast": job["cast"]} if job.get("cast") else None))
                        job["items"].append(it["id"])
                        job["done"] += 1
                        if not job["failed"]:
                            job.pop("error", None)
                        if self.log:
                            self.log("INFO", "Media library: generated {} for {}/{} (seed {})".format(
                                it["url"], job["kind"], job["subject"], seed))
                    except Exception as e:      # the farm being down must not stop the queue
                        job["failed"] += 1
                        job["error"] = str(e)[:300]
                        if getattr(e, "retryable", False):
                            job["error"] = "No image worker available after three attempts. Existing artwork remains in use."
                        if self.log:
                            self.log("ERROR", "Media library: generation failed for {}/{}: {}".format(
                                job["kind"], job["subject"], e))
                        if job["failed"] >= 2 and job["done"] == 0:
                            break
                    self._save()
                self._finish(job)
            except Exception as e:      # nothing may kill the worker thread
                if self.log:
                    self.log("ERROR", "Media library: queue worker error: {}".format(e))
                time.sleep(2)


JOBS = Jobs()
