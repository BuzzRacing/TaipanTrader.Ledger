"""Audit: is the persona on screen the one whose voice is playing?

Runs a throwaway copy of the game (nothing in this folder is written, no voice is paid for), collects who
reads every spoken line and the Table feed of a played game, then hands both to cue_match_faces.cjs, which
runs the screens' own picture-picking code against the Media Library.

    python tests/cue_match_test.py                       the settings and library in config/
    python tests/cue_match_test.py --live crimson.ledger the live game's cast and library (read only)

Exits 1 while any screen can show a different persona (or a different woman) from the voice.
"""
import argparse
import glob
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("--live", help="address of a running game, for its cast and library")
ARGS = ap.parse_args()

TMP = tempfile.mkdtemp(prefix="seatrader-cues-")
for f in glob.glob(os.path.join(REPO, "*.py")):
    shutil.copy(f, TMP)
os.makedirs(os.path.join(TMP, "config", "banks"))
for name in ("settings.json", "media.json", os.path.join("banks", "overlay.json")):
    src = os.path.join(REPO, "config", name)
    if os.path.isfile(src):
        shutil.copy(src, os.path.join(TMP, "config", name))
sys.path.insert(0, TMP)
sys.dont_write_bytecode = True
os.environ.pop("INWORLD_API_KEY", None)

import cast          # noqa: E402
import engine        # noqa: E402
import fonts         # noqa: E402
import journal       # noqa: E402
import media         # noqa: E402
import voice         # noqa: E402
import server        # noqa: E402


def no_network(*_a, **_k):
    raise RuntimeError("the audit never calls Inworld")


voice._transport = no_network
voice.set_key("dGVzdGtleTp0ZXN0c2VjcmV0MTIz")
fonts.ensure = lambda *a, **k: None
cfg = server.apply_settings()

# ------------------------------------------------------- 1. who reads each line
AMOUNT = re.compile(r"cost|fine|gain|amount|price|total|cash|value|owed|paid|fee|lost|booty|worth|silver|debt|sum|tax")
WORDS = {"port": "Manila", "home": "Hong Kong", "where": "Manila", "dest": "Manila", "origin": "Hong Kong",
         "ship": "Junk", "name": "Lucky Star", "good": "Rice", "goods": "Rice", "firm": "Ann & Co",
         "rank": "Trader", "line": "Good day.", "tier": "warm"}


def sample(key):
    names = set(re.findall(r"\{(\w+)\}", engine.TEXT.get(key, "")))
    values = {n: WORDS.get(n, "$12,000" if AMOUNT.search(n) else "3") for n in names if n not in engine.TOKENS}
    return engine.tx(key, **values)


lines = []
for key in cast.spoken_keys(engine.TEXT):
    default = cast.speaker_for(cfg, key)
    if not default:
        continue
    text = sample(key)
    kind = {"l": "log", "n": "news"}.get(key.split(".")[0], "msg")
    clip = voice.PLAN.line(text, kind, port="manila")
    why = ""
    if not clip:
        matched = voice.PLAN.matcher.match(text)[0]
        said = voice.PLAN.spoken(matched, voice.PLAN.matcher.match(text)[1], text) if matched else text
        why = ("says a figure aloud" if voice.FIGURE.search(said) else
               "routine line, switched off" if key in voice.ROUTINE_LOG else "not read")
    lines.append({"key": key, "default": default, "kind": kind, "who": (clip or {}).get("v") or (clip or {}).get("c", ""), "why": why})

# In every port, the Mayor's and the shipwright's lines are heard in that port's own woman's voice.
unheard = []
for role, mine in (("mayor", "l.band_favoured"), ("shipwright", "m.gun_mounted")):
    for port, info_ in engine.PORTS.items():
        text = engine.tx(mine, port=info_["name"], name="Lucky Star")
        clip = voice.PLAN.line(text, "msg" if mine.startswith("m.") else "log", port=port) or {}
        want = cast.PORT_VOICES.get(role, "?") + port
        if clip.get("v") != want:
            unheard.append("{} in {}: {} should be heard, got {}".format(role, port, want, clip.get("v") or clip.get("c")))

# ------------------------------------------------------- 2. the library
if ARGS.live:
    with urllib.request.urlopen("http://{}/api/info".format(ARGS.live), timeout=20) as r:
        info = json.load(r)
    library, people = info["media"], info["voice"]["cast"]
    # a game not yet running this code has no port women: audit the screens as they will be with them
    people = dict(cast.public_cast(cfg), **people)
