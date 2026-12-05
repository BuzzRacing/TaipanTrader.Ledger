"""Preview the Table with sample scenes or recorded Table events and the live gallery."""
import argparse
import copy
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
import time
from urllib.parse import parse_qs, unquote, urlparse
import urllib.request
import io
import math
import struct
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
import engine
import harbor_view


def journey_sample():
    cfg = config.defaults()
    cfg["rules"]["start"]["where"] = "home"
    cfg["rules"]["weather"]["storm_chance"] = [0, 0, 0, 0]
    cfg["rules"]["weather"]["offcourse"] = 0
    cfg["rules"]["pirates"]["chance"] = 0
    cfg["rules"]["liyuen"]["chance"] = 0
    engine.configure(cfg)
    game = engine.Game(seed=19)
    game.join("Anthony", "")
    game.admin("start", {})
    p = game.s["players"]["p1"]
    p["cash"] = 100000
    game.act("p1", {"type":"buy", "good":"tea", "qty":20}, present=["p1"])
    rows = []
    game.on_event = lambda e: rows.append(copy.deepcopy(e))
    game.act("p1", {"type":"sail", "dest":"singapore", "orders":"run"}, present=["p1"])
    game.maybe_advance({"p1"})
    game.fight_out({"p1"})
    values = {ln["good"]: ln["value"] for ln in p["customs"]["lines"]}
    game.act("p1", {"type":"customs_declare", "values":values}, present=["p1"])
    game.act("p1", {"type":"customs_done"}, present=["p1"])
    events = []
    for e in rows:
        if e["type"] not in ("sailed", "arrived", "customs_open", "customs_declare"):
            continue
        row = {"n":len(events)+1, "pid":"p1", "turn":e["turn"], "type":e["type"],
               "port":e.get("port"), "origin":e.get("origin"), "dest":e.get("dest"),
               "text":e.get("result") or e["msg"], "report":e.get("table_report"),
               "focus":e.get("table_focus"), "welcome":e.get("welcome"), "date":engine.date_label(e["turn"])}
        key = {"sailed":"gm.departure", "arrived":"gm.arrival", "customs_declare":"gm.customs_clear"}.get(e["type"])
        if key:
            row["bridge"] = {"text":engine.tx(key, port=engine.PORTS[e.get("dest") or e.get("port")]["name"])}
        if e["type"] == "sailed":
            row["narration"] = {"text":engine.tx("l.table_underway", port=engine.PORTS[e["dest"]]["name"])}
            row["passage"] = {k:copy.deepcopy(e[k]) for k in ("sea","orders","protect")}
            row["passage"]["manifest"] = copy.deepcopy(e["table_manifest"])
            row["passage"]["weather"] = copy.deepcopy(e["table_weather"])
        events.append(row)
    return game, events


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gallery", required=True)
    ap.add_argument("--port", type=int, default=18884)
    ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--audio-test", action="store_true", help="Use an eight-second generated tone to check Table audio timing.")
    ap.add_argument("--recording", type=Path, help="Local Table feed JSON with the events to replay at /table?scene=recorded.")
    args = ap.parse_args()
    gallery = args.gallery.rstrip("/")
    cache = {}
    recording = None
    if args.recording:
        try:
            recording = json.loads(args.recording.read_text(encoding="utf-8-sig"))
            if (recording["level"] != "open" or not isinstance(recording["focus"], dict)
                    or not isinstance(recording["state"], dict)):
                raise ValueError("Expected an open Table feed with a captain snapshot.")
            rows = recording.pop("events")
            numbers = [row["n"] for row in rows]
            if (not numbers or any(type(n) is not int or n < 1 for n in numbers)
                    or numbers != sorted(set(numbers))):
                raise ValueError("Expected a nonempty sequence with strictly increasing event numbers.")
        except (OSError, KeyError, TypeError, ValueError) as exc:
            ap.error("Invalid Table recording: {}".format(exc))

    def remote(path):
        if path not in cache:
            with urllib.request.urlopen(gallery + path, timeout=15) as response:
                cache[path] = (response.read(), response.headers.get("Content-Type", "application/octet-stream"))
        return cache[path]

    info = json.loads(remote("/api/info")[0])
    info["voice"]["enabled"] = args.audio_test
    if recording is not None:
        first = rows[0]
        recording["state"].update(cfg=info["cfg"], turn=first["turn"], date=first.get("date"), news=[])
        recording["focus"].update(first.get("focus") or {})
        for field in ("storm", "battle", "jail", "legend", "robbery", "customs", "promotion"):
            recording["focus"][field] = None
        recording["focus"]["fights"] = []
        if first["type"] == "sailed":
            recording["focus"]["port"] = first["origin"]
        recording.update(turn=first["turn"], activity=[], voice={})
    tone = io.BytesIO()
    if args.audio_test:
        with wave.open(tone, "wb") as wav:
            wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
            wav.writeframes(b"".join(struct.pack("<h", int(900 * math.sin(2 * math.pi * 220 * i / 8000)))
                                     for i in range(8 * 8000)))
    engine.configure(config.defaults())
    game = engine.Game(seed=19)
    game.join("Anthony", "")
    game.admin("start", {})
    p = game.s["players"]["p1"]
    p.update(firm="House Bombay", port="hongkong", cash=84600, bank=200000, debt=0)
    game.s["turn"] = 5
    snapshot = game.view("p1", ["p1"])
    snapshot.update(game_id="table-preview", cfg=info["cfg"], date="June 1860")
    base = harbor_view.view(game, ["p1"], snapshot)
    base.update(game_id="table-preview", voice={}, version=1)
    for key in ("gm.welcome", "gm.ask_sail", "gm.ask_battle", "gm.return", "gm.storm", "gm.finale", "gm.month_open.2"):
        base.setdefault("host", {})[key] = {"text": engine.tx(key, name="Anthony"), "clip": None}

    def fixture(kind, elapsed, origin="hongkong", destination="singapore"):
        feed = copy.deepcopy(base)
        f, s = feed["focus"], feed["state"]
        feed["events"] = []
        f["customs"] = None
        f["jail"] = None
        if kind in ("campaign", "campaign-chapter"):
            year = 19 if kind == "campaign-chapter" and elapsed >= 5 else 18
            s["turn"] = feed["turn"] = (year - 1) * 12
            feed["campaign"] = {
                "year": year, "home": "hongkong", "estate": {"stage": 3, "title": "Palace"},
                "history_available": True, "visits": {"hongkong": 28, "singapore": 21, "manila": 13, "calcutta": 8, "batavia": 5},
                "routes": [{"origin": a, "dest": b, "count": 6} for a in engine.PORTS for b in engine.PORTS if a != b],
                "contracts": {"calcutta": 2, "manila": 1, "singapore": 3},
                "favoured": ["hongkong", "manila", "singapore"],
            }
        if kind in ("route", "rough-voyage", "fleet", "protected", "unprotected"):
            if kind == "fleet":
                fleet_types = ["clipper", "countryship", "gunboat"] * 5 + ["flagship"]
                fleet_types = [key if key in engine.SHIPS else f["ships"][0]["type"] for key in fleet_types]
                f["ships"] = [{"type": key, "name": f"Preview {key} {i + 1}",
                               "hull": engine.SHIPS[key]["hull"], "guns": 0, "cannons": 0}
                              for i, key in enumerate(fleet_types)]
            origin = origin if origin in engine.PORTS else "hongkong"
            destination = destination if destination in engine.PORTS else "singapore"
            f["port"] = origin
            s["players"][0]["port"] = origin
            if elapsed >= 2 and origin != destination:
                feed["events"] = [{"n":1,"pid":"p1","turn":5,"type":"sailed","origin":origin,"dest":destination,
                                   "focus":copy.deepcopy(f),"date":"June 1860",
                                   "passage":dict(copy.deepcopy(journey_events[0]["passage"]),sea=2 if kind == "rough-voyage" else max(s["weather"][engine.PORTS[origin]["region"]],s["weather"][engine.PORTS[destination]["region"]])),
                                   "bridge":{"text":engine.tx("gm.departure",port=engine.PORTS[destination]["name"])},
                                   "narration":{"text":engine.tx("l.table_underway",port=engine.PORTS[destination]["name"])}}]
                if kind == "rough-voyage":
                    feed["events"][0]["passage"]["weather"] = {key:2 for key in s["weather"]}
                if kind == "fleet":
                    feed["events"][0]["passage"].pop("manifest",None)
                if kind in ("protected", "unprotected"):
                    feed["events"][0]["passage"]["protect"] = 3 if kind == "protected" else 0
        elif kind in ("arrival", "hongkong-arrival"):
            if elapsed >= 2:
                feed["events"] = [copy.deepcopy(next(e for e in journey_events if e["type"] == "arrived"))]
                feed["events"][0]["n"] = 1
                port = "hongkong" if kind == "hongkong-arrival" else destination
                port = port if port in engine.PORTS else "singapore"
                f["port"] = s["players"][0]["port"] = port
                feed["events"][0].update(port=port, focus=copy.deepcopy(f),
                                         welcome=f"Welcome to {engine.PORTS[port]['name']}, Captain.")
        elif kind == "port-business":
            feed["current_visit"] = {
                "port": f["port"], "start": None, "buy": {}, "sell": {}, "counts": {}, "bank_moves": {},
            }
            if elapsed >= 5:
                feed["current_visit"].update(
                    buy={"tea": 20}, sell={"silk": 10}, counts={"repair": 2, "ship": 1},
                    bank_moves={"deposit": 25000, "withdraw": 5000},
                )
        elif kind in ("hongkong-visit", "singapore-visit", "harbour-visit"):
            if elapsed >= 2:
                if kind != "harbour-visit":
                    origin = "hongkong" if kind == "hongkong-visit" else "singapore"
                origin = origin if origin in engine.PORTS else "hongkong"
                destination = "singapore" if origin == "hongkong" else "hongkong"
                f["port"] = s["players"][0]["port"] = origin
                f["ships"].append({"type":"clipper","name":"New Dawn","hull":engine.SHIPS["clipper"]["hull"],"guns":0})
                passage = copy.deepcopy(journey_events[0]["passage"])
                passage["manifest"]["ships"] = len(f["ships"])
                passage["manifest"]["capacity"] = sum(engine.ship_hold(sh) for sh in f["ships"])
                feed["events"] = [dict(n=1,pid="p1",turn=5,port=origin,type="sailed",
                                      origin=origin,dest=destination,focus=copy.deepcopy(f),
                                      passage=passage,
                                      visit={"port":origin,"buy":{"tea":20},"sell":{"silk":10},
                                             "cash":[100000,84600],"bank":[180000,200000],"debt":[0,0],
                                             "bank_moves":{"deposit":25000,"withdraw":5000},
                                             "counts":{"repair":1,"ship":1},"dues":300})]
        elif kind in ("journey", "voyage"):
            feed["events"] = copy.deepcopy(journey_events) if elapsed >= 2 else []
            for e in feed["events"]:
                e["at"] = int(time.time() * 1000)
            if elapsed >= 2:
                f.update(port="singapore", customs=None)
                s["players"][0]["port"] = "singapore"
        elif kind in ("battle-sequence", "lord-sequence", "squall-sequence", "typhoon-sequence", "escape-sequence"):
            if elapsed >= 2:
                sailed = copy.deepcopy(journey_events[0])
                battle = copy.deepcopy(fight_sample)
                ships = [{**ship, "hull1": round(ship["max"]*.6), "lost": False} for ship in battle["ships"][:3]]
                ships[-1].update(hull1=0, lost=True)
                sailed["passage"]["orders"] = "fight"
                if kind in ("squall-sequence", "typhoon-sequence"):
                    level = 2 if kind == "squall-sequence" else 3
                    sailed["passage"].update(sea=level, weather={"china":level, "south":1})
                sailed["focus"].update(firm=f["firm"], worth=f["worth"], ships=[
                    {"type":ship["type"], "name":ship["name"], "hull":ship["hull0"]} for ship in ships])
                sailed["passage"]["manifest"]["ships"] = len(ships)
                sailed["passage"]["manifest"]["capacity"] = sum(engine.ship_hold(ship) for ship in sailed["focus"]["ships"])
                sailed["passage"]["manifest"]["guns"] = sum(ship["guns0"] for ship in ships)
                sailed["passage"]["manifest"]["cannons"] = sum(ship["cannons0"] for ship in ships)
                battle.update(kind="pirates", orders="fight", outcome="won", n=4, sunk=4, ships=ships,
                              booty=18000, paid=0, net=-24000, prize=[{"good":"silk","qty":12}],
                              cargo=[{"good":"tea","qty":20}], beat={"frames":[{"moment":"broadside",
                                  "say":"Run out the bloody guns!","cap":"A broadside through the smoke",
                                  "foe":"Li Yue does not chase, darling. She waits.","foe_by":"pirate"}]})
                if kind == "lord-sequence":
                    battle.update(kind="lord", outcome="broke_off", sunk=1, booty=0, prize=[])
                    battle["beat"]["frames"].insert(0, {"moment":"broadside", "say":"All hands, hold the line!",
                                                      "cap":"Under fire"})
                elif kind == "escape-sequence":
                    sailed["passage"]["orders"] = "run"
                    battle.update(orders="run", outcome="away", sunk=0, booty=0, prize=[], net=0, cargo=[],
                                  beat={"frames":[{"moment":"got_away","cap":"Clear of the pirates","say":"Keep her under sail!"}]})
                    for ship in ships:
                        ship.update(hull1=ship["hull0"], lost=False)
                feed["events"] = [sailed, dict(n=2, pid=sailed["pid"], turn=sailed["turn"],
                    type="battle_result", port=sailed["dest"], report=battle)]
        elif kind in ("battle-result","aftermath","aftermath-wrecked"):
            if elapsed >= 2:
                feed["events"] = [{"n":1, "pid":"p1", "turn":5, "type":"battle_result", "port":"manila", "report":fight_sample}]
                if kind.startswith("aftermath"):
                    feed["events"][0]["report"]={"id":"aftermath-fixture","kind":"pirates","outcome":"wrecked" if kind.endswith("wrecked") else "won","n":3,"sunk":2,"booty":0,"net":-500,"ships":[{"type":"junk","name":"Jade Wind","max":100,"hull0":100,"hull1":0 if kind.endswith("wrecked") else 35,"lost":kind.endswith("wrecked")},{"type":"clipper","name":"Silver Dawn","max":160,"hull0":160,"hull1":0,"lost":True},{"type":"barque","name":"Sea Lantern","max":200,"hull0":180,"hull1":0 if kind.endswith("wrecked") else 150,"lost":kind.endswith("wrecked")} ]}
        elif kind == "promotion":
            rank=info["data"]["ranks"][2] if "data" in info else engine.CFG["ranks"][2]
            f["promotion"]={"id":1,"title":rank["title"],"rank_id":rank["id"],"port":"hongkong","text":"Preview: the Mayor's recorded congratulations.","record":{"name":"Anthony","firm":"House Bombay","previous":{"title":"Clerk"},"worth":500000,"ships":4,"date":"June 1860"}}
        elif kind == "estate":
            if elapsed>=2:
                feed["events"]=[{"n":1,"pid":"p1","turn":5,"port":"hongkong","type":"estate","milestone":{"stage":2,"title":"Mansion","cost":250000,"rep":10}}]
        elif kind in ("robbery","robbery-house"):
            f["robbery"]={"id":1,"turn":5,"port":"hongkong","kind":"house" if kind.endswith("house") else "street","value":4200,"silver":4200,"goods":{"tea":12,"silk":4} if kind.endswith("house") else {}}
            feed["voice"]={"robbery":{"text":"Preview: Magpie's recorded robbery line.","clip":None}}
        elif kind in ("storm", "storm-aftermath", "storm-missing"):
            f["storm"] = {"id": 1, "turn": 5, "band": "heavy", "card": True, "typhoon": False,
                          "lines": {"open": "storm.open.heavy.0", "close":"storm.close.0"}, "hull_lost": 24, "hull_full": 100,
                          "cargo_cost": 4600, "landing": {"port": "singapore"}}
            if kind == "storm-aftermath":
                f["storm"].update(
                    ships=[
                        {"name":"Jade Wind","type":"junk","max":100,"hull0":100,"hull1":35,"lost":False},
                        {"name":"Silver Dawn","type":"clipper","max":160,"hull0":160,"hull1":0,"lost":True},
                        {"name":"Sea Lantern","type":"barque","max":200,"hull0":180,"hull1":150,"lost":False}
                    ],
                    cargo=[{"good":"tea","qty":20,"cost":4600}], guns_lost=2, cannons_lost=1)
                f["ships"] = [{"name":sh["name"], "type":sh["type"], "hull":sh["hull1"], "guns":0}
                              for sh in f["storm"]["ships"] if not sh["lost"]]
        elif kind == "news":
            f["port"] = s["players"][0]["port"] = "saigon"
            s["news"] = ["June 1860: Jade is scarce in Singapore and merchants are paying dearly. Everybody wants a bit of it!"] if elapsed >= 2 else []
        elif kind == "customs":
            f["port"] = s["players"][0]["port"] = "saigon"
            report = {"status":"declare", "turn":5, "port":"saigon", "officer":"officer_saigon",
                      "name":"Madame Céleste Durand", "title":"Directrice of the Saigon Customs House",
                      "rate":0.027, "base":0.02, "free":False, "home_free":False, "spot":None,
                      "lines":[{"good":"tea", "qty":20, "tax":124, "tax_more":137, "pull":1.0}],
                      "cx":{}, "result":None, "bond":True, "view":"bar",
                      "welcome":"Today I am in a good mood, mon capitaine. Tomorrow? Who knows. The rate in Saigon stands at 2.7% this month. Write your figures honestly, Captain, or write them bravely."}
            f["customs"] = copy.deepcopy(report)
            if elapsed >= 2:
                feed["events"] = [{"n":1, "pid":"p1", "turn":5, "type":"customs_open", "port":"saigon",
                                   "date":"June 1860", "focus":copy.deepcopy(f), "report":copy.deepcopy(report)}]
        elif kind in ("battle","pirates-run"):
            s["phase"] = "sea"
            f["battle"] = {"kind": "pirates", "orders":"run" if kind=="pirates-run" else "fight", "enemy": "Pirate junks", "left": 4, "n": 6, "round": 3,
                           "step": 2, "stage": "fight", "tell": "The enemy closes through the smoke.",
                           "beat": {"frames": [{"say": "That's how you kiss a junk goodbye.", "cap":"A broadside through the smoke", "moment": "broadside", "foe":"You make a charming target, Captain.", "foe_by":"agent", "foe_mood":"angry"}]}}
        elif kind == "legend":
            f["legend"] = {"id": 1, "chapter_id": "palace", "node": "start", "step": 1,
                           "title": "The Palace Beneath the Waves", "chapter": "A bargain below the tide",
                           "teller": "narrator", "scene": "legend", "beats": [{"who": "narrator", "text": "Some fortunes wait beneath the water, Captain."}]}
        elif kind in ("buy", "sell"):
            if elapsed >= 2:
                feed["events"] = [dict(copy.deepcopy(trade_events[kind]),n=1,turn=5,port="hongkong",pid="p1",date="June 1860")]
        elif kind in ("launch","commission"):
            if elapsed>=2:
                if kind == "launch":
                    f["ships"].append({"type":"clipper","name":"New Dawn","hull":engine.SHIPS["clipper"]["hull"],"guns":0})
                feed["events"]=[{"n":1,"pid":"p1","turn":5,"port":"hongkong","focus":copy.deepcopy(f),"type":"ship" if kind=="launch" else "contract_taken","ship":"clipper","commission":{"port":"singapore","kind":"delivery"},"text":"Preview: a new clipper joins the fleet." if kind=="launch" else "Preview: the Mayor's commission for Singapore is accepted."}]
        elif kind in ("bank-deposit","bank-withdraw","repair"):
            if elapsed >= 2:
                event={"n":1,"pid":"p1","turn":5,"port":"hongkong","focus":copy.deepcopy(f),"type":"repair" if kind=="repair" else "bank","text":"Preview: repairs completed." if kind=="repair" else "Preview: bank transfer recorded."}
                if kind!="repair":
                    event["bank"]=[1000,2000] if kind=="bank-deposit" else [2000,1000]
                feed["events"]=[event]
        elif kind == "trade":
            # The second poll produces a new event rather than replaying a pre-existing receipt on load.
            feed["events"] = [{"n": 1 if elapsed < 2 else 2, "turn": 5,
                               "at": int(time.time() * 1000), "type": "protect", "pid": "p1",
                               "port": "hongkong", "text": "Protection secured. Li Yue's fleets will honour the token.",
                               "cash": [96600, 84600]}]
        if args.audio_test:
            clip = {"u":"/preview-tone.wav", "c":"narrator"}
            for event in feed["events"]:
                event["clips"] = [clip]
                if event.get("narration"):
                    event["narration"]["clip"] = clip
                if event.get("bridge"):
                    event["bridge"]["clip"] = clip
            if f.get("legend"):
                feed["voice"]["legend"] = [clip]
        return feed

    journey_game, journey_events = journey_sample()
    trade_events = {}
    trade_game = engine.Game(seed=42)
    trade_game.join("Anthony", "")
    trade_game.admin("start", {})
    trade_game.s["players"]["p1"].update(cash=100000,port="hongkong")
    trade_rows = []
    trade_game.on_event = lambda event: trade_rows.append(copy.deepcopy(event))
    for action in ("buy","sell"):
        trade_game.act("p1",{"type":action,"good":"tea","qty":20},present=["p1"])
        event = next(e for e in reversed(trade_rows) if e["type"] == action and e["cat"] != "dice")
        trade_events[action] = {k:copy.deepcopy(event[k]) for k in ("type","good","qty","total","cash","bank","debt") if k in event}
        trade_events[action]["text"] = event.get("result") or event["msg"]
    from tools.preview_battle_results import simulate
    fight_sample = simulate(config.defaults(), 7)["result"]
    clients = {}

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(ROOT / "web"), **kw)

        def send(self, data, mime="application/json"):
            raw = json.dumps(data).encode() if isinstance(data, dict) else data.encode() if isinstance(data, str) else data
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            parsed = urlparse(self.path)
            path = unquote(parsed.path)
            if path == "/preview-tone.wav":
                return self.send(tone.getvalue(), "audio/wav")
            if path == "/preview":
                return self.send('''<!doctype html><html lang="en"><meta charset="utf-8"><title>Table Preview Theatre</title>
                <style>body{margin:0;background:#15100c;color:#f1e3c5;font:18px Georgia}header{padding:18px 26px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}strong{color:#e8cf91}a{color:#f1e3c5;border:1px solid #c9a34e;padding:9px 16px;text-decoration:none}iframe{display:block;border:0;width:100%;height:calc(100vh - 125px)}p{margin:0 26px 15px;color:#c8b798}</style>
                <header><strong>Table Preview Theatre</strong><a href="/routes" target="_top">Sea routes</a><a href="/table?scene=arrival" target="stage">Arrival</a><a href="/table?scene=journey" target="stage">Full voyage</a><a href="/table?scene=rough-voyage" target="stage">Rough seas</a><a href="/table?scene=buy" target="stage">Purchase</a><a href="/table?scene=sell" target="stage">Sale</a><a href="/table?scene=storm" target="stage">Storm</a><a href="/table?scene=battle" target="stage">Battle</a><a href="/table?scene=battle-result" target="stage">Battle ending</a><a href="/table?scene=customs" target="stage">Port Authority</a><a href="/table?scene=legend" target="stage">Legend</a><a href="/table?scene=host" target="stage">Madame Anahit</a></header>
                <p><a href="/table?scene=news" target="stage">Waterfront News</a> · Disposable sample game · Use Skip to step through, or Linger to study a scene.</p><iframe title="Table story preview" name="stage" src="/table?scene=journey"></iframe></html>''', "text/html; charset=utf-8")
            if path == "/routes":
                from html import escape
                def options(selected):
                    return "".join('<option value="{}"{}>{}</option>'.format(escape(k), ' selected' if k == selected else '', escape(v["name"])) for k,v in engine.PORTS.items())
                return self.send('''<!doctype html><html lang="en"><meta charset="utf-8"><title>Table Sea Route Theatre</title>
                <style>body{margin:0;background:#15100c;color:#f1e3c5;font:18px Georgia}form{padding:18px 26px;display:flex;gap:18px;align-items:center;flex-wrap:wrap}a{color:#e8cf91}select,button{font:inherit;padding:8px 14px;background:#2a2116;color:#f1e3c5;border:1px solid #c9a34e}iframe{display:block;border:0;width:100%;height:calc(100vh - 120px)}p{margin:0 26px 15px;color:#c8b798}</style>
                <form action="/table" target="stage"><a href="/preview">Story theatre</a><input type="hidden" name="scene" value="route">
                <label>From <select name="from">''' + options("calcutta") + '''</select></label><label>To <select name="to">''' + options("hongkong") + '''</select></label><button>Preview voyage</button></form>
                <p>Disposable fixtures. Use Linger to hold the route after landfall; Pause freezes its movement.</p><iframe title="Sea route preview" name="stage" src="/table?scene=route&from=calcutta&to=hongkong"></iframe></html>''', "text/html; charset=utf-8")
            if path in ("/", "/table"):
                html = (ROOT / "web/table.html").read_text(encoding="utf-8")
                script = '''<script>
                const realFetch=window.fetch.bind(window);
                const previewQuery=new URLSearchParams(location.search);
                const previewKey="tablePreviewClient:"+location.search;
                const newPreviewClient=()=>Math.random().toString(36).slice(2);
                const newsPreview=previewQuery.get("scene")==="news";
                const replay=newsPreview || ["battle-sequence","lord-sequence","squall-sequence","typhoon-sequence","escape-sequence","hongkong-visit","singapore-visit","recorded"].includes(previewQuery.get("scene"));
                const previewClient=replay ? newPreviewClient() : (sessionStorage[previewKey] ||= newPreviewClient());
                window.fetch=(u,o)=>{
                    const url=new URL(u,location.href);
                    if(url.pathname==="/api/table"){
                        url.searchParams.set("client",previewClient);
                        for(const [key,value] of previewQuery) url.searchParams.set(key,value);
                    }
                    return realFetch(url,o);
                };
                if(newsPreview){
                    const stage=document.getElementById("app");
                    const linger=document.getElementById("hv-linger");
                    const holdNews=new MutationObserver(()=>{
                        if(stage.dataset.scene!=="news") return;
                        holdNews.disconnect();
                        if(linger.getAttribute("aria-pressed")!=="true") linger.click();
                    });
                    holdNews.observe(stage,{attributes:true,attributeFilter:["data-scene"]});
                }
                </script>'''
                if args.audio_test:
                    script += '''<script>
                    const NativeAudio=window.Audio;
                    window.Audio=function(...args){
                        const player=new NativeAudio(...args);
                        player.hidden=true;
                        player.dataset.previewAudio="true";
                        document.body.append(player);
                        return player;
                    };
                    window.Audio.prototype=NativeAudio.prototype;
                    </script>'''
                return self.send(html.replace('<script src="/common.js', script + '<script src="/common.js'), "text/html; charset=utf-8")
            if path == "/api/info":
                return self.send(info)
            if path == "/api/table":
                query = parse_qs(parsed.query)
                now = time.monotonic()
                elapsed = now - clients.setdefault(query.get("client", [""])[0], now)
                kind = query.get("scene", ["host"])[0]
                if kind == "recorded":
                    if recording is None:
                        return self.send_error(404, "Start the preview with --recording")
                    game_id = "preview-recorded-" + query.get("client", [""])[0]
                    start = numbers[0] - 1
                    latest = numbers[-1] if elapsed >= 3 else start
                    raw = query.get("after", [""])[0]
                    after = max(start, min(int(raw), latest)) if raw.isdecimal() and query.get("game", [""])[0] == game_id else start
                    delivery = {"from":after, "through":latest, "latest":latest, "more":False, "gap":False}
                    return self.send(dict(recording, game_id=game_id, delivery=delivery,
                                          events=[row for row in rows if after < row["n"] <= latest]))
                if kind in ("delivery", "catch-up"):
                    feed = copy.deepcopy(base)
                    feed["game_id"] = "preview-" + kind
                    feed["focus"]["customs"] = None
                    feed["focus"]["jail"] = None
                    latest = (2 if kind == "delivery" else 24) if elapsed >= 4 else 0
                    raw = query.get("after", [""])[0]
                    after = int(raw) if raw.isdecimal() and query.get("game", [""])[0] == feed["game_id"] else latest
                    if kind == "delivery" and 7 <= elapsed < 16:
                        self.send_error(503, "Preview disconnect")
                        return
                    through = min(latest, after + 4)
                    feed["events"] = []
                    for n in range(after + 1, through + 1):
                        event = copy.deepcopy(journey_events[0 if n % 2 else 1])
                        event["n"] = n
                        if n % 2:
                            event["visit"] = {"buy":{"tea":20}, "sell":{"silk":10}, "cash":[100000,84600],
                                              "bank":[200000,200000], "debt":[0,0], "counts":{"repair":1}, "dues":300}
                        feed["events"].append(event)
                    feed["delivery"] = {"from":after, "through":through, "latest":latest, "more":through<latest, "gap":False}
                    return self.send(feed)
                return self.send(fixture(query.get("scene", ["host"])[0], elapsed, query.get("from",["hongkong"])[0], query.get("to",["singapore"])[0]))
            if path == "/api/captains":
                return self.send({"ok": True, "captains": []})
            if path in ("/theme.css", "/fonts.css"):
                raw, mime = remote(path)
                return self.send(raw, mime)
            target = (ROOT / "web" / path.lstrip("/")).resolve()
            if not target.is_relative_to(ROOT / "web"):
                return self.send_error(404)
            if target.is_file():
                return super().do_GET()
            if path.startswith(("/media/", "/uploads/", "/fonts/")):
                try:
                    raw, mime = remote(path)
                    return self.send(raw, mime)
                except Exception as exc:
                    print("Preview asset failed: {}: {}".format(path, exc), flush=True)
            self.send_error(404)

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            self.rfile.read(min(size, 65536))
            self.send({"ok": True, "granted": True, "table_channels": []})

    print("Table preview: http://{}:{}/preview (disposable story theatre)".format(args.bind, args.port), flush=True)
    ThreadingHTTPServer((args.bind, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
