"""Scene Theatre (Admin > Scene Theatre): pick a story and play it on the real game screen.

Each scene is a throwaway game with one Captain, driven through the real entry points (jail.py, legend.py,
storm.py, engine._check_promotions), so the lines, figures and pictures are what a player would get. web/theatre-stage.html shows it.

Nothing here touches the live game: the throwaway game has no on_event (so no journal), it is never saved, and
the server builds it with the dialogue counters paused (usage.paused). It uses the settings in force and never
calls engine.configure, which would change the rules under the running game.
"""
import copy
import random
import secrets
import threading
from collections import OrderedDict

import cast
import engine
import jail
import journal
import legend
import legend_cast
import legend_tales
import storm

KEEP = 12                       # scenes remembered, so "Serve the month" and the Legend's choices have a game to act on
CAPTAIN = "Preview"
PID = "p1"
STAGES = (("arrest", "The arrest"), ("month", "A month inside"), ("release", "Walking out"),
          ("plea", "The plea deal"))
PLEA_CHARGES = ("contraband", "slip", "desk")
LEGEND_GOODS = {"tea": 40, "rice": 30, "silk": 20}
BANDS = (("rough", "Rough (a notice)"), ("heavy", "Heavy"), ("savage", "Savage"))
BAND_SEAS = {"rough": (1, 2), "heavy": (2, 3, 1), "savage": (3, 2)}     # weather levels tried for each band
FLEETS = (1, 3, 6)
STORM_GOODS = ("silk", "tea", "rice", "opium")
STORM_TRIES = 900               # dice rolled while looking for the storm that was asked for
STORM_ORDER = ("open", "cargo", "guns", "hull", "land", "close")      # as the report reads
SAMPLE_VOYAGES = 14             # a real commission counts these from the journal; the theatre has none

_sessions = OrderedDict()
_lock = threading.Lock()


class TheatreError(Exception):
    pass


def catalog():
    """What can be picked."""
    ports = [{"id": k, "name": p["name"]} for k, p in engine.PORTS.items()]
    charges = [{"id": c, "name": engine.TEXT.get("jail.charge." + c, c), "plea": c in PLEA_CHARGES}
               for c in jail.CHARGES]
    people = cast.public_cast(engine.CFG)
    tellers = [{"id": t, "name": (people.get(t) or {}).get("name") or t} for t in legend_cast.STORYTELLERS]
    tales = []
    for tid, tale in legend_tales.TALES.items():
        chapters = [{"id": ch["id"], "title": ch["title"], "where": ch.get("where"), "flags": _flags(ch)}
                    for ch in tale["chapters"]]
        tales.append({"id": tid, "title": tale["title"], "teller": tale.get("teller"), "chapters": chapters})
    return {"jail": {"ports": ports, "charges": charges, "stages": [{"id": k, "name": n} for k, n in STAGES],
                     "max_months": int(jail.rules()["max_months"])},
            "legend": {"tales": tales, "tellers": tellers, "ports": ports},
            "storm": {"bands": [{"id": k, "name": n} for k, n in BANDS],
                      "ships": [{"id": k, "name": s["name"]} for k, s in engine.SHIPS.items()],
                      "fleets": list(FLEETS), "ports": ports},
            "promotion": {"ranks": [{"id": r["id"], "name": r["title"]} for r in engine.CFG["ranks"][1:]],
                          "ports": ports},
            "chronicle": {"games": _chronicles()}}


def _chronicles():
    """Finished games, newest first. The Voyage Chronicle is a page of its own that reads a recorded game, so the
    stage shows it as it is: nothing is played or built here."""
    out = []
    for g in journal.games():
        if g.get("phase") != "ended":
            continue
        firms = ", ".join(str(p.get("firm") or p.get("name")) for p in g.get("players") or []) or g["id"]
        when = "{} years".format(g["years"]) if g.get("years") else ""
        out.append({"id": g["id"], "name": " · ".join(x for x in (firms[:60], when, str(g.get("date") or "")) if x)})
    return out


def _flags(ch):
    """The earlier choices this chapter reads: they change how it opens or where its dice fall."""
    found = {flag for flag, _node in ch["start"] if flag}
    for node in ch["nodes"].values():
        found.update(node.get("roll_if") or {})
    return sorted(found)


# ------------------------------------------------------------- building --
def _new_game():
    g = engine.Game()
    g.s["game_id"] = "theatre-" + secrets.token_hex(6)
    g.join(CAPTAIN, "")
    g.act(PID, {"type": "start"}, present=g.s["order"])
    p = g.s["players"][PID]
    p["cash"] = 250000
    return g, p


def _port(spec, fallback="hongkong"):
    port = spec.get("port") or fallback
    if port not in engine.PORTS:
        raise TheatreError("There is no port called {}.".format(port))
    return port


