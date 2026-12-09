"""Scene Theatre (Admin > Scene Theatre): pick a story and play it on the real game screen.

Each scene is a throwaway game with one Captain, driven through the real entry points (jail.py, legend.py,
storm.py, engine._check_promotions, robbery.py, mayor_commission.py, honour.py and the engine's own standing
bands), so the lines, figures and pictures are what a player would get. web/theatre-stage.html shows it.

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
import finale
import honour
import jail
import journal
import legend
import legend_cast
import legend_tales
import mayor_commission
from mayor_dilemmas import DILEMMAS
import robbery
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
ROBBERIES = (("street", "Robbed in the street"), ("house", "The warehouse broken into"))
ROBBERY_STOCK = {"tea": 120, "silk": 60, "rice": 200}
HOUSE_SILVER = 2000000          # the house a Mayor's Dilemma is staged for: rich enough for any cargo
SHARES = (("flag", "Li Yue's Flag"), ("legend", "A Legend's share"))
FLAG_FLEET = 6                  # war junks in each of Li Yue's fleets sunk for her flag
SHOWS = ("opening", "finale")   # the two ceremonies (web/ceremony.js)
OPENING_SECS = 11               # the countdown server.py gives a game when the host presses Start
ENEMIES = (("pirates", "Pirate junks"), ("lord", "The pirate lord's war fleet"))
SEA_ROLLS = {"pirates": "pirates", "lord": "pirate_lord"}       # the engine's roll (engine._chance) for each enemy
SEA_ROLLS_OFF = ("storm", "protection")                           # and the rolls that would spoil the meeting
HOLDS = (("legal", "Honest cargo"), ("contraband", "Contraband aboard"))
DESK_GOODS = ("silk", "tea", "rice")
DESK_SHIP, DESK_FLEET = "lorcha", 3     # a hold big enough for a manifest worth lying about
AFTER_BATTLE = ("customs", "robbery", "mayor_commission", "promotion", "storm", "legend")   # the landing's own stories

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
            "robbery": {"kinds": [{"id": k, "name": n} for k, n in ROBBERIES], "ports": ports},
            "commission": {"slots": [{"id": k, "name": n} for k, n in _dilemma_scenes()],
                           "ports": ports},
            "standing": {"bands": [{"id": i, "name": engine.TEXT.get("stat.standing_" + b, b)}
                                   for i, b in enumerate(engine.Game.BANDS)],
                         "whys": [{"id": w, "name": engine.TEXT["band.why." + w]} for w in _whys()], "ports": ports},
            "share": {"kinds": [{"id": k, "name": n} for k, n in SHARES], "tellers": tellers, "ports": ports,
                      "tales": [{"id": t["id"], "title": t["title"], "teller": t["teller"]} for t in tales
                                if len(_right_answers(t["id"])) >= honour.legend_need()]},
            "battle": {"enemies": [{"id": k, "name": n} for k, n in ENEMIES],
                       "ships": [{"id": k, "name": s["name"]} for k, s in engine.SHIPS.items()],
                       "fleets": list(FLEETS), "ports": ports},
            "desk": {"holds": [{"id": k, "name": n} for k, n in HOLDS], "ports": ports},
            "finale": {"games": _chronicles()},
            "chronicle": {"games": _chronicles()}}


def _whys():
    """The reasons a standing band moves that have a line of their own on the Standing Story."""
    return sorted(k[len("band.why."):] for k in engine.TEXT
                  if k.startswith("band.why.") and not k.endswith("_word") and k != "band.why.other")


def _right_answers(tid):
    """One rightly answered question from each chapter of a Legend that has one, as legend.act keeps them."""
    out = []
    for i, ch in enumerate(legend_tales.TALES[tid]["chapters"]):
        for node, choices in sorted((ch.get("right") or {}).items()):
            if choices:
                out.append({"ch": i, "chapter": ch["id"], "node": node, "choice": choices[0], "right": True,
                            "port": ch.get("where")})
                break
    return out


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
        "mayor": ("l.revenge.jail", {}),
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


def _fresh_deck(p, *banks):
    """A house's lines come round in an order set by its name, and every scene's Captain has the same name:
    start these banks somewhere new, so Replay brings another of her lines."""
    for bank in banks:
        p.setdefault("decks", {})[bank] = {"n": random.randrange(10000)}


def _robbery(g, p, spec):
    """Magpie's month: the mugging as the month's end does it, or the engine's own warehouse break-in with the
    odds set aside. robbery.settle then tells it, as it does when the month has no other story."""
    what = spec.get("what") or "street"
    if what not in dict(ROBBERIES):
        raise TheatreError("There is no robbery called {}.".format(what))
    port = _port(spec)
    b = engine.R["bank"]
    p["home"] = p["port"] = port
    p["log"] = []
    _fresh_deck(p, "l.robbed", "l.wh_robbed")
    if what == "street":
        lost = int(p["cash"] * g.rng.uniform(b["mug_min"], b["mug_max"]))
        p["cash"] -= lost
        p["log"].append(engine.tx(g._draw(p, "l.robbed") or "l.robbed", lost=engine.money(lost)))
        robbery.note(g, p, "street", port, value=lost, silver=int(lost), left=int(p["cash"]))
    else:
        p["wh"] = {k: v for k, v in ROBBERY_STOCK.items() if k in engine.GOODS}
        p["basis"] = dict(p.get("basis") or {}, **{k: engine.GOODS[k]["base"] for k in p["wh"]})
        g._rob_warehouses(p, [], dict(b, whrob_chance=2.0, whrob_rep=0.0), g.rng)
    if not robbery.settle(g, p):
        raise TheatreError("No Robbery Story can be told: it is switched off in the rules.")


def _dilemma_scenes():
    """The Mayor's scenes: every dilemma in the library, then every back-stab as "revenge_<card>"."""
    return [(d["key"], engine.TEXT["md.{}.title".format(d["key"])]) for d in DILEMMAS]         + [("revenge_" + c, "Revenge: " + c) for c in mayor_commission.CARDS]


