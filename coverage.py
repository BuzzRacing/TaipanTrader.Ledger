"""Content Coverage Auditor (28 Nov 2026): what artwork the game still lacks, as gaps, not thumbnails.

One row for every port, persona and event; one column for each thing that row needs. A cell is "ok", an
"optional" gap, a "critical" gap or "na". The answer is a headline ("12 critical gaps, 38 optional gaps")
and, behind each cell, the gaps in words.

  critical   a player would see nothing at all (or, with family-friendly on, nothing clean)
  optional   a stand-in picture shows instead, or a nice-to-have picture is missing

The artwork columns are read from the Media Library (media.py):
  required   a picture exists for each role the row needs
  clean      ... and one of them may be shown while family-friendly is on (media.hidden_now decides,
             the same function the screens are served by)
  adult      ... and the roles that have an adult look have an adult picture
The sound and wording columns are read from the pages that already audit them:
  voice      her voice exists and is still offered (voicelib.check_cast, Voices > Voice Library)
  clips      her fixed lines are recorded with today's settings (voiceclips.view, Voices > Clips)
  wording    every line said aloud has a clean version (banks.view, Language & Text > Dialogue Banks)
Those three are judged once, on the persona who speaks, so a port's row has "na" there (its officer and
warden have rows of their own). An event's wording is its story bank (EVENT_STORY).
The last two columns:
  table      the Table (harbor view) has what it needs to stage the row: a port's harbour painting
             (web/assets/table/harbours.json), an event's Game Master line, the ships' top-down pieces
  phone      someone has looked at the event's screen on a phone since its files last changed. Nothing can
             measure that, so it is a sign-off: sign("phone", ...) stores a fingerprint of the screen's files
             and the cell goes back to "not checked" by itself when they change. Never critical.

A gap you have decided to live with can be waived with a note: it leaves the count and stays listed under the
cell. Waivers and sign-offs are kept in config/coverage_signoffs.json.

Three events have no pictures of their own in the Media Library (EXTRA_EVENTS: jail, promotion, the Mayor's
commission) and are rows all the same, for their wording and their screens.

  build(cfg)            the whole matrix
  python coverage.py    prints the headline and every gap (add "critical" for those only)

What each row needs is the RULES table below. A role that media.KINDS gains and RULES does not know is
listed under "unclassified" instead of being quietly ignored (tests/coverage_test.py fails on it).
"""
import hashlib
import json
import os
import sys
import threading
import time

import cast
import media

COLUMNS = [["required", "Required artwork"], ["clean", "Clean artwork"], ["adult", "Adult artwork"],
           ["voice", "Voice assignment"], ["clips", "Spoken clips"], ["wording", "Family wording"],
           ["table", "Table scene support"], ["phone", "Phone layout"]]
ANY = ""        # "any picture of this subject at all"
MOMENTS = ["sighting", "broadside", "enemy_hit", "we_are_hit", "ship_lost", "boarding", "got_away", "retreat",
           "victory", "defeat"]

# kind -> role -> "must" (the row is broken without it), "nice" (worth having) or "skip" (not audited here).
RULES = {
    "persona": {
        "portrait": "must",
        "speaking": "nice", "idle": "nice", "happy": "nice", "angry": "nice",
        # Made for one persona and one slot each (Powder's whisper, Roxana's storm, Tilly's weather, the tax
        # ladies' result screen): no other persona is short of them.
        "sly": "skip", "storm": "skip", "wallpaper": "skip", "tax_good": "skip", "tax_bad": "skip", "weather": "skip",
        "rot": "skip", "pick_point": "skip", "pick_thumbs": "skip",
    },
    "port": {
        "banner": "must", "keeper": "must", "shipmaster": "must", "mayor": "must", "taxlady": "must",
        "arrival": "nice", "night": "nice", "board": "nice", "jail_cell": "nice",
        "mayor_congrats": "nice", "mayor_ask": "nice",
        "taxlady_bored": "nice", "taxlady_curious": "nice", "taxlady_hungry": "nice",
        "taxlady_tax": "nice", "taxlady_buyout": "nice", "taxlady_caught": "nice",
    },
    "scene": dict({"background": "skip", "event": "skip"}, **{m: "skip" for m in MOMENTS}),
}
# Scenes need different things from each other, so they are listed by subject: the roles a screen asks for by
# name. Every scene not listed here is "nice": any one picture will do, and something else shows without it.
SCENE_MUST = {
    "seafight_pirates": MOMENTS, "seafight_lord": MOMENTS,
    "storm": ["event"], "voyage": ["event"], "market": ["event"], "robbery": ["event"], "victory": ["event"],
    "title": ["event"], "loading": ["event"],
    "table_cloth": ["background"],
}
# Where an adult look is expected. Events have none (and "Holding NSFW" has no clean one).
ADULT_ROLES = {"persona": ["portrait"], "port": ["keeper", "shipmaster", "mayor", "taxlady"]}
ADULT_ONLY_SCENES = frozenset({"holding_nsfw"})

