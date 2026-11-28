"""The Captain's Manual's practice process (design/manual-spec.md, sections 8 and 10).

It runs apart from the game server because engine.configure changes settings shared by a whole process: here the
engine holds a lesson's pinned preset (presets/*.json), never the table's settings. It never imports server,
reads no save and writes nothing. The game server passes lesson requests on to it (manual_feed.practice).

The game server starts it and restarts it (practice_runner.py). By hand:
    python practice.py            (listens on this machine only; port from SEATRADER_PRACTICE_PORT, else any free
                                   one, which it prints)

A request is {"lesson": "market-m3", "good": key, "base": usual price, "moves": [...], "family": bool,
"show": bool}. The game server picks the cargo and sends the table's usual price for it with a new attempt
(manual_feed.practice); the page sends both back with each move. Nothing is kept between requests: the moves are
replayed on a fresh throwaway game, so the same request always gives the same answer.
Moves: {"do": "sell", "qty": n}, {"do": "sail"}, {"do": "finish"} (in the second port).
"""
import json
import math
import os
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import config
import engine
import strings

ROOT = os.path.dirname(os.path.abspath(__file__))
MAX_BODY = 4096
MAX_MOVES = 8

# The lesson's scenario. The rules it runs under are in its preset file; changing either one is a new version.
M3 = {"id": "market-m3", "preset": "market-m3.v1.json", "seed": 1860, "game_id": "practice-m3-v1",
      "good": "silk", "ports": ("singapore", "calcutta"), "standing": 50.0,
      "paid_share": 0.62,           # cost against usual price: dumping the lot still shows a small profit
      "lot_share": 0.8,             # the lot, against the most both ports' purses can pay between them
      "risky_up_to": 0.05}          # grade: the share of the sales' worth lost to the dealers' purse
MAX_PRICE = 10 ** 7
BASES = {}                          # the preset's usual prices, for a request that names none
ONE_AT_A_TIME = threading.Lock()    # an attempt sets its cargo's price in the engine, which all requests share


class Refused(Exception):
    """A request the lesson does not allow. code is for the page; the text is for the log."""

    def __init__(self, code, text):
        super().__init__(text)
        self.code = code


def load_preset(spec=M3):
    """Put the lesson's pinned rules into this process's engine. Raises if the preset does not fit the game."""
    with open(os.path.join(ROOT, "presets", spec["preset"]), encoding="utf-8") as f:
        preset = json.load(f)
    if preset.get("id") != spec["id"]:
        raise ValueError("preset {} is for lesson {}".format(spec["preset"], preset.get("id")))
    for port in spec["ports"]:                   # which cargo is offered is the table's rule (manual_feed)
        preset["settings"]["ports"][port]["forbidden"] = []
    cfg, errors = config.validate(dict(config.defaults(), **preset["settings"]))
    if errors:
        raise ValueError("preset {} does not fit this game: {}".format(spec["preset"], "; ".join(errors[:3])))
    cfg["content"]["rating"] = "historical"      # names are chosen per request; the numbers never depend on it
    engine.configure(cfg, strings.resolve(cfg, config.load_lang("en")))
    BASES.update({k: v["base"] for k, v in engine.GOODS.items()})
    return preset["version"]


def fresh(good, base, qty, spec=M3):
    """A throwaway game at the lesson's opening: this cargo at this usual price in both ports."""
    engine.GOODS[good]["base"] = base
    g = engine.Game(seed=spec["seed"])
    g.s["game_id"] = spec["game_id"]             # a new game's id is made from the clock, and some dice use it
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={},
               purse_lift={port: {good: 1.0} for port in spec["ports"]})
    for port in spec["ports"]:
        engine.PORTS[port]["mods"].pop(good, None)
        g.s["prices"][port][good] = base
    p.update(port=spec["ports"][0], cargo={good: qty},
             basis={good: float(max(1, round(base * spec["paid_share"])))}, cash=0.0, customs=None)
    p["rep"] = {port: spec["standing"] for port in engine.PORTS}
    return g, pid, p