def _caught_line(p, charge, port):
    """The Captain's Log line of whoever made the arrest: the jail story's first screen speaks it."""
    name = engine.PORTS[port]["name"]
    home = engine.PORTS[engine.home_of(p)]["name"]
    cargo = engine.contraband()
    what = engine.GOODS[cargo[0]]["name"] if cargo else "contraband"
    fine = engine.money(4200)
    lines = {
        "slip": ("l.slip_caught", {"port": name}),
        "contraband": ("l.seized", {"qty": 12, "contraband": what.lower(), "Contraband": what, "fine": fine}),
        "desk": ("l.customs_caught", {"port": name, "total": engine.money(5600), "fine": fine}),
        "debt": ("l.collectors", {"home": home}),
        "bankrupt": ("l.bankrupt", {"home": home, "stake": engine.money(2000), "ship": "lorcha"}),
        "hostile": ("l.band_hostile", {"port": name}),
        "standing": ("l.band_hostile", {"port": name}),
    }
    if charge in lines:
        key, words = lines[charge]
        p["log"].append(engine.tx(key, **words))


def _jail(g, p, spec):
    port = _port(spec)
    stage = spec.get("stage") or "arrest"
    if stage not in dict(STAGES):
        raise TheatreError("There is no jail stage called {}.".format(stage))
    charge = spec.get("charge") or "contraband"
    if charge not in jail.CHARGES:
        raise TheatreError("There is no charge called {}.".format(charge))
    try:
        months = max(1, min(int(spec.get("months") or 3), int(jail.rules()["max_months"])))
    except (TypeError, ValueError):
        raise TheatreError("Months must be a number.")
    p["port"] = port
    p["cargo"] = {k: v for k, v in {"tea": 40, "rice": 60, "spices": 20}.items() if k in engine.GOODS}
    p["basis"] = {k: engine.GOODS[k]["base"] for k in p["cargo"]}
    p["log"] = []
    if stage == "plea":
        if charge not in PLEA_CHARGES:
            charge = PLEA_CHARGES[0]
        amount = int(g.worth(p) * 0.2 + float(jail.rules()["big_min"]))
        if not jail.offer_plea(g, p, amount, charge, port, "fine"):
            raise TheatreError("No plea can be offered: the jail or its plea deal is switched off in "
                               "Pirates & Customs.")
        return
    fresh = stage == "arrest" and not charge.startswith("plea_")
    if fresh:
        _caught_line(p, charge, port)
    jail.lock_up(g, p, months, charge, port=port, fresh=fresh)
    if stage == "month" and months > 1:
        _serve(g, p)
    elif stage == "release":
        while jail.jailed(p):
            _serve(g, p)


def _serve(g, p):
    """One month goes by in the cell, as at the turn of a real month."""
    p["log"] = []
    jail.month(g, p, [])
    g.s["turn"] += 1
    p["ready"] = False


def _legend(g, p, spec):
    tid = spec.get("tale")
    tale = legend_tales.TALES.get(tid)
    if not tale:
        raise TheatreError("There is no Legend called {}.".format(tid))
    try:
        chapter = int(spec.get("chapter") or 0)
        ch = tale["chapters"][chapter] if chapter >= 0 else None
    except (TypeError, ValueError, IndexError):
        ch = None
    if not ch:
        raise TheatreError("That Legend has no such chapter.")
    teller = spec.get("teller") or tale.get("teller")
    if teller not in legend_cast.STORYTELLERS:
        teller = legend_cast.STORYTELLERS[0]
    flag = spec.get("flag") or ""
    if flag and flag not in _flags(ch):
        raise TheatreError("That chapter does not read the earlier choice {}.".format(flag))
    p["port"] = _port(spec, ch.get("where") or tale.get("start", {}).get("port") or "hongkong")
    p["cargo"] = {k: v for k, v in LEGEND_GOODS.items() if k in engine.GOODS}
    p["basis"] = {k: engine.GOODS[k]["base"] for k in p["cargo"]}
    legend._state(p)["runs"][tid] = {"ch": chapter, "due": g.s["turn"], "flags": [flag] if flag else [],
                                     "teller": teller}
    legend._open(g, p, tid, chapter, p["port"])