# The written story bank (banks.py owner) behind an event's row.
EVENT_STORY = {"storm": "story:storm", "battle": "story:battle", "legend": "story:legend", "robbery": "story:rob",
               "seizure": "story:customs", "jail": "story:jail", "promotion": "story:promo"}
# Events that are screens and stories but not Media Library scenes.
EXTRA_EVENTS = [["jail", "Jail"], ["promotion", "Promotion"], ["commission", "The Mayor's commission"]]
# The Game Master's bank (gm_text.py) for an event on the Table.
EVENT_TABLE = {"storm": "gm.storm", "battle": "gm.ask_battle", "seizure": "gm.customs_caught", "victory": "gm.winner",
               "voyage": "gm.departure", "jail": "gm.ask_jail"}
TABLE_ROW = "table_cloth"       # the event row that stands for the Table itself: the ships' pieces are judged there
HARBOURS_FILE = os.path.join(media.WEB, "assets", "table", "harbours.json")
# The files behind an event's screen on the player's phone.
PHONE_SCREENS = {
    "storm": ["storm.js", "storm.css"], "battle": ["battle.js", "battle.css"], "seizure": ["customs.js", "customs.css"],
    "robbery": ["robbery.js", "robbery.css"], "legend": ["legend.js", "legend.css"],
    "victory": ["ceremony.js", "ceremony.css"], "jail": ["jail.js", "jail.css"],
    "promotion": ["promotion.js", "promotion.css"], "commission": ["mayor-commission.js", "mayor-commission.css"],
}
SIGN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config", "coverage_signoffs.json")
NOTE_CHARS = 300
_sign_lock = threading.Lock()
# voicelib.check_cast problems. A shared voice is how a cast this size is voiced, so it is a note, not a gap.
VOICE_CRITICAL = {"none": "No voice set: she cannot speak.", "gone": "Her voice has left Inworld: new lines will fail.",
                  "unknown": "Her voice is not in the saved Inworld list."}
VOICE_OPTIONAL = {"male": "Her voice is listed as a male voice."}

LEVELS = ("ok", "optional", "critical")
NA = {"level": "na", "have": 0, "gaps": []}


def level_of(kind, role):
    """"must", "nice" or "skip" for a role of a kind; None when RULES has never heard of it."""
    if kind == "port" and role.startswith("mayor_") and role not in RULES["port"]:
        return "skip"                       # mayor_<rank>: one portrait per rank's certificate, made as a set
    return RULES.get(kind, {}).get(role)


def unclassified():
    """Roles the Media Library defines for an audited kind that RULES does not place: [[kind, role]]."""
    return [[kind, role] for kind in RULES for role, _ in media.KINDS[kind]["roles"] if level_of(kind, role) is None]


def _slot_only(it):
    """True for a picture made for one named slot (masthead, wallpaper, weather, ruling, certificate, rot),
    which web/media.js sceneOf() keeps out of every ordinary request and every fallback."""
    marks = [str(x).lower() for x in list(it.get("tags") or []) + list(it.get("roles") or [])]
    return any(m in ("certificate", "tax_good", "tax_bad", "tax-result", "reclining", "wallpaper", "master-shot",
                     "weather", "rot") or m.startswith(("masthead", "weather-", "rot-")) for m in marks)