def _commission(g, p, spec):
    """A dilemma put to a rich house at home, or one of the back-stabs, by mayor_commission's own hand."""
    slot = spec.get("slot") or DILEMMAS[0]["key"]
    if slot not in [k for k, _ in _dilemma_scenes()]:
        raise TheatreError("The Mayor has no dilemma called {}.".format(slot))
    if mayor_commission.rules() is None:
        raise TheatreError("The Mayor's Dilemma is switched off in the rules.")
    p["home"] = p["port"] = _port(spec)
    p["contracts"], p["log"], p["bank"], p["debt"], p["cash"] = [], [], 0.0, 0.0, float(HOUSE_SILVER)
    for key in ("mayor_commission", "mayor_revenge", "revenge_due", "gouge", "shakedown", "tipped", "yard_gouge"):
        p.pop(key, None)
    if slot.startswith("revenge_"):
        p["cargo"] = {k: v for k, v in ROBBERY_STOCK.items() if k in engine.GOODS}
        p["wh"] = dict(p["cargo"])
        p["debt"], p["protect"] = float(HOUSE_SILVER) / 4, 6
        for sh in p["ships"]:
            sh["hull"], sh["guns"] = max(1, sh["hull"] // 2), engine.SHIPS[sh["type"]]["slots"]
        mayor_commission.strike(g, p, [], card=slot[len("revenge_"):])
    elif not mayor_commission.open_dilemma(g, p, slot):
        raise TheatreError("That dilemma can't be put to a house in this port under these rules.")


def _standing(g, p, spec):
    """Standing in a port carried from one band to another by the engine's own sum (_gain_rep)."""
    if not g.standing_on():
        raise TheatreError("Standing bands are switched off in the rules.")
    port = _port(spec)
    try:
        was, now = int(spec.get("from", 2)), int(spec.get("to", 1))
    except (TypeError, ValueError):
        raise TheatreError("A standing band is a number from 0 to 4.")
    last = len(g.BANDS) - 1
    if not (0 <= was <= last and 0 <= now <= last) or was == now:
        raise TheatreError("Standing must move from one band to another.")
    why = spec.get("why") or _whys()[0]
    if why not in _whys():
        raise TheatreError("Standing never moves for {}.".format(why))
    p["port"] = port
    p["log"], p["bands"] = [], []
    p["rep"][port] = was * 20 + 10.0
    g._gain_rep(p, port, (now - was) * 20.0, why)


def _share(g, p, spec):
    """An honour earned the way the game earns it: Li Yue's war fleet sunk often enough, or a Legend answered
    rightly, each step reported to honour.py."""
    kind = spec.get("honour") or "flag"
    if kind not in honour.KINDS:
        raise TheatreError("There is no share called {}.".format(kind))
    port = _port(spec)
    p["port"] = port
    if kind == "flag":
        for _ in range(honour.flag_need(g)):
            g.s["turn"] += 2
            honour.on_lord_win(g, p, {"dest": port, "n": FLAG_FLEET})
    else:
        tid = spec.get("tale") or next(iter(legend_tales.TALES))
        tale = legend_tales.TALES.get(tid)
        if not tale:
            raise TheatreError("There is no Legend called {}.".format(tid))
        teller = spec.get("teller") or tale.get("teller")
        if teller not in legend_cast.STORYTELLERS:
            teller = legend_cast.STORYTELLERS[0]
        answers = [dict(a, port=a["port"] or port) for a in _right_answers(tid)]
        honour.on_legend_closed(g, p, {"tale": tid, "teller": teller, "port": port}, {"answers": answers})
    if not honour.pending(p):
        raise TheatreError("That share cannot be earned under the rules in force.")


def _battle(g, p, spec):
    """A fleet puts to sea and the real month is turned with its Captain at the screen: the three rolls that
    decide what a voyage meets are settled beforehand (no storm, and the enemy asked for), and everything after
    that is the engine's own, from the muster to the Reckoning and the landing."""
    enemy = spec.get("enemy") or "pirates"
    if enemy not in dict(ENEMIES):
        raise TheatreError("There is no enemy called {}.".format(enemy))
    kind = spec.get("ship") or "lorcha"
    if kind not in engine.SHIPS:
        raise TheatreError("There is no ship called {}.".format(kind))
    try:
        fleet = max(1, min(int(spec.get("fleet") or 3), max(FLEETS)))
    except (TypeError, ValueError):
        raise TheatreError("The fleet must be a number of ships.")
    dest = _port(spec) if spec.get("port") else random.choice([k for k in engine.PORTS if k != p["port"]])
    if dest == p["port"]:
        p["port"] = next(k for k in engine.PORTS if k != dest)
    p["ships"] = [g._new_ship(kind, guns=engine.SHIPS[kind]["slots"]) for _ in range(fleet)]
    goods = [k for k in STORM_GOODS if k in engine.GOODS]
    each = max(1, int(g.capacity(p) * 0.8) // max(1, len(goods)))
    p["cargo"] = {k: each for k in goods}
    p["basis"] = {k: engine.GOODS[k]["base"] for k in goods}
    p["protect"], p["dest"], p["ready"], p["orders"] = 0, dest, True, "fight"
    meets = SEA_ROLLS[enemy]
    roll = g._chance

    def settled(odds, what, label, who=None, **data):
        if what in SEA_ROLLS.values() or what in SEA_ROLLS_OFF:
            odds = 1.0 if what == meets else 0.0
        return roll(odds, what, label, who, **data)
    g._chance = settled               # for the whole voyage: the other enemy does not turn up after the fight
    g.resolve("all_ready", present=[PID])
    if g.battle_view(p) is None:
        raise TheatreError("No fight began: sea battles at the Captain's screen are switched off in the rules, "
                           "or friends in port warned the fleet off.")


def _desk(g, p, spec):
    """A loaded fleet drops anchor in a port that is not its home, and the engine sets the Port Authority's desk."""
    hold = spec.get("hold") or "legal"
    if hold not in dict(HOLDS):
        raise TheatreError("There is no hold called {}.".format(hold))
    port = _port(spec, "shanghai")
    if not engine.R["customs"]["enabled"]:
        raise TheatreError("The Port Authority is switched off in the rules.")
    p["home"] = next(k for k in engine.PORTS if k != port)
    p["port"] = port
    p["ships"] = [g._new_ship(DESK_SHIP, guns=0) for _ in range(DESK_FLEET)] if DESK_SHIP in engine.SHIPS else p["ships"]
    goods = [k for k in DESK_GOODS if k in engine.GOODS] + (engine.contraband()[:1] if hold == "contraband" else [])
    each = max(1, int(g.capacity(p) * 0.8) // max(1, len(goods)))
    p["cargo"] = {k: each for k in goods}
    p["basis"] = {k: engine.GOODS[k]["base"] for k in goods}
    p["log"] = []
    g._open_customs(p)
    if (p.get("customs") or {}).get("status") != "declare":
        raise TheatreError("{} asks no tax of this cargo under the rules in force, so no desk is set.".format(
            engine.PORTS[port]["name"]))


def _opening():
    """The countdown before a game sails: a Captain seated in the lobby. The stage starts the clock when Play is
    pressed (the server starts a real one as the host presses Start)."""
    g = engine.Game()
    g.s["game_id"] = "theatre-" + secrets.token_hex(6)
    g.join(CAPTAIN, "")
    return g.view(PID, {PID})


def _finale(spec):
    """The winner's reveal of a recorded game, as the harbor board saw it: (the screen's state, the finale's own
    book of that game). Nothing is played: like the Chronicle, the finale reads a game that has closed."""
    gid = spec.get("game") or ""
    read = finale.read_closed(gid) if gid else None
    book = finale.book(gid) if read else None
    if not book or not book.get("houses"):
        raise TheatreError("That game's books are not closed, so it has no finale.")
    houses = book["houses"]
    first = houses[0]
    # What engine.Game.voyage_story tells of the winner, read from her last passage in the journal.
    last = next((e for e in reversed(read[1]) if e.get("type") == "sailed" and e.get("pid") == first["id"]), None)
    story = {"id": first["id"], "name": first["name"], "firm": first["firm"],
             "port": (last or {}).get("dest") or first.get("home"), "ships": len((last or {}).get("ships") or ()),
             "route": last and {"date": engine.date_label(int(last.get("turn", 0))), "from": last["origin"],
                                "to": last["dest"]}}
    when = next((g.get("date") for g in journal.games() if g["id"] == gid), None) or book.get("last") or ""
    view = {"phase": "ended", "game_id": gid, "date": when, "voyage_story": story, "me": None,
            "players": [{"id": h["id"], "name": h["name"], "firm": h["firm"], "color": h["color"],
                         "worth": h["worth"], "rank_id": h.get("rank_id")} for h in houses]}
    return view, book


BUILD = {"jail": _jail, "legend": _legend, "storm": _storm, "promotion": _promotion, "robbery": _robbery,
         "commission": _commission, "standing": _standing, "share": _share, "battle": _battle, "desk": _desk}


def play(spec):
    """A new scene. Returns its session id."""
    with engine.level_kept():            # the scene's own Game must not change the running game's numbers
        return _play(spec)


def _play(spec):
    if spec.get("kind") in SHOWS:           # the opening and the finale are shown, not played: no game to act on
        view, book = (_opening(), None) if spec["kind"] == "opening" else _finale(spec)
        return _keep({"game": None, "kind": spec["kind"], "view": view, "book": book})
    build = BUILD.get(spec.get("kind"))
    if not build:
        raise TheatreError("The theatre cannot play that yet.")
    g, p = _new_game()
    try:
        build(g, p, spec)
    except engine.GameError as e:
        raise TheatreError(str(e))
    return _keep({"game": g, "kind": spec["kind"]})


def _keep(scene):
    sid = secrets.token_urlsafe(9)
    with _lock:
        _sessions[sid] = scene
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
    if g is None:
        raise TheatreError("The theatre cannot do that.")
    p = g.s["players"][PID]
    kind = a.get("type")
    try:
        if s["kind"] in ("jail", "desk") and kind == "plea":       # a lie caught at the desk may end in a plea
            p["log"] = []
            jail.act_plea(g, p, a)
        elif s["kind"] in ("jail", "desk") and kind == "jail_serve":
            jail.act_jail(g, p, kind)
            _serve(g, p)
        elif s["kind"] in ("jail", "desk") and kind == "jail_free":
            jail.act_jail(g, p, kind)
        elif s["kind"] == "battle" and kind == "sea":
            g.act(PID, dict(a, type=kind), present=[PID])
        elif s["kind"] == "desk" and kind in g.CUSTOMS_ACTS:
            g.act(PID, dict(a, type=kind), present=[PID])
        elif s["kind"] == "battle" and kind == "legend" and a.get("share_done") is not None:
            legend.act(g, p, a)                                     # Li Yue's Flag, if this fight earned it
        elif s["kind"] in ("legend", "share") and kind == "legend":
            legend.act(g, p, a)
        elif s["kind"] == "robbery" and kind == "robbery_ack":
            robbery.act_ack(g, p, a)
        elif s["kind"] == "commission" and kind == "mayor_commission_ack":
            mayor_commission.act_ack(g, p, a)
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
    if g is None:
        return copy.deepcopy(s["view"]), {"next_chapter": None, "beat_keys": [], "honour_key": "", "book": s["book"],
                                          "opening_secs": OPENING_SECS}
    p = g.s["players"][PID]
    view = g.view(PID, {PID})
    view["game_id"] = g.s["game_id"]
    extra = {"next_chapter": None, "beat_keys": [k for _who, k in legend.speakers(p["legend"])] if p.get("legend") else [],
             "honour_key": (honour.pending(p) or {}).get("say") or ""}
    if s["kind"] == "battle":
        # The fight over, the month turns and the fleet lands: what the port then has to say is another scene.
        me = view["me"]
        me.update({k: None for k in AFTER_BATTLE})
        me["jail"] = {k: None for k in me.get("jail") or {}}
    if s["kind"] == "standing":
        # the engine sends the band moves only while the story is switched on; the theatre shows it either way
        view["me"]["bands"] = [dict(e) for e in p.get("bands") or []]
        extra["muted"] = not g.standing_popup_on()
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


def lines(me, said, match, beat_keys=(), honour_key=""):
    """Every keyed line this state of the scene holds: [{key, who, text, clip}], clip being the id of its
    recording or "" (and aloud: True for a line that is only ever heard). `said` is the S.voice tree; `match` finds the wording key of a finished line
    (voice.PLAN.matcher.match); `beat_keys` are the keys of a Legend's lines on screen and `honour_key` that of the
    line said over a share just earned (state()). Captions the
    screen draws from its own banks are found by the stage."""
    out = []

    def add(key, text, who="", clip=None):
        url = (clip or {}).get("u") or ""
        out.append({"key": key or "", "text": text or "", "who": who or (clip or {}).get("v") or (clip or {}).get("c") or "",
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
        add(honour_key or match(gift["say"])[0], gift["say"], gift.get("who"), nth("honour", 0))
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
    # A sea battle: the step just played, and the closing pictures of each fight that is over.
    fights = [("now", me["battle"])] if me.get("battle") else []
    for name, fight in fights + [(f["id"], f) for f in me.get("fights") or []]:
        for i, frame in enumerate((fight.get("beat") or {}).get("frames") or []):
            for words, who, clips in ((frame.get("say"), "bosun", said.get("battle")),
                                      (frame.get("foe"), frame.get("foe_by"), said.get("battle_foe"))):
                got = (clips or {}).get(name) or []
                if words:
                    add(match(words)[0], words, (got[i] or {}).get("c") if i < len(got) and got[i] else who,
                        got[i] if i < len(got) else None)
                    out[-1]["aloud"] = True          # a fight's lines are heard over its pictures, never printed
    desk = me.get("customs") or {}
    for i, words in enumerate([desk.get("welcome"), (desk.get("tip") or {}).get("text")]):
        if words:
            add(match(words)[0], words, desk.get("officer"), nth("customs", i))
    taken = said.get("robbery") or {}
    if me.get("robbery") and taken.get("text"):
        add(match(taken["text"])[0], taken["text"], robbery.WHO, taken.get("clip"))
    offer = me.get("mayor_commission")
    if offer:
        add(offer.get("line"), offer["say"], "mayor", (said.get("mayor_commission") or {}).get("clip"))
    promo = me.get("promotion")
    if promo and promo.get("text"):
        add(match(promo["text"])[0], promo["text"], "mayor", nth("promotion", 0))
    return out