def sell(g, pid, p, good, qty):
    """One sale through the game's own sell action, with what the dealers' purse took from it."""
    port = p["port"]
    mid, left = g.s["prices"][port][good], g.purse_left(port, good)
    _total, end = g.quote(p, good, qty, "sell")
    worth = int(math.floor(qty * (mid + end) / 2 * (1 - g.spread(p, port))))    # at the dealers' prices
    before = p["cash"]
    g.act(pid, {"type": "sell", "good": good, "qty": qty})
    paid = int(p["cash"] - before)
    return {"port": port, "qty": qty, "worth": worth, "paid": paid, "lost": max(0, worth - paid),
            "over": int(max(0, math.ceil(worth - left))), "average": round(paid / float(qty), 2)}


def max_in_purse(port, good, base, spec=M3):
    """The most units one opening sale in a port can be without running past the purse."""
    g, _pid, p = fresh(good, base, 0, spec)
    p["port"] = port
    mid, left = g.s["prices"][port][good], g.purse_left(port, good)
    low, high = 0, 20 * int(engine.GOODS[good]["depth"])
    while low < high:
        qty = (low + high + 1) // 2
        end = g.quote(p, good, qty, "sell")[1]
        if math.floor(qty * (mid + end) / 2 * (1 - g.spread(p, port))) <= left:
            low = qty
        else:
            high = qty - 1
    return low


def deal(good, base, spec=M3):
    """This cargo's lot, sized so one port cannot pay for all of it and two can, with the first-port sizes
    that leave a remainder the second port can pay in full."""
    first, second = (max_in_purse(port, good, base, spec) for port in spec["ports"])
    target = spec["lot_share"] * (first + second)
    step = 10 ** max(0, len(str(int(target))) - 2)          # a round number: two leading figures
    qty = int(round(target / step)) * step
    if not first < qty <= first + second:
        qty = int(target)
    return {"good": good, "base": base, "qty": qty,
            "better": {"first_from": max(0, qty - second), "first_to": min(qty, first)}}


def grade(sales, aboard, spec=M3):
    worth = sum(s["worth"] for s in sales)
    lost = sum(s["lost"] for s in sales)
    share = lost / float(worth) if worth else 0.0
    if lost > 0:
        word = "risky" if share <= spec["risky_up_to"] else "disaster"
    else:
        word = "unfinished" if aboard else "good"
    return {"grade": word, "lost_share": round(share, 6)}


def view(g, p, good, family, spec=M3):
    """What the page needs to draw the bar and work out a quote."""
    port = p["port"]
    item, m = engine.GOODS[good], engine.R["market"]
    return {"port": port, "port_name": engine.PORTS[port]["name"], "next_port_name":
            engine.PORTS[spec["ports"][1]]["name"], "good": good,
            "good_name": (item.get("family_name") if family else None) or item["name"],
            "base": engine.GOODS[good]["base"], "price": g.s["prices"][port][good],
            "aboard": p["cargo"].get(good, 0), "paid_each": p["basis"].get(good, 0),
            "cash": int(p["cash"]), "spread": g.spread(p, port), "impact": m["impact"], "depth": item["depth"],
            "purse_left": g.purse_left(port, good), "purse_size": g.purse_size(port, good),
            "purse_over": m["purse_over"], "avg_amber": m["avg_amber"], "avg_red": m["avg_red"]}


def check_moves(moves):
    if not isinstance(moves, list):
        raise Refused("moves", "moves is not a list")
    if len(moves) > MAX_MOVES:
        raise Refused("too_many", "more than {} moves".format(MAX_MOVES))
    for move in moves:
        kind = move.get("do") if isinstance(move, dict) else None
        allowed = {"sell": {"do", "qty"}, "sail": {"do"}, "finish": {"do"}}.get(kind) if isinstance(kind, str) else None
        if allowed is None or set(move) != allowed:
            raise Refused("move", "not one of this lesson's moves: {!r}".format(move)[:200])
        if kind == "sell" and (type(move["qty"]) is not int or move["qty"] <= 0):
            raise Refused("quantity", "bad quantity: {!r}".format(move["qty"])[:200])


