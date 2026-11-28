"""The Manual's practice process (practice.py): lesson M3's numbers and grades, the moves it refuses, that the
same moves always answer the same, and that practice never touches the live game, its files or its dice.

Run from the project folder:  python tests/practice_test.py
"""
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import config  # noqa: E402
import engine  # noqa: E402
import journal  # noqa: E402
import manual_feed  # noqa: E402
import server  # noqa: E402

TMP = tempfile.mkdtemp(prefix="practice-test-")
server.SAVES, server.SAVE_FILE = TMP, os.path.join(TMP, "game.json")
journal.DIR, journal.GAMES = TMP, os.path.join(TMP, "games")
failed = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  " + str(detail)[:600]))
    if not ok:
        failed.append(name)


def fingerprint():
    """Every byte of the project's saves, journal, settings and captains."""
    out = {}
    for folder in ("saves", "journal", "config", "captains", "presets"):
        for base, _dirs, files in os.walk(os.path.join(ROOT, folder)):
            for name in files:
                path = os.path.join(base, name)
                with open(path, "rb") as f:
                    out[os.path.relpath(path, ROOT)] = hashlib.sha256(f.read()).hexdigest()
    return out


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_practice(port):
    env = dict(os.environ, SEATRADER_PRACTICE_PORT=str(port), PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.Popen([sys.executable, "-B", os.path.join(ROOT, "practice.py")], cwd=ROOT, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    line = proc.stdout.readline()                # printed once it is listening
    if "market-m3" not in line:
        proc.kill()
        raise RuntimeError("the practice process did not start: " + line)
    return proc


def stop(proc):
    proc.terminate()
    proc.wait(timeout=10)
    proc.stdout.close()


def post(body, raw=None):
    ask = urllib.request.Request(BASE + "/api/manual/practice", data=raw or json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(ask, timeout=20) as r:
        return json.loads(r.read())


SILK = {"good": "silk", "base": 4752}


def play(*moves, **more):
    return post(dict(SILK, lesson="market-m3", moves=list(moves), **more))


def sell(qty):
    return {"do": "sell", "qty": qty}


SAIL, FINISH = {"do": "sail"}, {"do": "finish"}


def split(first, second):
    return play(*([sell(first)] if first else []), *([SAIL, sell(second)] if second else []))


# a live table on its own settings, to prove practice leaves it alone
live = config.defaults()
live["goods"]["silk"]["base"] = 999
engine.configure(live)
game = engine.Game(seed=11)
token = game.join("Ann", "Bonny Traders")
game.act(game.pid_for_token(token), {"type": "start"})
server.HUB = server.Hub(game, "http://x")
httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
BASE = "http://127.0.0.1:{}".format(httpd.server_address[1])
threading.Thread(target=httpd.serve_forever, daemon=True).start()

PORT = free_port()
os.environ["SEATRADER_PRACTICE_PORT"] = str(PORT)
before_files = fingerprint()
before_game = json.dumps(game.s, sort_keys=True)
before_dice = game.rng.getstate()
before_silk = engine.GOODS["silk"]["base"]
proc = None
try:
    reply = play()
    check("with no practice process, the lesson says unavailable", reply.get("unavailable") is True, reply)

    proc = start_practice(PORT)
    start = play()
    v = start["view"]
    check("opens in Singapore with the full hold", v["port"] == "singapore" and v["aboard"] == 2000 and not start["done"], start)
    check("the cargo is at the usual price it was sent with, under the pinned rules",
          v["price"] == v["base"] == 4752.0 and v["paid_each"] == 2946 and v["purse_size"] == 5132160.0
          and abs(v["spread"] - 0.04) < 1e-9, v)
    picked = set()
    for _i in range(12):
        r = post({"lesson": "market-m3", "moves": [], "last": "silk"})
        w = r["view"]
        picked.add(w["good"])
        if w["price"] != engine.GOODS[w["good"]]["base"] or w["good"] == "silk":
            check("a new attempt is another cargo at the table's usual price", False, w)
            break
    else:
        check("a new attempt is another cargo at the table's usual price", len(picked) > 1, picked)
    check("only cargo both ports trade is picked", picked <= set(manual_feed.lesson_goods()), picked)
    for good in manual_feed.lesson_goods():
        base = engine.GOODS[good]["base"]
        ask = lambda *m: post({"lesson": "market-m3", "good": good, "base": base, "moves": list(m), "show": True})
        w = ask()
        lot, best = w["view"]["aboard"], w["better"]
        half = (best["first_from"] + best["first_to"]) // 2
        split_it, dump = ask(sell(half), SAIL, sell(lot - half))["result"], ask(sell(lot))["result"]
        check(good + ": the split is good, one port is a disaster that still shows a profit",
              split_it["grade"] == "good" and dump["grade"] == "disaster" and dump["profit"] > 0, (split_it, dump))
    check("nothing is revealed before the end", "better" not in start and "result" not in start, start)

    # the table in design/manual-spec.md, section 10
    for first, second, paid, lost, word in (
            (1100, 900, 8331912, 0, "good"), (1000, 1000, 8337302, 0, "good"), (1255, 745, 8302204, 0, "good"),
            (1300, 700, 8180529, 108159, "risky"), (700, 1300, 8180529, 108159, "risky"),
            (1500, 500, 7619158, 582460, "disaster"), (2000, 0, 6059638, 1722460, "disaster")):
        r = split(first, second)
        res = r.get("result") or {}
        check("{} + {}: paid {:,}, lost {:,}, {}".format(first, second, paid, lost, word),
              r.get("done") and res.get("paid") == paid and abs(res.get("lost", -9) - lost) <= 1
              and res.get("grade") == word, res or r)
    r = play(SAIL, sell(2000))
    check("2,000 in the second port is the same disaster",
          r["result"]["paid"] == 6059638 and r["result"]["grade"] == "disaster", r["result"])
    r = play(sell(2000))
    check("the Singapore dump still shows a profit", r["result"]["profit"] == 167638, r["result"])
    check("the better move is shown at the end", r["better"] == {"first_from": 745, "first_to": 1255}, r["better"])
    check("Show me reveals it earlier", play(show=True)["better"]["first_to"] == 1255)
    r = play(sell(1000), SAIL, FINISH)
    check("safe but unfinished", r["result"]["grade"] == "unfinished" and r["view"]["aboard"] == 1000, r["result"])
    r = play(sell(1500), SAIL, FINISH)
    check("a loss counts with cargo still aboard", r["result"]["grade"] == "disaster", r["result"])
    r = play(sell(1300))
    check("part way: the sale is shown, no grade yet",
          not r["done"] and r["sales"][0]["over"] > 0 and r["view"]["aboard"] == 700 and "result" not in r, r)

    for label, body, code in (
            ("another lesson", {"lesson": "market-m9", "moves": []}, "lesson"),
            ("an unknown cargo", {"lesson": "market-m3", "good": "unicorns", "moves": []}, "good"),
            ("a free cargo", {"lesson": "market-m3", "good": "silk", "base": 0, "moves": []}, "base"),
            ("a price that is not a number", {"lesson": "market-m3", "good": "silk", "base": "9", "moves": []}, "base"),
            ("a buy", {"lesson": "market-m3", "moves": [{"do": "buy", "qty": 5}]}, "move"),
            ("an extra field", {"lesson": "market-m3", "moves": [dict(SAIL, port="manila")]}, "move"),
            ("an odd move name", {"lesson": "market-m3", "moves": [{"do": ["sell"]}]}, "move"),
            ("too many units", {"lesson": "market-m3", "moves": [sell(2001)]}, "quantity"),
            ("no units", {"lesson": "market-m3", "moves": [sell(0)]}, "quantity"),
            ("a fraction", {"lesson": "market-m3", "moves": [sell(1.5)]}, "quantity"),
            ("true as a number", {"lesson": "market-m3", "moves": [sell(True)]}, "quantity"),
            ("sailing twice", {"lesson": "market-m3", "moves": [SAIL, SAIL]}, "sail"),
            ("finishing early", {"lesson": "market-m3", "moves": [FINISH]}, "finish"),
            ("a move after the end", {"lesson": "market-m3", "moves": [sell(2000), SAIL]}, "over"),
            ("a long replay", {"lesson": "market-m3", "moves": [sell(1)] * 9}, "too_many"),
            ("moves that are not a list", {"lesson": "market-m3", "moves": "sell"}, "moves"),
            ("an oversize request", {"lesson": "market-m3", "moves": [], "pad": "x" * 5000}, "size")):
        r = post(dict(SILK, **body))
        check("refuses " + label, r.get("ok") is False and r.get("error") == code, r)

    house, family = play(), play(family=True)
    check("family screens get the clean fields, with the same numbers",
          family["view"]["good_name"] and family["view"]["price"] == house["view"]["price"], family)

    moves = (sell(1300), SAIL, sell(700))
    first = play(*moves)
    check("the same moves answer the same", play(*moves) == first)
    engine.GOODS["silk"]["base"] = 5               # an Admin change at the table during an attempt
    check("a change at the table does not reach practice", play(*moves) == first)
    engine.GOODS["silk"]["base"] = before_silk
    stop(proc)
    proc = start_practice(PORT)
    check("the same after a restart", play(*moves) == first)

    check("the live game is unchanged", json.dumps(game.s, sort_keys=True) == before_game)
    check("the live game's dice have not moved", game.rng.getstate() == before_dice)
    check("the table's settings are unchanged", engine.GOODS["silk"]["base"] == before_silk == 999)
    after = fingerprint()
    check("saves, journal, settings and captains are byte for byte the same", after == before_files,
          sorted(k for k in set(after) | set(before_files) if after.get(k) != before_files.get(k)))
    check("nothing was written for the test game either", not os.path.exists(server.SAVE_FILE), os.listdir(TMP))

    stop(proc)
    proc = None
    check("after it stops, unavailable again", play().get("unavailable") is True)
    check("practice.py never imports the server",
          "import server" not in open(os.path.join(ROOT, "practice.py"), encoding="utf-8").read())
finally:
    if proc:
        stop(proc)
    httpd.shutdown()
    shutil.rmtree(TMP, ignore_errors=True)

print("\n%d failed" % len(failed) if failed else "\nall passed")
sys.exit(1 if failed else 0)