def _pool(items, role):
    """The pictures a screen would pick from for this role: filed under it, or filed under no role at all."""
    return [i for i in items if not _slot_only(i) and (role == ANY or not i["roles"] or role in i["roles"])]


def _stand_in(items, kind):
    """What shows when a role has nothing of its own: any picture of a persona, else the kind's usual role."""
    return _pool(items, ANY if kind == "persona" else media.KINDS[kind]["default_role"])


def _name(kind, role):
    if role == ANY:
        return "picture"
    for key, label in media.KINDS[kind]["roles"]:
        if key == role and ":" in label:
            short = label.split(":")[0]
            return '"{}"'.format(short) if "picture" in short.lower() else '"{}" picture'.format(short)
    return '"{}" picture'.format(role)


def _cell(gaps, have, na=False):
    if na:
        return dict(NA)
    level = max((g["level"] for g in gaps), key=LEVELS.index, default="ok")
    return {"level": level, "have": have, "gaps": gaps}


def _row(kind, subject, label, items, must, nice, adult_roles, clean_na=False):
    clean = [i for i in items if not media.hidden_now(i, True, frozenset(), frozenset())]
    required, family, adult = [], [], []

    def gap(out, level, role, text):
        out.append({"level": level, "role": role, "text": text})

    for role in must:
        what = _name(kind, role)
        if not _pool(items, role):
            if _stand_in(items, kind):
                gap(required, "optional", role, "No {}: another picture stands in.".format(what))
            else:
                gap(required, "critical", role, "No {}: nothing to show.".format(what))
        if clean_na or not (_pool(items, role) or _stand_in(items, kind)):
            continue                                    # nothing at all is the required column's gap, not this one's
        if not (_pool(clean, role) or _stand_in(clean, kind)):
            gap(family, "critical", role, "No clean {}: family-friendly shows nothing.".format(what))
        elif not _pool(clean, role):
            gap(family, "optional", role, "No clean {}: family-friendly shows a stand-in.".format(what))
    for role in nice:
        what = _name(kind, role)
        if not _pool(items, role):
            gap(required, "optional", role, "No {}.".format(what))
        elif not clean_na and not _pool(clean, role):
            gap(family, "optional", role, "No clean {}.".format(what))
    for role in adult_roles:
        if _pool(items, role) and not any(i["nsfw"] for i in _pool(items, role)):
            gap(adult, "optional", role, "No adult {}.".format(_name(kind, role)))
    return {"kind": kind, "subject": subject, "label": label,
            "cells": {"required": _cell(required, len(items)),
                      "clean": _cell(family, len(clean), na=clean_na),
                      "adult": _cell(adult, sum(1 for i in items if i["nsfw"]), na=not adult_roles)}}


def _n(n, one, many):
    return "{} {}".format(n, one if n == 1 else many)


def _voice_cell(cid, problems):
    gaps, notes = [], []
    for p in problems:
        if p["character"] != cid:
            continue
        kind = p["problem"]
        if kind in VOICE_CRITICAL:
            gaps.append({"level": "critical", "role": kind, "text": VOICE_CRITICAL[kind]})
        elif kind in VOICE_OPTIONAL:
            gaps.append({"level": "optional", "role": kind, "text": VOICE_OPTIONAL[kind]})
        else:
            notes.append(p["detail"])
    return dict(_cell(gaps, 0 if any(g["role"] == "none" for g in gaps) else 1), notes=notes)


def _clips_cell(stats):
    """Lines with fixed wording are recorded the first time they are read, so an unrecorded or out-of-date
    clip costs a pause and a fee, never silence: optional."""
    stats = stats or {}
    gaps = []
    if stats.get("missing"):
        gaps.append({"level": "optional", "role": "missing",
                     "text": "{} not recorded yet.".format(_n(stats["missing"], "line", "lines"))})
    if stats.get("stale"):
        gaps.append({"level": "optional", "role": "stale",
                     "text": "{} out of date with her settings.".format(_n(stats["stale"], "clip", "clips"))})
    return _cell(gaps, int(stats.get("clips") or 0))


