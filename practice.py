"""The Captain's Manual's practice process (design/manual-spec.md, sections 8 and 10).

It runs apart from the game server because engine.configure changes settings shared by a whole process: here the
engine holds a lesson's pinned preset (presets/*.json), never the table's settings. It never imports server,
reads no save and writes nothing. The game server passes lesson requests on to it (manual_feed.practice).

The game server starts it and restarts it (practice_runner.py). By hand:
    python practice.py            (listens on this machine only; port from SEATRADER_PRACTICE_PORT, else any free
                                   one, which it prints)

A request is {"lesson": "market-m3", "moves": [...], "family": bool, "show": bool}. Nothing is kept between
requests: the moves are replayed on a fresh throwaway game, so the same moves always give the same answer.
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
      "good": "silk", "ports": ("singapore", "calcutta"), "qty": 2000, "basis": 3000.0, "standing": 50.0,
      "risky_up_to": 0.05}          # grade: the share of the sales' worth lost to the dealers' purse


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
    cfg, errors = config.validate(dict(config.defaults(), **preset["settings"]))
    if errors:
        raise ValueError("preset {} does not fit this game: {}".format(spec["preset"], "; ".join(errors[:3])))
    cfg["content"]["rating"] = "historical"      # names are chosen per request; the numbers never depend on it
    engine.configure(cfg, strings.resolve(cfg, config.load_lang("en")))
    return preset["version"]


def fresh(spec=M3):
    """A throwaway game at the lesson's opening. on_event stays unset, so nothing is reported anywhere."""
    g = engine.Game(seed=spec["seed"])
    g.s["game_id"] = spec["game_id"]             # a new game's id is made from the clock, and some dice use it
    pid = g.pid_for_token(g.join("Practice", "Practice House"))
    p = g.s["players"][pid]
    good, first = spec["good"], spec["ports"][0]
    g.s.update(phase="port", windfalls=[], shocks=[], purse={}, pushes={}, crackdown={},
               purse_lift={port: {good: 1.0} for port in spec["ports"]})
    for port in spec["ports"]:
        g.s["prices"][port][good] = engine.GOODS[good]["base"] * engine.PORTS[port]["mods"].get(good, 1.0)
    p.update(port=first, cargo={good: spec["qty"]}, basis={good: spec["basis"]}, cash=0.0, customs=None)
    p["rep"] = {port: spec["standing"] for port in engine.PORTS}
    return g, pid, p


def sell(g, pid, p, qty, spec=M3):
    """One sale through the game's own sell action, with what the dealers' purse took from it."""
    good, port = spec["good"], p["port"]
    mid, left = g.s["prices"][port][good], g.purse_left(port, good)
    _total, end = g.quote(p, good, qty, "sell")
    worth = int(math.floor(qty * (mid + end) / 2 * (1 - g.spread(p, port))))    # at the dealers' prices
    before = p["cash"]
    g.act(pid, {"type": "sell", "good": good, "qty": qty})
    paid = int(p["cash"] - before)
    return {"port": port, "qty": qty, "worth": worth, "paid": paid, "lost": max(0, worth - paid),
            "over": int(max(0, math.ceil(worth - left))), "average": round(paid / float(qty), 2)}


def max_in_purse(port, spec=M3):
    """The most units one opening sale in a port can be without running past the purse."""
    g, _pid, p = fresh(spec)
    p["port"] = port
    good = spec["good"]
    mid, left = g.s["prices"][port][good], g.purse_left(port, good)
    low, high = 0, spec["qty"]
    while low < high:
        qty = (low + high + 1) // 2
        end = g.quote(p, good, qty, "sell")[1]
        if math.floor(qty * (mid + end) / 2 * (1 - g.spread(p, port))) <= left:
            low = qty
        else:
            high = qty - 1
    return low


def better_move(spec=M3):
    """The first-port sizes that leave a remainder the second port can pay in full."""
    first, second = (max_in_purse(port, spec) for port in spec["ports"])
    return {"first_from": max(0, spec["qty"] - second), "first_to": min(spec["qty"], first)}


def grade(sales, aboard, spec=M3):
    worth = sum(s["worth"] for s in sales)
    lost = sum(s["lost"] for s in sales)
    share = lost / float(worth) if worth else 0.0
    if lost > 0:
        word = "risky" if share <= spec["risky_up_to"] else "disaster"
    else:
        word = "unfinished" if aboard else "good"
    return {"grade": word, "lost_share": round(share, 6)}


def view(g, p, family, spec=M3):
    """What the page needs to draw the bar and work out a quote."""
    good, port = spec["good"], p["port"]
    item, m = engine.GOODS[good], engine.R["market"]
    return {"port": port, "port_name": engine.PORTS[port]["name"], "next_port_name":
            engine.PORTS[spec["ports"][1]]["name"], "good": good,
            "good_name": (item.get("family_name") if family else None) or item["name"],
            "price": g.s["prices"][port][good], "aboard": p["cargo"].get(good, 0), "paid_each": spec["basis"],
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


def attempt(request, spec=M3, version=1):
    """Replay one attempt. Returns the reply for the page; raises Refused."""
    if not isinstance(request, dict) or request.get("lesson") != spec["id"]:
        raise Refused("lesson", "unknown lesson")
    moves = request.get("moves", [])
    check_moves(moves)
    family = request.get("family") is True
    g, pid, p = fresh(spec)
    good, second = spec["good"], spec["ports"][1]
    sales, done = [], False
    for move in moves:
        if done:
            raise Refused("over", "a move after the attempt ended")
        if move["do"] == "sell":
            if move["qty"] > p["cargo"].get(good, 0):
                raise Refused("quantity", "selling more than is aboard")
            sales.append(sell(g, pid, p, move["qty"], spec))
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
    out = {"ok": True, "lesson": spec["id"], "version": version, "view": view(g, p, family, spec),
           "sales": [dict(s, port_name=engine.PORTS[s["port"]]["name"]) for s in sales], "done": done}
    if done:
        paid = sum(s["paid"] for s in sales)
        sold = sum(s["qty"] for s in sales)
        out["result"] = dict(grade(sales, p["cargo"].get(good, 0), spec), paid=paid,
                             worth=sum(s["worth"] for s in sales), lost=sum(s["lost"] for s in sales),
                             profit=int(paid - spec["basis"] * sold))
    if done or request.get("show") is True:
        out["better"] = better_move(spec)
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