def cargo_of(request, spec=M3):
    good = request.get("good", spec["good"])
    if not isinstance(good, str) or good not in engine.GOODS:
        raise Refused("good", "unknown cargo: {!r}".format(good)[:200])
    base = request.get("base", BASES[good])
    if type(base) not in (int, float) or not 0 < base <= MAX_PRICE:
        raise Refused("base", "bad usual price: {!r}".format(base)[:200])
    return good, float(base)


def attempt(request, spec=M3, version=1):
    """Replay one attempt. Returns the reply for the page; raises Refused."""
    if not isinstance(request, dict) or request.get("lesson") != spec["id"]:
        raise Refused("lesson", "unknown lesson")
    moves = request.get("moves", [])
    check_moves(moves)
    good, base = cargo_of(request, spec)
    with ONE_AT_A_TIME:
        return replay(good, base, moves, request.get("family") is True, request.get("show") is True, spec, version)


def replay(good, base, moves, family, show, spec, version):
    lot = deal(good, base, spec)
    second = spec["ports"][1]
    g, pid, p = fresh(good, base, lot["qty"], spec)
    basis = p["basis"][good]
    sales, done = [], False
    for move in moves:
        if done:
            raise Refused("over", "a move after the attempt ended")
        if move["do"] == "sell":
            if move["qty"] > p["cargo"].get(good, 0):
                raise Refused("quantity", "selling more than is aboard")
            sales.append(sell(g, pid, p, good, move["qty"]))
        elif move["do"] == "sail":
            if p["port"] == second:
                raise Refused("sail", "already in the second port")
            # One practice step: a new month in the next port, whose purse is its own. No voyage, desk or dice.
            g.s["turn"] += 1
            p.update(port=second, net={}, tab=g._new_tab())
        else:
            if p["port"] != second:
                raise Refused("finish", "finish before reaching the second port")
            done = True
        done = done or not p["cargo"].get(good, 0)
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view(g, p, good, family, spec),
           "sales": [dict(s, port_name=engine.PORTS[s["port"]]["name"]) for s in sales], "done": done}
    if done:
        paid = sum(s["paid"] for s in sales)
        sold = sum(s["qty"] for s in sales)
        out["result"] = dict(grade(sales, p["cargo"].get(good, 0), spec), paid=paid,
                             worth=sum(s["worth"] for s in sales), lost=sum(s["lost"] for s in sales),
                             profit=int(paid - basis * sold))
    if done or show:
        out["better"] = lot["better"]
    return out


class Server(ThreadingHTTPServer):
    # On Windows "reuse" would let two copies share the port; elsewhere it lets a restart take it back at once.
    allow_reuse_address = os.name != "nt"


def leave_with_parent():
    """Started by the game server (practice_runner.py), which holds our input open: when it ends, so do we."""
    def wait():
        sys.stdin.buffer.read()
        os._exit(0)
    threading.Thread(target=wait, daemon=True).start()


class Handler(BaseHTTPRequestHandler):
    version_number = 1

    def _send(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if self.path != "/attempt":
                return self._send(404, {"ok": False, "error": "not_found"})
            if not 0 < size <= MAX_BODY:
                return self._send(200, {"ok": False, "error": "size"})
            try:
                request = json.loads(self.rfile.read(size).decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return self._send(200, {"ok": False, "error": "json"})
            return self._send(200, attempt(request, version=self.version_number))
        except Refused as e:
            print("practice: refused ({}): {}".format(e.code, e), file=sys.stderr, flush=True)
            return self._send(200, {"ok": False, "error": e.code})
        except Exception:
            print("practice: an attempt failed\n" + traceback.format_exc(), file=sys.stderr, flush=True)
            return self._send(500, {"ok": False, "error": "failed"})

    def log_message(self, *args):
        pass


def main():
    port = int(os.environ.get("SEATRADER_PRACTICE_PORT") or 0)
    Handler.version_number = load_preset()
    httpd = Server(("127.0.0.1", port), Handler)
    port = httpd.server_address[1]
    if os.environ.get("SEATRADER_PRACTICE_PARENT"):
        leave_with_parent()
    print("Practice process: lesson {} version {}, on 127.0.0.1:{}".format(M3["id"], Handler.version_number, port),
          flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
