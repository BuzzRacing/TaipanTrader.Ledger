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
    at_desk = {post({"lesson": "authority-desk", "moves": []})["view"]["good"] for _i in range(12)}
    check("the desk picks only cargo Manila trades", at_desk <= set(manual_feed.lesson_goods("authority-desk")), at_desk)
    check("only cargo both ports trade is picked", picked <= set(manual_feed.lesson_goods()), picked)
    with open(os.path.join(ROOT, "presets", "market-m3.v1.json"), encoding="utf-8") as f:
        known = json.load(f)["settings"]["goods"]
    # every cargo the game server may pick: all the preset knows, the luxuries included (the Pi's tiers are on)
    for good, spec in known.items():
        base = spec["base"]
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
            ("a long replay", {"lesson": "market-m3", "moves": [sell(1)] * 41}, "too_many"),
            ("moves that are not a list", {"lesson": "market-m3", "moves": "sell"}, "moves"),
            ("an oversize request", {"lesson": "market-m3", "moves": [], "pad": "x" * 5000}, "size")):
        r = post(dict(SILK, **body))
        check("refuses " + label, r.get("ok") is False and r.get("error") == code, r)

    # ---- big orders (M2): the figures for silk at its usual price of 3,520 ----
    def order(*moves, **more):
        return post(dict({"lesson": "market-m2", "good": "silk", "base": 3520, "moves": list(moves)}, **more))

    def buy(qty):
        return {"do": "buy", "qty": qty}

    w = order()["view"]
    check("big orders open with an empty hold, silver to fill it and the posted price",
          w["aboard"] == 0 and w["price"] == 3520 and w["capacity"] == 4800 and w["ask"] == 2400 and w["fill"] == 900, w)
    for qty, times, share, word in ((300, 1.07, .92, "unfinished"), (1200, 1.17, .82, "good"),
                                    (2400, 1.30, .55, "risky"), (4800, 1.56, .42, "disaster")):
        res = order(buy(qty), FINISH).get("result") or {}
        check("{:,} units: {}x posted, {:.0%} back, {}".format(qty, times, share, word),
              res.get("grade") == word and abs(res.get("times", 0) - times) < .006
              and abs(res.get("share", 0) - share) < .006, res)
    one, two = order(buy(2400), FINISH)["result"], order(buy(1200), buy(1200), FINISH)["result"]
    check("splitting an order in one visit does not make it cheaper", two["paid"] >= one["paid"], (one, two))
    best = order(show=True)["better"]
    check("the better order is the span that grades good",
          best["from"] == 900 and order(buy(best["to"]), FINISH)["result"]["grade"] == "good"
          and order(buy(best["to"] + 1), FINISH)["result"]["grade"] == "risky", best)
    for label, moves, code in (("selling in a buying lesson", [sell(5)], "move"), ("finishing empty", [FINISH], "finish"),
                               ("more than the hold", [buy(4801)], "quantity"), ("no units bought", [buy(0)], "quantity"),
                               ("buying after the end", [buy(900), FINISH, buy(1)], "over")):
        r = order(*moves)
        check("big orders refuse " + label, r.get("ok") is False and r.get("error") == code, r)
    for good, spec in known.items():
        ask = lambda *m: post({"lesson": "market-m2", "good": good, "base": spec["base"], "moves": list(m), "show": True})
        r = ask()
        w, best = r["view"], r["better"]
        mid = (best["from"] + best["to"]) // 2
        asked = ask(buy(w["ask"]), FINISH)["result"]
        grades = [ask(buy(n), FINISH)["result"]["grade"] for n in (best["from"], mid, best["to"], w["capacity"])]
        check(good + ": the asked order sells back about half, the span is good, a full hold a disaster",
              .45 < asked["share"] < .62 and grades == ["good"] * 3 + ["disaster"] and w["aboard"] == 0,
              (asked["share"], best, grades))
    check("big orders answer the same twice", order(buy(1200), FINISH) == order(buy(1200), FINISH))
    picked = post({"lesson": "market-m2", "moves": []})["view"]
    check("a new order is at the table's usual price", picked["price"] == engine.GOODS[picked["good"]]["base"], picked)

    # ---- the Port Authority desk ----
    def desk(choice=None, sealed=False, good="silk", visit=7):
        moves = [{"do": "declare", "choice": choice, "sealed": sealed}] if choice else []
        return post({"lesson": "authority-desk", "good": good, "base": known[good]["base"] if good in known else 1,
                     "visit": visit, "moves": moves})

    with open(os.path.join(ROOT, "presets", "market-m3.v1.json"), encoding="utf-8") as f:
        known = json.load(f)["settings"]["goods"]
    w = desk()
    v = w["view"]
    check("the desk opens taxed, with the hold's worth kept back",
          not w["done"] and v["rate"] > 0 and v["tax"]["nothing"] == 0 and v["tax"]["correct"] > 0
          and "value" not in v and "table" not in w and "result" not in w, w)
    def settled(choice, months=0, **more):
        """One declaration, answering the jail's plea when the fine brings one."""
        r = desk(choice, **more)
        if r.get("plea"):
            r = post({"lesson": "authority-desk", "good": r["view"]["good"], "base": r["view"]["base"],
                      "visit": r["view"]["visit"], "moves": [{"do": "declare", "choice": choice, "sealed": False},
                                                             {"do": "plea", "months": months}]})
        return r

    check("the desk is Manila's", v["port"] == "manila", v)
    for choice, word in (("correct", "good"), ("more", "good"), ("less", "risky"), ("nothing", "disaster")):
        r = settled(choice)
        check("Pay {} grades {}".format(choice, word), r["result"]["grade"] == word and len(r["table"]) == 4, r)
    caught = next(w for w in (desk("nothing", visit=n) for n in range(1, 60)) if w.get("plea"))
    plea, n = caught["plea"], caught["view"]["visit"]
    check("a big fine brings the jail's plea and waits",
          not caught["done"] and "result" not in caught and "table" not in caught
          and [o["months"] for o in plea["opts"]] == [0, 1, 3]
          and plea["opts"][0]["pay"] > plea["opts"][1]["pay"] > plea["opts"][2]["pay"] > 0, caught)
    for months in (0, 1, 3):
        r = settled("nothing", months=months, visit=n)
        res, opt = r["result"], next(o for o in plea["opts"] if o["months"] == months)
        check("{} months in the cell costs what the plea said".format(months),
              r["done"] and res["jail"] == {"months": months, "paid": opt["pay"]} and res["fine"] == opt["pay"]
              and res["grade"] == "disaster", res)
    declare = {"do": "declare", "choice": "correct", "sealed": False}
    for label, moves, code in (("a plea nobody offered", [declare, {"do": "plea", "months": 1}], "plea"),
                               ("a plea first", [{"do": "plea", "months": 1}], "plea"),
                               ("a sentence not on offer", [declare, {"do": "plea", "months": 2}], "move")):
        r = post({"lesson": "authority-desk", "good": "silk", "base": 3520, "visit": 7, "moves": moves})
        check("the desk refuses " + label, r.get("error") == code, r)
    r = desk("correct", sealed=True)["result"]
    check("sealed cargo pays nothing and does not finish the lesson", r["grade"] == "unfinished" and r["cost"] == 0, r)
    check("the same landing rules the same twice", desk("nothing") == desk("nothing"))
    for good in known:
        bad = []
        for visit in range(1, 9):
            table = None
            for choice in ("correct", "nothing", "less", "more"):
                r = settled(choice, good=good, visit=visit)
                table = {row["choice"]: row for row in r["table"]}
                if r["result"]["cost"] > table[choice]["worst"] + 2:
                    bad.append((visit, choice, r["result"]["cost"], table[choice]))
            if not (table["correct"]["usual"] == table["correct"]["worst"] and table["less"]["worst"] > table["correct"]["worst"]
                    and table["nothing"]["average"] > 5 * table["correct"]["average"]):
                bad.append((visit, table))
        check(good + ": Correct is certain, Less risks more, Nothing is ruinous", not bad, bad[:2])
    for label, body, code in (
            ("an unknown button", {"do": "declare", "choice": "half", "sealed": False}, "move"),
            ("a seal that is not yes or no", {"do": "declare", "choice": "correct", "sealed": 1}, "move"),
            ("a sale at the desk", {"do": "sell", "qty": 1}, "move")):
        r = post({"lesson": "authority-desk", "moves": [body]})
        check("the desk refuses " + label, r.get("ok") is False and r.get("error") == code, r)
    r = post({"lesson": "authority-desk", "good": "silk", "base": 3520, "visit": 0, "moves": []})
    check("the desk refuses a bad visit", r.get("error") == "visit", r)
    r = post({"lesson": "authority-desk", "good": "silk", "base": 3520, "visit": 7, "moves": [declare, declare]})
    check("the desk refuses a second declaration", r.get("error") == "plea", r)
    first = post({"lesson": "authority-desk", "moves": []})["view"]
    check("a new landing is at the table's usual price", first["base"] == engine.GOODS[first["good"]]["base"], first)

    # ---- money: the debt clock ----
    def money(*moves, visit=11):
        return post({"lesson": "money-clock", "visit": visit, "moves": list(moves)})

    end = {"do": "month"}
    pay = lambda kind, op, amount: {"do": kind, "op": op, "amount": amount}
    for visit in range(1, 13):
        v = money(visit=visit)["view"]
        left = money(end, visit=visit)
        need = left["better"]["repay"]
        repay = pay("loan", "repay", need + 1)
        rest = v["silver"] - need - 1
        grades = [money(*m, visit=visit)["result"]["grade"] for m in
                  ((end,), (repay, end), (repay, pay("bank", "deposit", rest), end),
                   (pay("loan", "repay", need - 2000), end))]
        check("month {}: leaving it is a disaster, repaying risky, banking too good, short a disaster".format(visit),
              v["calls_in"] == 1 and grades == ["disaster", "risky", "good", "disaster"]
              and left["result"]["called"] and left["result"]["standing"] < 0 and left["alone"]["called"],
              (grades, v, left["result"]))
    r = money()
    check("the month opens with the clock running and nothing revealed",
          not r["done"] and r["view"]["thieves"] > 0 and "result" not in r and "better" not in r, r)
    r = money(pay("loan", "repay", 5000))
    check("a payment lowers the debt and the silver by the game's own sums",
          r["view"]["debt"] == money()["view"]["debt"] - 5000 and r["view"]["silver"] == money()["view"]["silver"] - 5000, r)
    check("the same month answers the same", money(end) == money(end))
    for label, moves, code in (("paying nothing", [pay("loan", "repay", 0)], "move"),
                               ("an odd payment", [pay("loan", "give", 5)], "move"),
                               ("a sale", [sell(5)], "move"),
                               ("withdrawing from an empty bank", [pay("bank", "withdraw", 10 ** 6), pay("bank", "withdraw", 1)], "money"),
                               ("a move after the month ends", [end, pay("loan", "repay", 1)], "over")):
        r = money(*moves)
        check("money refuses " + label, r.get("ok") is False and r.get("error") == code, r)
    first = post({"lesson": "money-clock", "moves": []})["view"]
    other = {post({"lesson": "money-clock", "moves": []})["view"]["visit"] for _i in range(5)}
    check("a new month is picked each attempt", first["visit"] > 0 and len(other) > 1, (first, other))

    # ---- storms: the weather glass ----
    def glass(*moves, visit=11):
        return post({"lesson": "storm-glass", "visit": visit, "moves": list(moves)})

    mend = {"do": "repair"}
    to = lambda k: {"do": "sail", "dest": k}
    for visit in range(1, 13):
        v = glass(visit=visit)["view"]
        ports = [c["port"] for c in v["courses"]]
        best = glass(to(ports[0]), visit=visit)["result"]["best"]
        grades = {(k, m): glass(*([mend, to(k)] if m else [to(k)]), visit=visit)["result"]["grade"]
                  for k in ports for m in (True, False)}
        want = {(k, m): "good" if k == best and m else "risky" if k == best or m else "disaster" for k, m in grades}
        mended = glass(mend, to(best), visit=visit)
        check("departure {}: mended on the safest course is good, half of that risky, neither a disaster".format(visit),
              grades == want and sorted(c["level"] for c in v["courses"]) == [1, 2, 3]
              and 0 < v["repair"] <= v["silver"] and v["hull"] < 100
              and mended["result"]["paid"] == v["repair"] and mended["view"]["hull"] == 100
              and mended["view"]["silver"] == v["silver"] - v["repair"]
              and all(s["damaging"] <= w["damaging"] for s, w in zip(mended["sound"], mended["worn"])),
              (grades, v, mended))
    r = glass()
    check("the glass opens in harbour with nothing revealed",
          not r["done"] and not r["view"]["mended"] and "result" not in r and "worn" not in r, r)
    check("the same departure answers the same", glass(mend, to("singapore")) == glass(mend, to("singapore")))
    for label, moves, code in (("a port that is not a course", [to("manila")], "move"),
                               ("a second repair", [mend, mend], "repair"),
                               ("a sale", [sell(5)], "move"),
                               ("a move after sailing", [to("singapore"), mend], "over")):
        r = glass(*moves)
        check("the glass refuses " + label, r.get("ok") is False and r.get("error") == code, r)
    unused = glass()
    post({"lesson": "market-m2", "good": "silk", "base": 3520, "moves": []})
    check("the buying lesson leaves the other lessons' holds alone", glass() == unused, (unused, glass()))
    first = post({"lesson": "storm-glass", "moves": []})["view"]
    other = {post({"lesson": "storm-glass", "moves": []})["view"]["visit"] for _i in range(5)}
    check("a new departure is picked each attempt", first["visit"] > 0 and len(other) > 1, (first, other))

    # ---- sea battles: the sighting ----
    def sea(*choices, visit=3, **extra):
        return post(dict({"lesson": "sea-sighting", "visit": visit, "moves": [{"do": "sea", "choice": c} for c in choices]}, **extra))

    for visit, best in ((3, "fight"), (4, "run"), (5, "pay")):
        for opening in ("fight", "run", "retreat", "pay"):
            chosen = [opening]
            r = sea(*chosen, visit=visit)
            while r.get("ok") and not r["done"]:
                b = r["view"]["battle"]
                shut = (opening == "pay" and b["stage"] != "parley") or (opening == "fight" and not b["can_fight"])
                chosen.append("run" if shut else opening)
                r = sea(*chosen, visit=visit)
            res = r.get("result", {})
            check("sighting {}, opening {}: {} is the good one".format(visit % 3, opening, best),
                  r.get("ok") and res["best"] == best and (res["grade"] == "good") == (opening == best)
                  and (opening != "retreat" or res["grade"] == "disaster") and len(r["table"]) == 4, r)
    r = sea()
    check("the sighting opens at the price with nothing revealed",
          not r["done"] and r["view"]["battle"]["stage"] == "parley" and r["view"]["battle"]["can_pay"]
          and "table" not in r and "result" not in r and r["view"]["frames"][0]["say"], r)
    check("the same sighting answers the same", sea("run") == sea("run"))
    clean = sea(family=True)
    check("a family screen hears the clean lines over the same fight",
          clean["view"]["frames"][0]["say"] != r["view"]["frames"][0]["say"]
          and clean["view"]["battle"]["price"] == r["view"]["battle"]["price"]
          and sea()["view"]["frames"] == r["view"]["frames"], (clean["view"]["frames"], r["view"]["frames"]))
    for visit in (3, 4, 5):
        b = sea(visit=visit)["view"]["battle"]
        for way, can in (("pay_cargo", "can_cargo"), ("pay_wu", "can_wu")):
            r = sea(way, visit=visit)
            if b.get(can):
                check("sighting {}: {} counts as paying".format(visit % 3, way), r.get("ok") and r["done"]
                      and r["opening"] == "pay" and r["result"]["grade"] == sea("pay", visit=visit)["result"]["grade"], r)
            else:
                check("sighting {}: {} is refused when it is not offered".format(visit % 3, way),
                      r.get("ok") is False and r.get("error") == "choice", r)
    for label, choices, code in (("an unknown button", ["surrender"], "move"), ("an offer nobody made", ["accept"], "choice"),
                                 ("a choice after the fight", ["pay", "run"], "over")):
        r = sea(*choices)
        check("the sighting refuses " + label, r.get("ok") is False and r.get("error") == code, r)
    first = post({"lesson": "sea-sighting", "moves": []})["view"]
    other = {post({"lesson": "sea-sighting", "moves": []})["view"]["visit"] for _i in range(5)}
    check("a new sighting is picked each attempt", first["visit"] > 0 and len(other) > 1, (first, other))

    # ---- trouble: the plea ----
    def plea(*months, visit=3, **extra):
        return post(dict({"lesson": "trouble-plea", "visit": visit, "moves": [{"do": "plea", "months": m} for m in months]}, **extra))

    for visit, best in ((3, 0), (4, 1), (5, 3)):
        grades = {m: plea(m, visit=visit) for m in (0, 1, 3)}
        check("plea scene {}: answering {} is the good one".format(visit % 3, best),
              all(r.get("ok") and r["result"]["best"] == best and (r["result"]["grade"] == "good") == (m == best)
                  and len(r["table"]) == 3 for m, r in grades.items()), grades)
        r = grades[best]["result"]
        check("plea scene {}: the result adds up".format(visit % 3),
              r["total"] == r["paid"] + r["inside"] + r["idle"] and r["idle"] == best * grades[best]["view"]["earn"], r)
    r = plea()
    check("the plea opens with the game's offer and nothing revealed",
          not r["done"] and [o["months"] for o in r["view"]["opts"]] == [0, 1, 3]
          and r["view"]["opts"][0]["pay"] == r["view"]["fine"] and "table" not in r and "result" not in r, r)
    check("the same plea answers the same", plea(1) == plea(1))
    check("a family screen gets the same sums", plea(3, family=True)["result"] == plea(3)["result"])
    for label, months, code in (("a sentence the plea never offers", [2], "move"), ("a second answer", [0, 1], "over")):
        r = plea(*months)
        check("the plea refuses " + label, r.get("ok") is False and r.get("error") == code, r)
    first = post({"lesson": "trouble-plea", "moves": []})["view"]
    other = {post({"lesson": "trouble-plea", "moves": []})["view"]["visit"] for _i in range(5)}
    check("a new plea is picked each attempt", first["visit"] > 0 and len(other) > 1, (first, other))

    # ---- fleet: the yard ----
    def yard(*moves, visit=11):
        return post({"lesson": "fleet-yard", "visit": visit, "moves": list(moves)})

    at = lambda kind, i: {"do": kind, "index": i}
    for visit in range(1, 13):
        v = yard(visit=visit)["view"]
        left = yard({"do": "done"}, visit=visit)["result"]
        best = left["best_ships"]
        moves = [at("lay_up", s["index"]) for s in v["ships"] if s["name"] not in best]
        w = yard(*moves, visit=visit)["view"]
        have = w["guns"]
        for s in (s for s in w["ships"] if not s["laid"]):
            guns = s["guns"]
            while have < w["want"] and guns < s["slots"]:
                moves, guns, have = moves + [at("buy_gun", s["index"])], guns + 1, have + 1
            while have > w["want"] and guns > 0:
                moves, guns, have = moves + [at("sell_gun", s["index"])], guns - 1, have - 1
        r = yard(*(moves + [{"do": "done"}]), visit=visit)["result"]
        check("yard {}: the cheapest fit is good and leaving it is not".format(visit),
              r["grade"] == "good" and r["meets"] and r["bill"] <= r["best"] * 1.05 and r["saved"] > 0
              and left["grade"] != "good" and r["best"] < v["opening"], (r, left, v))
    v = yard()["view"]
    laid = yard(at("lay_up", 0))["view"]
    check("laying a ship up costs a quarter of her wage and her hold sails no more",
          laid["bill"] < v["bill"] and laid["hold"] == v["hold"] - v["ships"][0]["hold"]
          and laid["ships"][0]["laid"] and laid["ships"][0]["laid_wage"] == round(v["ships"][0]["wage"] * 0.25), (v, laid))
    check("calling her back restores the fleet", yard(at("lay_up", 0), at("recall", 0))["view"]["bill"] == v["bill"])
    armed = yard(at("buy_gun", 0))["view"]
    check("a gun costs silver and hold", armed["guns"] == v["guns"] + 1 and armed["hold"] == v["hold"] - 5
          and armed["silver"] == v["silver"] - v["gun_price"] and armed["bill"] > v["bill"], (v, armed))
    for label, moves, code in (("a ship that is not there", [at("lay_up", 9)], "move"),
                               ("calling back a ship at sea", [at("recall", 0)], "yard"),
                               ("laying up the last ship", [at("lay_up", i) for i in range(5)], "yard"),
                               ("a sale", [sell(5)], "move"),
                               ("a move after the month", [{"do": "done"}, at("lay_up", 0)], "over")):
        r = yard(*moves)
        check("the yard refuses " + label, r.get("ok") is False and r.get("error") == code, r)
    first = post({"lesson": "fleet-yard", "moves": []})["view"]
    other = {post({"lesson": "fleet-yard", "moves": []})["view"]["visit"] for _i in range(5)}
    check("a new fleet is picked each attempt", first["visit"] > 0 and len(other) > 1, (first, other))

    # ---- tips: the hot tip ----
    def tip(*moves, visit=11, **extra):
        return post(dict({"lesson": "tips-boom", "good": "silk", "base": 3520, "visit": visit, "moves": list(moves)}, **extra))

    for visit in range(1, 13):
        v = tip(visit=visit)["view"]
        port = v["tip_port"]
        to = {"do": "sail", "dest": port}
        other = [c["port"] for c in v["courses"] if c["port"] != port][0]
        best = tip(to, visit=visit)["result"]["best_qty"]
        right = tip(buy(best), to, visit=visit)["result"]
        grades = [tip(*m, visit=visit)["result"]["grade"] for m in
                  ((buy(best), {"do": "wait"}, to), (buy(max(1, best // 10)), to), (buy(best), {"do": "sail", "dest": other}), (to,))]
        check("tip {}: straight and loaded is good; late or light risky; elsewhere or empty a disaster".format(visit),
              right["grade"] == "good" and right["running"] and right["profit"] > 0 and best > 0
              and grades == ["risky", "risky", "disaster", "disaster"] and right["chances"][0] == 1.0
              and right["chances"][0] > right["chances"][1] > right["chances"][2], (right, grades, v))
    r = tip()
    check("the tip names the cargo and the port and keeps the length to itself",
          not r["done"] and "{" not in r["view"]["tip_text"] and r["view"]["good_name"] in r["view"]["tip_text"]
          and "months" not in r["view"] and "result" not in r and len(r["view"]["courses"]) == 3, r)
    check("the same tip answers the same", tip(buy(100)) == tip(buy(100)))
    for label, moves, code in (("a third wait", [{"do": "wait"}] * 3, "wait"),
                               ("a port that is not a course", [{"do": "sail", "dest": "hongkong"}], "move"),
                               ("more than the silver allows", [buy(10 ** 7)], "quantity"),
                               ("a sale", [sell(5)], "move"),
                               ("a move after sailing", [{"do": "sail", "dest": r["view"]["tip_port"]}, {"do": "wait"}], "over")):
        x = tip(*moves)
        check("the tip refuses " + label, x.get("ok") is False and x.get("error") == code, x)

    # ---- late game: the patron's shares ----
    def shares(*moves, visit=11):
        return post({"lesson": "patron-shares", "visit": visit, "moves": list(moves)})

    place = lambda kind, port: {"do": kind, "port": port}
    seal = {"do": "done"}
    for visit in range(1, 13):
        v = shares(visit=visit)["view"]
        table = shares(seal, visit=visit)["table"]
        best = [place("place", x["port"]) for x in table for _n in range(x["best"])]
        done = shares(*best, seal, visit=visit)["result"]
        home = shares(*[place("place", "hongkong")] * v["earned"], seal, visit=visit)["result"]
        check("shares {}: the best placing is good, idle or at home a disaster".format(visit),
              done["grade"] == "good" and done["saved"] == done["best"] > 0 and done["placed"] == v["earned"]
              and shares(seal, visit=visit)["result"]["grade"] == "disaster" and home["grade"] == "disaster"
              and len([x for x in table if x["best"]]) >= 2, (v, table, done, home))
    v = shares()["view"]
    port = next(x["port"] for x in v["ports"] if not x["home"])
    one = shares(place("place", port))["view"]
    check("placing takes a share from the hand, and taking it back returns it",
          one["free"] == v["free"] - 1 and shares(place("place", port), place("take", port))["view"] == v, (v, one))
    check("nothing about the saving shows before the seal", "result" not in shares() and "table" not in shares(), v)
    for label, moves, code in (("taking a share it does not hold", [place("take", port)], "shares"),
                               ("more shares than were earned", [place("place", "hongkong")] * (v["earned"] + 1), "shares"),
                               ("a port off the route", [place("place", "atlantis")], "move"),
                               ("a sale", [sell(5)], "move"),
                               ("a move after the seal", [seal, place("place", port)], "over")):
        r = shares(*moves)
        check("the shares refuse " + label, r.get("ok") is False and r.get("error") == code, r)
    first = post({"lesson": "patron-shares", "moves": []})["view"]
    other = {post({"lesson": "patron-shares", "moves": []})["view"]["visit"] for _i in range(5)}
    check("a new route is picked each attempt", first["visit"] > 0 and len(other) > 1, (first, other))

    # ---- ledger: the leak ----
    def books(*moves, visit=11):
        return post({"lesson": "ledger-leak", "visit": visit, "moves": list(moves)})

    fix = lambda k: {"do": "choose", "remedy": k}
    for visit in range(1, 13):
        v = books(visit=visit)["view"]
        got = {k: books(fix(k), visit=visit) for k in v["remedies"]}
        best = max(v["remedies"], key=lambda k: -v["lines"][k])
        check("books {}: the dearest cost's remedy is good, the next risky, the rest a disaster".format(visit),
              sorted(r["result"]["grade"] for r in got.values()) == ["disaster", "disaster", "good", "risky"]
              and got[best]["result"]["grade"] == "good" and len(v["remedies"]) == 4, (v, got[best]))
    r = books()
    check("the books open with nothing marked", not r["done"] and "result" not in r and "ranked" not in r, r)
    check("the same year answers the same", books() == books())
    spare = next(k for k in ("upkeep", "interest", "pa_fine", "robbed", "plundered", "wh_rent") if k not in r["view"]["remedies"])
    for label, moves, code in (("a remedy not on offer", [fix(spare)], "move"), ("a made-up remedy", [fix("luck")], "move"),
                               ("two remedies", [fix(r["view"]["remedies"][0])] * 2, "over"), ("a sale", [sell(5)], "move")):
        x = books(*moves)
        check("the books refuse " + label, x.get("ok") is False and x.get("error") == code, x)
    first = post({"lesson": "ledger-leak", "moves": []})["view"]
    other = {post({"lesson": "ledger-leak", "moves": []})["view"]["visit"] for _i in range(5)}
    check("a new year is picked each attempt", first["visit"] > 0 and len(other) > 1, (first, other))

    # ---- the tally: the runs ----
    def tally(*moves, visit=11):
        return post({"lesson": "tally-runs", "visit": visit, "moves": list(moves)})

    back = lambda i: {"do": "back", "run": i}
    for visit in range(1, 13):
        rows = tally(visit=visit)["view"]["runs"]
        got = [tally(back(i), visit=visit)["result"] for i in range(4)]
        each = [r["profit"] / float(r["voyages"]) for r in rows]
        best, most = each.index(max(each)), max(range(4), key=lambda i: rows[i]["profit"])
        check("record {}: the best earner a voyage is good, and the biggest total is not it".format(visit),
              sorted(x["grade"] for x in got) == ["disaster", "disaster", "good", "risky"] and got[best]["grade"] == "good"
              and most != best and got[most]["grade"] == "risky" and len({r["good"] for r in rows}) == 4, (rows, got))
    r = tally()
    check("the record opens with nothing averaged", not r["done"] and "result" not in r and "ranked" not in r, r)
    check("the same record answers the same", tally() == tally())
    for label, moves, code in (("a fifth run", [back(4)], "move"), ("a run named in words", [{"do": "back", "run": "one"}], "move"),
                               ("two bets", [back(0), back(1)], "over"), ("a sale", [sell(5)], "move")):
        x = tally(*moves)
        check("the tally refuses " + label, x.get("ok") is False and x.get("error") == code, x)
    first = post({"lesson": "tally-runs", "moves": []})["view"]
    other = {post({"lesson": "tally-runs", "moves": []})["view"]["visit"] for _i in range(5)}
    check("a new record is picked each attempt", first["visit"] > 0 and len(other) > 1, (first, other))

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
