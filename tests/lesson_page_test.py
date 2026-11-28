"""The purse lesson's page and the keeper of its practice process (practice_runner.py): the page and its files are
served without a seat, the lobby and the Manual link to it, every wording key it asks for exists, and the practice
process is started, restarted after it stops, and ended with the game (even if the game just disappears).

Run from the project folder:  python tests/lesson_page_test.py
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
import manual_feed  # noqa: E402
import manual_text  # noqa: E402
import practice_runner  # noqa: E402
import strings  # noqa: E402

failed = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  " + str(detail)[:600]))
    if not ok:
        failed.append(name)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


html, js = read("web", "manual.html"), read("web", "lesson.js")
for src in re.findall(r'(?:src|href)="/([^"?]+)', html):
    if not src.startswith(("assets/", "fonts.css", "theme.css")):
        check("served file %s exists" % src, os.path.exists(os.path.join(ROOT, "web", src)))
orders = read("web", "lesson-orders.js")
desk = read("web", "lesson-desk.js")
purse_money = read("web", "lesson-money.js")
glass = read("web", "lesson-storm.js")
sea = read("web", "lesson-sea.js")
both = js + orders + desk + purse_money + glass + sea
moods = ("unavailable", "refused", "grade.good", "grade.risky", "grade.disaster", "grade.unfinished")
says = ("say.open", "say.good", "say.risky", "say.bad", "say.nudge")
keys = {"man.m3." + k for k in re.findall(r'T3\("([a-z0-9_.]+)"', both) if not k.endswith(".")}
keys |= {"man.m2." + k for k in re.findall(r'T2\("([a-z0-9_.]+)"', orders) if not k.endswith(".")}
keys |= {"man.a1." + k for k in re.findall(r'\bT\("([a-z0-9_.]+)"', desk) if not k.endswith(".")}
keys |= {"man.mo." + k for k in re.findall(r'\bT\("([a-z0-9_.]+)"', purse_money) if not k.endswith(".")}
keys |= {"man.mo." + k for k in says[:4]}
keys |= {"man.st." + k for k in re.findall(r'\bT\("([a-z0-9_.]+)"', glass) if not k.endswith(".")}
keys |= {"man.st." + k for k in says[:4]}
keys |= {"man.sb." + k for k in re.findall(r'\bT\("([a-z0-9_.]+)"', sea) if not k.endswith((".", "_"))}
keys |= {"man.sb." + k for k in says[:4]} | {"man.sb.plan_" + k for k in ("fight", "run", "retreat", "pay")}
keys |= {"man.m3." + k for k in moods + says} | {p + k for p in ("man.m2.", "man.a1.") for k in says}
keys |= set(re.findall(r'\bte?\("((?:market|btn|col|man|customs|plea|loan|bank|sail|fleet|battle)\.[a-z0-9_.]*[a-z0-9_])"', both))
check("every wording key the lessons ask for exists", all(k in strings.EN for k in keys), [k for k in keys if k not in strings.EN])
for prefix, call_name, source in (("man.m3.", "T3", both), ("man.m2.", "T2", orders), ("man.a1.", "T", desk), ("man.mo.", "T", purse_money), ("man.st.", "T", glass), ("man.sb.", "T", sea)):
    for key in sorted(k for k in manual_text.EN if k.startswith(prefix)):
        # a placeholder the page never fills would show as {name} on screen
        short = key[len(prefix):]
        for name in re.findall(r"\{(\w+)\}", manual_text.EN[key]):
            call = re.search(r'%s\("%s", \{([^}]*)\}' % (call_name, re.escape(short)), source)
            check("%s gets {%s}" % (key, name), bool(call) and re.search(r"\b%s\b" % name, call.group(1)) is not None)
check("the lessons have no voice or sound yet", not re.search(r"\b(Voice|SeaAudio|Soundscape)\.", both))
check("the buying lesson uses the game's own Buy button, sells-back chip, row heat and confirm box",
      all(c in orders for c in ('class="mk-table"', 'class="mk-range"', "mk-go buy", "mk-pl back", "heat-",
                                "modal purse-ask", "market.buy_confirm_title", "buyPast(", "LessonKit.verdict")))
check("the buying lesson leaves out Max", "mk-max" not in orders)
check("the desk lesson uses the game's own desk and its styles",
      all(c in desk for c in ("cx-desk", "cx-rate heat", "cx-pay-btn", "cx-seal", "customs.pay_sub.", "customs.declare_btn",
                              "LessonKit.verdict")) and 'href="/customs.css' in html)
check("Manila keeps the desk and its jail",
      all(c in desk for c in ('"officer_manila"', '"warden_manila"', "jail_cell", "jl-opt", "tax_bad", "tax_good"))
      and 'href="/jail.css' in html)
check("the money lesson uses the game's own Port services and shares their bar's sums",
      all(c in purse_money for c in ("pt-service", "pt-transfer", "pt-range", "pt-stats", "serviceBar(", "serviceAmount(",
                                     "btn.whole_debt", "bank.rest", "LessonKit.verdict"))
      and not re.search(r"^function (serviceBar|serviceAmount)\(", read("web", "player.js"), re.M)
      and 'id="ls-next"${complete ? "" : " disabled"}' in purse_money)
check("the storm lesson uses the game's own Set sail cards, repair button and weather pictures",
      all(c in glass for c in ("dest sail-card", "dest-art", "dest-stat", "sailIcon(", "fleet.repair_all", "sail.go",
                               "LessonKit.verdict", 'Tutor.panel("crier"'))
      and "WeatherGlass.shots(" in read("web", "manual.js") and 'src="/weather-glass.js' in html
      and not re.search(r"^function sailIcon\(", read("web", "player.js"), re.M)
      and "function sailIcon(" in read("web", "market-trade.js"))
check("the sea lesson uses the game's own battle pieces, buttons and pictures",
      all(c in sea for c in ("Battle.parts.acts(", "Battle.parts.fleet()", "Battle.parts.junks(", "Battle.parts.picture(",
                             "sf-scope", "LessonKit.verdict", 'Tutor.panel("bosun"'))
      and ":is(#seafight, .sf-scope) .sf-btn" in read("web", "battle.css")
      and 'href="/battle.css' in html and 'src="/battle.js' in html)
check("Next waits for a passed lesson",
      all('id="ls-next"${complete ? "" : " disabled"}' in s for s in (js, orders, desk, glass, sea)))
check("the Manual never says dice", not [k for k, v in manual_text.EN.items() if "dice" in v.lower()])
check("the desk lesson never shows the hold's worth before the ruling", "v.value" not in desk and "worth_cargo" not in desk)
check("the lesson uses the game's own market bar and button",
      all(c in js for c in ('class="mk-table"', 'class="mk-range"', "mk-go sell", "modal purse-ask",
                             'class="mk-allslot"', "mk-allcargo", "mk-cancel", "mk-alltd")))
check("the lesson leaves out the advanced Max buttons", "mk-max" not in js and "market.max" not in js)
check("the persona teaches from beside the words", 'Tutor.panel("comprador"' in js)
check("the lesson uses the game's trade sums", "/market-trade.js" in html and "function quote" not in js)
index = read("web", "index.html")
check("the game loads the shared sums before the Captain's screen",
      0 < index.find("/market-trade.js") < index.find("/player.js"))
player = read("web", "player.js")
check("the sums live in one place only",
      not re.search(r"^function (quote|purseLeft|purseCut|pursePast|fullSale|barStyle|avgOf|"
                    r"fullSellBack|sellBackOf|bigBuy|backHeat|buyPast)\(", player, re.M))
check("the lobby and join screens link to the lesson", 'href="/manual/purse"' in read("web", "thresholds.js"))
book = read("web", "manual.js")
check("the lessons are drawn on the book's right-hand page",
      'id="mn-lesson"' in book and all(n in book for n in ("OrdersLesson", "PurseLesson", "DeskLesson", "MoneyLesson", "StormLesson", "SeaLesson", ".mount(host, M.info)")))
check("the practice panel never repeats the left page's picture",
      "used.has(i.u)" in book and ".mn-keeper img, .mn-keeper video" in book
      and book.find('app.querySelector(".mn-right").innerHTML = rightPage(c)') > book.find('class="mn-page mn-left"'))
check("the lesson never opens or leaves for another page",
      not re.search(r"window\.open|target=|location\s*(\.href)?\s*=", both) and "/manual/purse" not in both)
check("there is no separate lesson page", not os.path.exists(os.path.join(ROOT, "web", "lesson.html")))
check("the lobby link stays in the same window", 'href="/manual/purse">' in read("web", "thresholds.js"))
check("the lesson's address serves the book", '("/manual", "/Manual", "/manual/purse")' in read("server.py"))
order = [html.find(x) for x in ("/market-trade.js", "/lesson.js", "/lesson-orders.js", "/lesson-desk.js", "/lesson-money.js", "/lesson-storm.js", "/lesson-sea.js", "/manual.js")]
check("the book loads the sums, then the lessons, then itself", 0 < order[0] and order == sorted(order), order)


# ---- the keeper ----
def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def answers(port):
    ask = urllib.request.Request("http://127.0.0.1:{}/attempt".format(port),
                                 data=json.dumps({"lesson": "market-m3", "moves": []}).encode())
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(ask, timeout=2) as r:
            return json.loads(r.read())["ok"]
    except OSError:
        return False


def until(test, seconds=40):
    end = time.time() + seconds
    while time.time() < end:
        if test():
            return True
        time.sleep(0.2)
    return False


os.environ.pop("SEATRADER_PRACTICE_PORT", None)
check("with no practice process started, the game asks nobody",
      manual_feed.practice({"lesson": "market-m3"}).get("unavailable") is True)
log = []
runner = practice_runner.Runner(lambda level, cat, msg: log.append((level, msg)))


def asked():
    return os.environ.get("SEATRADER_PRACTICE_PORT") == runner.port and runner.port and answers(int(runner.port))


try:
    runner.start()
    check("it starts the practice process and tells the game where to ask", until(asked), log)
    first, taken = runner.proc, int(runner.port)
    first.kill()
    first.wait()
    with socket.socket() as squatter:               # another program takes the old port before the restart
        squatter.bind(("127.0.0.1", taken))
        squatter.listen()
        check("it restarts on a free port when it stops",
              until(lambda: runner.proc is not first and asked() and int(runner.port) != taken), log)
    port = int(runner.port)
    check("and writes the stop down", any(level == "WARN" for level, _m in log), log)
    second = runner.proc
    runner.stop()
    check("it ends the process with the game", second.poll() is not None and not answers(port), second.poll())
    time.sleep(1.5)
    check("and does not start another", runner.proc is second)
finally:
    runner.stop()

port = free_port()
os.environ["SEATRADER_PRACTICE_PORT"] = str(port)
orphan = subprocess.Popen([sys.executable, os.path.join(ROOT, "practice.py")], cwd=ROOT, stdin=subprocess.PIPE,
                          stdout=subprocess.DEVNULL, env=dict(os.environ, SEATRADER_PRACTICE_PARENT="1"))
try:
    until(lambda: answers(port))
    orphan.stdin.close()                           # what happens when the game server vanishes
    check("the process leaves when its game server is gone", until(lambda: orphan.poll() is not None, 10))
finally:
    if orphan.poll() is None:
        orphan.kill()

print("\n%d failed" % len(failed) if failed else "\nall passed")
sys.exit(1 if failed else 0)