def _wording_cell(lines, spoken):
    """lines: the live bank lines (banks._line) of one speaker or story."""
    bare = sum(1 for x in lines if not x["twin"])
    broken = sum(1 for x in lines if "fields" in x["flags"])
    same = sum(1 for x in lines if x["same"])
    gaps = []
    if bare and spoken:
        gaps.append({"level": "critical", "role": "no_clean",
                     "text": "{} no clean version: family-friendly says the adult one.".format(
                         _n(bare, "spoken line has", "spoken lines have"))})
    elif bare:
        gaps.append({"level": "optional", "role": "no_clean",
                     "text": "{} no clean version (fine where the wording is already clean).".format(
                         _n(bare, "written line has", "written lines have"))})
    if broken:
        gaps.append({"level": "critical", "role": "fields",
                     "text": "{} different names or amounts from the adult wording.".format(
                         _n(broken, "clean version fills in", "clean versions fill in"))})
    if same and spoken:
        gaps.append({"level": "optional", "role": "same",
                     "text": "{} word for word the adult one.".format(_n(same, "clean version is", "clean versions are"))})
    return _cell(gaps, len(lines))


def _lines_by_owner(cfg, banks_list):
    """({persona: [spoken lines]}, {story owner: [written lines]}) from banks.view()["banks"], live lines only.
    A bank shared by the officers or the wardens gives each line to the one named in its key."""
    chars = cfg.get("characters") or {}
    spoken, story = {}, {}
    for b in banks_list:
        for x in b["lines"]:
            if x["retired"]:
                continue
            if b["kind"] != "spoken":
                story.setdefault(b["owner"], []).append(x)
                continue
            named = [part for part in x["key"].split(".") if part in chars]
            who = named[0] if named else b["owner"] if b["owner"] in chars else b["who"]
            if who in chars:
                spoken.setdefault(who, []).append(x)
    return spoken, story


def _sound(cfg):
    """The live answers of the three pages this audit borrows from."""
    import banks
    import config
    import engine
    import voiceclips
    import voicelib
    return (voicelib.check_cast(cfg.get("characters")), voiceclips.view(cfg, engine.TEXT)["personas"],
            banks.view(cfg, config.load_lang("en"))["banks"])


# ------------------------------------------------------------------------------- waivers and sign-offs --
class CoverageError(Exception):
    """Safe to show on the Admin page."""


def _blank_signs():
    return {"version": 1, "phone": {}, "waived": {}}