def _storm(g, p, spec):
    """The storm asked for, found by rolling the storm's own dice until one fits: the damage, the ports ranked and
    the landing are all storm.hit's."""
    band = spec.get("band") or "heavy"
    if band not in BAND_SEAS:
        raise TheatreError("There is no storm called {}.".format(band))
    kind = spec.get("ship") or "lorcha"
    if kind not in engine.SHIPS:
        raise TheatreError("There is no ship called {}.".format(kind))
    try:
        fleet = max(1, min(int(spec.get("fleet") or 3), max(FLEETS)))
    except (TypeError, ValueError):
        raise TheatreError("The fleet must be a number of ships.")
    want = _port(spec) if spec.get("port") else None
    p["ships"] = []
    for _ in range(fleet):
        p["ships"].append(g._new_ship(kind, guns=engine.SHIPS[kind]["slots"]))
    goods = [k for k in STORM_GOODS if k in engine.GOODS]
    each = max(1, int(g.capacity(p) * 0.8) // max(1, len(goods)))
    p["cargo"] = {k: each for k in goods}
    p["basis"] = {k: engine.GOODS[k]["base"] for k in goods}
    # A rough storm leaves the fleet on course, so it sails for the wanted port; a worse one blows it there.
    routes = [(a, b) for a in engine.PORTS for b in engine.PORTS if a != b
              and (not want or (b == want if band == "rough" else want not in (a, b)))]
    random.shuffle(routes)
    before = copy.deepcopy(g.s)
    seas = BAND_SEAS[band]
    for n in range(STORM_TRIES):
        origin, dest = routes[n % len(routes)]
        level = seas[(n // len(routes)) % len(seas)]
        g.s = copy.deepcopy(before)
        g.s["game_id"] = "theatre-" + secrets.token_hex(6)
        p = g.s["players"][PID]
        p["port"] = origin
        if storm.band_of(storm.severity(g, p, level, 1.0, storm._dice(g, p))[0]) != band:
            continue
        report = storm.hit(g, p, {"origin": origin, "dest": dest}, level, 1.0, [])
        if report and (not want or report["landing"]["port"] == want):
            p["port"] = report["landing"]["port"]
            return
    where = " that lands in " + engine.PORTS[want]["name"] if want else ""
    raise TheatreError("The storm rules in force never produced a {} storm{} for this fleet.".format(band, where))


def _promotion(g, p, spec):
    """A house worth just enough for the rank, in its home port: the engine commissions it itself."""
    ranks = engine.CFG["ranks"]
    ids = [r["id"] for r in ranks]
    rank = spec.get("rank") or ids[1]
    if rank not in ids[1:]:
        raise TheatreError("There is no promotion to {}.".format(rank))
    at = ids.index(rank)
    p["home"] = p["port"] = _port(spec)
    p["rank_id"] = ids[at - 1]
    p["cargo"], p["basis"], p["promotions"] = {}, {}, []
    p["cash"], p["bank"], p["debt"] = 0.0, 0.0, 0.0
    if engine.tiers_on():       # only the market step this rank brings, not every one below it
        p["tier"] = sum(1 for k in (engine.R["tiers"].get("steps") or ()) if k in ids and ids.index(k) < at)
    gap = max(0, engine.rank_thresholds(g.s.get("years"))[at]) + 1 - g.worth(p)
    p["cash" if gap >= 0 else "debt"] = float(abs(gap))
    g._check_promotions()
    if p.get("rank_id") != rank or not p.get("promotions"):
        raise TheatreError("The rank rules in force do not give a promotion to {} on its own.".format(
            ranks[at]["title"]))


BUILD = {"jail": _jail, "legend": _legend, "storm": _storm, "promotion": _promotion}


def play(spec):
    """A new scene. Returns its session id."""
    build = BUILD.get(spec.get("kind"))
    if not build:
        raise TheatreError("The theatre cannot play that yet.")
    g, p = _new_game()
    try:
        build(g, p, spec)
    except engine.GameError as e:
        raise TheatreError(str(e))
    sid = secrets.token_urlsafe(9)
    with _lock:
        _sessions[sid] = {"game": g, "kind": spec["kind"]}
        while len(_sessions) > KEEP:
            _sessions.popitem(last=False)
    return sid


# -------------------------------------------------------------- playing --
def _session(sid):
    with _lock:
        s = _sessions.get(sid)
    if not s:
        raise TheatreError("That scene has expired. Press Replay.")
    return s


def act(sid, a):
    """What the Captain tapped on the stage."""
    s = _session(sid)
    g = s["game"]
    p = g.s["players"][PID]
    kind = a.get("type")
    try:
        if s["kind"] == "jail" and kind == "plea":
            p["log"] = []
            jail.act_plea(g, p, a)
        elif s["kind"] == "jail" and kind == "jail_serve":
            jail.act_jail(g, p, kind)
            _serve(g, p)
        elif s["kind"] == "jail" and kind == "jail_free":
            jail.act_jail(g, p, kind)
        elif s["kind"] == "legend" and kind == "legend":
            legend.act(g, p, a)
        elif s["kind"] == "legend" and kind == "next_chapter":
            _next_chapter(g, p)
        elif s["kind"] == "storm" and kind == "storm_ack":
            storm.act_ack(g, p, a)
        elif s["kind"] == "promotion" and kind == "promotion_ack":
            g.act(PID, dict(a, type=kind), present=[PID])
        else:
            raise TheatreError("The theatre cannot do that.")
    except engine.GameError as e:
        raise TheatreError(str(e))


def _next(p):
    """(tale, chapter index) of a Legend with another chapter waiting, or None."""
    for tid, run in sorted((p.get("legends") or {}).get("runs", {}).items()):
        if not p.get("legend") and run["ch"] < len(legend_tales.TALES[tid]["chapters"]):
            return tid, run["ch"]
    return None


def _next_chapter(g, p):
    """Skip the months between chapters, keeping what was chosen."""
    found = _next(p)
    if not found:
        raise TheatreError("There is no further chapter.")
    tid, ch_i = found
    p["legends"]["runs"][tid]["due"] = g.s["turn"] = max(g.s["turn"] + 1, p["legends"]["runs"][tid]["due"])
    p["port"] = legend_tales.TALES[tid]["chapters"][ch_i].get("where") or p["port"]
    legend._open(g, p, tid, ch_i, p["port"])


def state(sid):
    """(what the stage's screens read as S, what the theatre itself needs to know)."""
    s = _session(sid)
    g = s["game"]
    p = g.s["players"][PID]
    view = g.view(PID, {PID})
    view["game_id"] = g.s["game_id"]
    extra = {"next_chapter": None, "beat_keys": [k for _who, k in legend.speakers(p["legend"])] if p.get("legend") else []}
    found = _next(p) if s["kind"] == "legend" else None
    if found:
        extra["next_chapter"] = legend_tales.TALES[found[0]]["chapters"][found[1]]["title"]
    return view, extra


def clip_ids(said, family=False):
    """The clip ids a scene's voices would play, from the S.voice tree ({u, f?} wherever they sit)."""
    out = []

    def walk(v):
        if isinstance(v, dict):
            url = (family and v.get("f")) or v.get("u")
            if isinstance(url, str) and url.startswith("/voice/"):
                out.append(url[len("/voice/"):-len(".mp3")])
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(said)
    return list(dict.fromkeys(out))


def lines(me, said, match, beat_keys=()):
    """Every keyed line this state of the scene holds: [{key, who, text, clip}], clip being the id of its
    recording or "". `said` is the S.voice tree; `match` finds the wording key of a finished line
    (voice.PLAN.matcher.match); `beat_keys` are the keys of a Legend's lines on screen (state()). Captions the
    screen draws from its own banks are found by the stage."""
    out = []

    def add(key, text, who="", clip=None):
        url = (clip or {}).get("u") or ""
        out.append({"key": key or "", "text": text or "", "who": who or (clip or {}).get("c") or "",
                    "clip": url[len("/voice/"):-len(".mp3")] if url.startswith("/voice/") else ""})

    def nth(name, i):
        got = said.get(name) or []
        return got[i] if i < len(got) else None

    for part in (said.get("jail") or {}).values():
        if part and part.get("text"):
            add(match(part["text"])[0], part["text"], clip=part.get("clip"))
    L = me.get("legend")
    if L:
        for i, beat in enumerate(L.get("beats") or []):
            add(beat_keys[i] if i < len(beat_keys) else "", beat["text"], beat["who"], nth("legend", i))
        for c in L.get("choices") or []:
            add("legend.{}.{}.{}.c.{}".format(L["tale"], L["chapter_id"], L["node"], c["key"]), c["label"])
    gift = me.get("honour")
    if gift and gift.get("say"):
        add(match(gift["say"])[0], gift["say"], gift.get("who"), nth("honour", 0))
    report = me.get("storm")
    if report:
        landing = report.get("landing") or {}
        words = engine._Safe(
            goods=", ".join("{} {}".format(c["qty"], engine.GOODS.get(c["good"], {}).get("name", c["good"]).lower())
                            for c in report.get("cargo") or []),
            port=engine.PORTS.get(landing.get("port"), {}).get("name", ""),
            yard=engine.PORTS.get(landing.get("yard_port"), {}).get("name", ""))
        said_as = report.get("lines") or {}
        if not report.get("card"):                       # a squall's notice shows her opening line only
            said_as = {k: v for k, v in said_as.items() if k == "open"}
        for name, key in sorted(said_as.items(), key=lambda kv: STORM_ORDER.index(kv[0])):
            text, who = str(engine.TEXT.get(key, key)).format_map(words), "narrator"
            if text.startswith("Powder: "):
                text, who = text[len("Powder: "):], "bosun"
            add(key, text, who, (said.get("storm") or {}).get(name))
    promo = me.get("promotion")
    if promo and promo.get("text"):
        add(match(promo["text"])[0], promo["text"], "mayor", nth("promotion", 0))
    return out
