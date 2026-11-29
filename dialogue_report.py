"""The data behind Admin > Voices > Dialogue Results (web/dialogue-report.js): every dialogue line with what it
is and what it has done, the dated history of deliveries and plays, the paid recordings, and the ports.

Lines, captains, games, months and ports are sent once and referred to by number, and history is rolled up by
hour, so a long campaign stays a small page. All filtering and charting happens in the browser."""
import time

import banks
import table_chatter
import usage

# Banks that are interface labels (month names, weather words, estate stages): they pass through the same
# wording table and are redrawn all day, but nobody says them, so they would drown the dialogue.
LABELS = frozenset({"mon", "wx", "estate.stage"})


def _number(table, value):
    """The position of a value in a list kept as {value: position}."""
    return table.setdefault(value, len(table))


def build(cfg, lang=None):
    data = banks.view(cfg, lang, stats=True)
    if data["usage"] is None:
        return {"ok": False, "error": "Line statistics are not running. Restart the game server."}
    lines, at = [], {}
    for b in data["banks"]:
        if b["id"] in LABELS:
            continue
        for x in b["lines"]:
            use = x.get("use") or {}
            rec = use.get("rec")
            at[x["key"]] = len(lines)
            lines.append({
                "k": x["key"], "b": b["id"], "o": b["owner_name"], "s": b["surface"], "g": b["group"],
                "sp": b["kind"] == "spoken", "t": x["spicy"], "n": x["chars"], "tw": x["twin"], "fl": x["flags"],
                "re": x["retired"], "ed": "added" if x["added"] else "edited" if x["edited"] else "",
                "mark": use.get("mark", ""), "note": use.get("note", ""), "mark_old": bool(use.get("mark_old")),
                "rec": {"n": rec["n"], "chars": rec["chars"], "last": rec["last"]} if rec else None})

    games, months, captains, ports = {"": 0}, {"": 0}, {"": 0}, {"": 0}
    rolled = {}
    for when, key, heard, game, month, captain, port in usage.history():
        i = at.get(key)
        if i is None:
            continue
        day = time.strftime("%Y-%m-%d", time.localtime(when))
        slot = (day, time.localtime(when).tm_hour, i, _number(games, game), _number(months, month),
                _number(captains, captain), _number(ports, port))
        row = rolled.setdefault(slot, [0, 0])
        row[1 if heard else 0] += 1

    recordings = []
    for when, voice, chars, key in usage.recording_rows():
        if len(when) >= 13 and when[11:13].isdigit():
            recordings.append([when[:10], int(when[11:13]), voice, chars, at.get(key, -1)])

    chart = []
    for pid, p in (cfg.get("ports") or {}).items():
        if isinstance(p.get("lon"), (int, float)) and isinstance(p.get("lat"), (int, float)):
            officer = (cfg.get("characters") or {}).get(p.get("officer") or "") or {}
            chart.append({"id": pid, "name": p.get("name") or pid, "lon": p["lon"], "lat": p["lat"],
                          "officer": officer.get("name", "")})

    rule = table_chatter.rules((cfg.get("voice") or {}).get("table_routine"))
    routine = [{"beat": beat, "bank": bank, "chance": rule[beat]["chance"], "gap": rule[beat]["gap"]}
               for beat, bank in table_chatter.BANKS]

    return {"ok": True, "since": data["usage"], "lines": lines, "routine": routine,
            "events": [list(k) + v for k, v in sorted(rolled.items())],
            "games": list(games), "months": list(months), "captains": list(captains), "ports": list(ports),
            "chart": chart, "recordings": recordings,
            "surfaces": [{"id": s["id"], "name": s["name"]} for s in data["surfaces"]]}