else:
    media._exists = lambda url: True      # the picture files stay in the real folder; only their list is needed
    library, people = media.public(cfg), cast.public_cast(cfg)


# ------------------------------------------------------- 3. a played game, as the Table receives it
def play():
    from http.server import ThreadingHTTPServer
    import threading
    engine.R["captains"]["typed"] = True
    engine.R["pirates"]["chance"] = 0.35
    server.HUB = server.Hub(engine.Game(seed=7), "http://audit")
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    httpd.RequestHandlerClass.log_message = lambda *a: None
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:{}".format(httpd.server_address[1])

    def call(path, body=None):
        req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)

    journal.open_game(server.HUB.game, "audit", *server.settings_now(), kind="game_start")
    token = call("/api/join", {"name": "Ann", "firm": "Ann & Co"})["token"]
    game = server.HUB.game
    pid = game.pid_for_token(token)
    here = {pid}
    game.act(pid, {"type": "start"}, present=list(here))
    me = game.s["players"][pid]
    events, voices, seen, refused = [], {}, set(), {}
    cursor = {"game": game.s["game_id"], "level": "open", "after": 0}

    def drain():
        while True:
            feed = call("/api/table?game={game}&level={level}&after={after}".format(**cursor))
            for e in feed.get("events") or []:
                if e["n"] not in seen:
                    seen.add(e["n"])
                    events.append(e)
            d = feed["delivery"]
            cursor["after"] = d["through"]
            if not d["more"]:
                voices.update(feed.get("state", {}).get("voice") or {})
                return

    def act(kind, **a):
        res = call("/api/act", dict(a, token=token, type=kind))
        if not res["ok"]:
            refused[kind] = res.get("error")
        drain()
        return res["ok"]

    ports = list(engine.PORTS)
    rng = random.Random(3)
    for month in range(40):
        if game.s["phase"] == "ended":
            break
        me["cash"] = 5_000_000
        if me.get("jail"):
            act("stay")
        else:
            home = engine.home_of(me)
            good = sorted(engine.GOODS)[month % len(engine.GOODS)]
            act("buy", good=good, qty=10)
            act("sell", good=good, qty=5)
            act("gift", amount=game.gift_min(me) * 3)
            act("shares", op="buy", n=1)
            act("sell_gun", index=0)
            if me["port"] == home:
                act("bank", op="deposit", amount=5000)
                act("bank", op="withdraw", amount=1000)
                act("loan", op="borrow", amount=1000)
                act("loan", op="repay", amount=500)
                act("protection")
                act("estate", op="buy")
            for kind in engine.SHIPS:
                if act("buy_ship", ship=kind):
                    break
            for i in range(len(me["ships"])):
                if act("buy_gun", index=i):
                    break
            for i in range(len(me["ships"])):
                if act("buy_cannon", index=i):
                    act("sell_cannon", index=i)
                    break
            me["ships"][0]["hull"] = max(1, me["ships"][0]["hull"] - 5)
            act("repair", index="all")
            dest = home if me["port"] != home and month % 2 else rng.choice([p for p in ports if p != me["port"]])
            act("sail", dest=dest, orders="fight" if month % 2 else "run")
        with server.HUB.cond:
            game.maybe_advance(here)
            game.fight_out(here)
        drain()
        cu = me.get("customs")
        if cu and cu.get("status") == "declare":
            act("customs_declare", values={ln["good"]: ln["value"] // (2 if month % 3 == 0 else 1) for ln in cu["lines"]})
        for kind in ("customs_done", "storm_ack", "robbery_ack", "promotion_ack", "mayor_commission_ack"):
            if kind != "mayor_commission_ack" or me.get("mayor_commission"):
                act(kind)
    httpd.shutdown()
    return events, voices, refused


events, voices, refused = play()
if not any(e.get("clips") or e.get("report") for e in events):
    sys.exit("The played game reached the Table with no voiced scenes: the audit is broken, not passing.")
data = {"cast": people, "lines": lines, "library": library, "events": events, "news": voices.get("news") or [],
        "ports": {k: {"name": v["name"], "officer": v.get("officer", "")} for k, v in engine.PORTS.items()},
        "source": ARGS.live or "config/ in this folder", "unheard": unheard}
path = os.path.join(TMP, "audit.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f)
try:
    code = subprocess.call(["node", os.path.join(REPO, "tests", "cue_match_faces.cjs"), path], cwd=REPO)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