def load_signs():
    """{"phone": {event: {"at", "print"}}, "waived": {"kind:subject:column:role": {"at", "note"}}}."""
    try:
        with open(SIGN_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return _blank_signs()
    out = _blank_signs()
    for k in ("phone", "waived"):
        if isinstance(data.get(k), dict):
            out[k] = data[k]
    return out


def _save_signs(data):
    tmp = SIGN_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
    os.replace(tmp, SIGN_FILE)


def gap_key(kind, subject, col, role):
    return ":".join((kind, subject, col, role))


def screen_print(event):
    """A fingerprint of the files behind an event's phone screen ("" when one of them is missing)."""
    h = hashlib.sha1()
    try:
        for name in PHONE_SCREENS[event]:
            with open(os.path.join(media.WEB, name), "rb") as f:
                h.update(f.read())
    except OSError:
        return ""
    return h.hexdigest()[:16]


def sign(what, body):
    """The Admin page's four buttons: waive / unwaive a gap, phone / unphone an event's screen."""
    body = body or {}
    with _sign_lock:
        data = load_signs()
        if what in ("waive", "unwaive"):
            parts = [str(body.get(k) or "") for k in ("kind", "subject", "col", "role")]
            if not all(parts[:3]) or parts[2] not in dict(COLUMNS):
                raise CoverageError("That gap is not one the audit knows.")
            key = gap_key(*parts)
            if what == "waive":
                note = str(body.get("note") or "").strip()[:NOTE_CHARS]
                if not note:
                    raise CoverageError("Say why this gap is acceptable, so the next reader knows.")
                data["waived"][key] = {"at": int(time.time()), "note": note}
            else:
                data["waived"].pop(key, None)
        elif what in ("phone", "unphone"):
            event = str(body.get("subject") or "")
            if event not in PHONE_SCREENS:
                raise CoverageError("That event has no phone screen to sign off.")
            if what == "phone":
                mark = screen_print(event)
                if not mark:
                    raise CoverageError("That screen's files are missing, so there is nothing to sign off.")
                data["phone"][event] = {"at": int(time.time()), "print": mark}
            else:
                data["phone"].pop(event, None)
        else:
            raise CoverageError("Unknown request.")
        _save_signs(data)
    return {"ok": True}


def _phone_cell(event, signs):
    if event not in PHONE_SCREENS:
        return dict(NA)
    seen = signs["phone"].get(event)
    gaps = []
    if not seen:
        gaps.append({"level": "optional", "role": "unchecked", "text": "Not checked on a phone yet."})
    elif seen.get("print") != screen_print(event):
        gaps.append({"level": "optional", "role": "changed", "text": "Its files have changed since it was checked on {}.".format(
            time.strftime("%d %b %Y", time.localtime(seen.get("at") or 0)))})
    return dict(_cell(gaps, 0 if gaps else 1), signed=bool(seen), at=(seen or {}).get("at", 0))


def _harbours():
    try:
        with open(HARBOURS_FILE, encoding="utf-8") as f:
            return json.load(f).get("ports") or {}
    except FileNotFoundError:
        return {}


def _port_table_cell(port, items, harbours):
    layout = harbours.get(port)
    gaps = []
    if not layout:
        gaps.append({"level": "optional", "role": "harbour", "text": "No harbour painting: the Table stays on the chart while a captain is in port."})
    elif not any(i["id"] == layout.get("mediaId") and i["type"] == "image" and (not i["roles"] or "banner" in i["roles"])
                 for i in items):
        gaps.append({"level": "critical", "role": "harbour_art", "text": "Its harbour painting ({}) is not a banner picture in the Media Library: "
                     "the Table shows nothing for it.".format(layout.get("mediaId"))})
    return _cell(gaps, 0 if gaps else 1)


def _event_table_cell(event, bank_sizes, ships, by):
    gaps = []
    bank = EVENT_TABLE.get(event)
    if bank and not bank_sizes.get(bank):
        gaps.append({"level": "optional", "role": "gm_line", "text": "The Game Master has no line for it ({}).".format(bank)})
    if event == TABLE_ROW:
        bare = [label for key, label in ships if not any("topdown" in i["roles"] for i in by.get(("ship", key), []))]
        if bare:
            gaps.append({"level": "optional", "role": "topdown", "text": "{} no top-down piece, so the Table draws a plain marker: {}.".format(
                _n(len(bare), "ship type has", "ship types have"), ", ".join(bare))})
    elif not bank:
        return dict(NA)
    return _cell(gaps, 0 if gaps else 1)


def _apply_waivers(row, waived):
    for col, cell in row["cells"].items():
        kept, put_by = [], []
        for g in cell["gaps"]:
            w = waived.get(gap_key(row["kind"], row["subject"], col, g["role"]))
            if w:
                put_by.append(dict(g, note=w.get("note", ""), at=w.get("at", 0)))
            else:
                kept.append(g)
        if put_by:
            cell["gaps"], cell["waived"] = kept, put_by
            cell["level"] = max((g["level"] for g in kept), key=LEVELS.index, default="ok")


def _on_disk(url):
    p = media.path_for(url)
    return bool(p and os.path.isfile(p))


def build(cfg, lib=None, exists=_on_disk, sound=None, signs=None, harbours=None):
    """The matrix: {"columns", "groups": [{"id", "label", "rows"}], "totals", "headline", "unclassified"}.
    sound is (voicelib.check_cast(...), voiceclips.view(...)["personas"], banks.view(...)["banks"])."""
    lib = lib or media.load(cfg)
    signs = signs if signs is not None else load_signs()
    harbours = harbours if harbours is not None else _harbours()
    problems, clip_stats, banks_list = sound if sound is not None else _sound(cfg)
    spoken, story = _lines_by_owner(cfg, banks_list)
    bank_sizes = {b["id"]: sum(1 for x in b["lines"] if not x["retired"]) for b in banks_list}
    by = {}
    for it in lib["items"]:
        if it.get("enabled") and it.get("subject") and exists(it["url"]):
            by.setdefault((it["kind"], it["subject"]), []).append(it)
    names = media.subjects(cfg)
    split = {kind: ([r for r, lv in RULES[kind].items() if lv == "must"], [r for r, lv in RULES[kind].items() if lv == "nice"])
             for kind in ("persona", "port")}

    ports = [_row("port", key, label, by.get(("port", key), []), *split["port"], ADULT_ROLES["port"])
             for key, label in names["port"]]
    personas = []
    for key, label in names["persona"]:
        actor = cast.played_by(cfg, key)                # a Brand role played by someone else shows her pictures
        personas.append(_row("persona", key, label, by.get(("persona", actor), []), *split["persona"],
                             ADULT_ROLES["persona"]))
        personas[-1]["cells"].update(voice=_voice_cell(key, problems), clips=_clips_cell(clip_stats.get(key)),
                                     wording=_wording_cell(spoken.get(key, []), True))
    events = []
    for key, label in names["scene"]:
        must = SCENE_MUST.get(key, [])
        events.append(_row("scene", key, label, by.get(("scene", key), []), must, [] if must else [ANY], [],
                           clean_na=key in ADULT_ONLY_SCENES))
        events[-1]["cells"].update(voice=dict(NA), clips=dict(NA), wording=dict(NA))
    for key, label in EXTRA_EVENTS:
        events.append({"kind": "scene", "subject": key, "label": label,
                       "cells": {c: dict(NA) for c in ("required", "clean", "adult", "voice", "clips", "wording")}})
    for row in events:
        key = row["subject"]
        if key in EVENT_STORY:
            row["cells"]["wording"] = _wording_cell(story.get(EVENT_STORY[key], []), False)
        row["cells"].update(table=_event_table_cell(key, bank_sizes, names["ship"], by), phone=_phone_cell(key, signs))
    for row in ports:
        row["cells"].update(voice=dict(NA), clips=dict(NA), wording=dict(NA),
                            table=_port_table_cell(row["subject"], by.get(("port", row["subject"]), []), harbours),
                            phone=dict(NA))
    for row in personas:
        row["cells"].update(table=dict(NA), phone=dict(NA))

    groups = [{"id": "ports", "label": "Ports", "rows": ports}, {"id": "personas", "label": "Personas", "rows": personas},
              {"id": "events", "label": "Events", "rows": events}]
    totals = {"critical": 0, "optional": 0, "ok": 0, "na": 0, "waived": 0}
    for g in groups:
        for row in g["rows"]:
            _apply_waivers(row, signs["waived"])
            totals["waived"] += sum(len(cell.get("waived") or []) for cell in row["cells"].values())
            for cell in row["cells"].values():
                totals[cell["level"]] += 1
    return {"columns": COLUMNS, "groups": groups, "totals": totals, "unclassified": unclassified(),
            "headline": "{} critical gaps, {} optional gaps".format(totals["critical"], totals["optional"])}


def main(argv):
    import config
    only = [a for a in argv[1:] if a in LEVELS]
    report = build(config.load())
    out = [report["headline"], ""]
    labels = dict(COLUMNS)
    for g in report["groups"]:
        for row in g["rows"]:
            for col, cell in row["cells"].items():
                for x in cell["gaps"]:
                    if not only or x["level"] in only:
                        out.append("{:<8} {:<9} {:<34} {:<17} {}".format(
                            x["level"], g["label"], row["label"][:34], labels[col], x["text"]))
    for kind, role in report["unclassified"]:
        out.append("UNCLASSIFIED role {} / {}: add it to coverage.RULES".format(kind, role))
    sys.stdout.buffer.write(("\n".join(out) + "\n").encode("utf-8", "replace"))


if __name__ == "__main__":
    main(sys.argv)
