"""Aggregate real-world activity from the game journals and dialogue history."""

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from functools import lru_cache
import os
import threading
import time

import cast
import harbor_activity_text
import journal
import strings
import usage


CATEGORIES = {
    "Market": ("buy", "sell", "buy_lot", "counter", "depot"),
    "Customs": ("customs_done", "customs_declare", "customs_buyback"),
    "Voyage": ("sail", "sea", "storm_ack"),
    "Fleet": ("buy_gun", "sell_gun", "buy_cannon", "sell_cannon", "fill_cannons", "buy_ship", "sell_ship",
              "repair", "recall", "lay_up"),
    "Accounts": ("bank", "shares", "loan", "gift", "estate", "protection", "warehouse"),
    "Other": (),
}
ACTION_CATEGORY = {action: index for index, actions in enumerate(CATEGORIES.values()) for action in actions}
IDLE_MS = 5 * 60 * 1000
SESSION_BANDS_MS = (5 * 60 * 1000, 15 * 60 * 1000, 30 * 60 * 1000)
TOTAL_FIELDS = ("a", "s", "t", "shown", "heard", "r")
ARRAY_FIELDS = ("h", "c", "d")
COUNTER_FIELDS = ("gaps", "at", "rt")
VOYAGE_MIN_ACTIONS = 20
VOYAGE_MIN_ACTIVE_S = 300
_lock = threading.Lock()


def _day():
    return {"a": 0, "s": 0, "t": 0, "shown": 0, "heard": 0, "r": 0, "h": [0] * 24,
            "c": [0] * len(CATEGORIES), "d": [0] * 4, "gaps": Counter(), "at": Counter(), "rt": Counter(),
            "sl": [], "sp": {}}


def _local_time(stamp):
    if not isinstance(stamp, (int, float)) or stamp <= 0:
        return None
    try:
        return datetime.fromtimestamp(stamp)
    except (OverflowError, OSError, ValueError):
        return None


def _session(days, first, last):
    day = days[first[1].date()]
    day["s"] += 1
    day["d"][sum(last[0] - first[0] >= bound for bound in SESSION_BANDS_MS)] += 1
    day["sl"].append(round((last[0] - first[0]) / 1000))


def _seat_activity(days, actions):
    actions.sort(key=lambda action: action[0])
    first = last = actions[0]
    for current in actions[1:]:
        gap = current[0] - last[0]
        if gap >= IDLE_MS:
            _session(days, first, last)
            first = current
        else:
            previous_day, next_day = last[1].date(), current[1].date()
            days[previous_day]["gaps"][round(gap / 1000)] += 1
            if previous_day == next_day:
                days[previous_day]["t"] += gap
            else:
                midnight = datetime.combine(next_day, datetime.min.time())
                day_break = round(midnight.timestamp() * 1000)
                days[previous_day]["t"] += day_break - last[0]
                days[next_day]["t"] += current[0] - day_break
        last = current
    _session(days, first, last)


@lru_cache(maxsize=96)
def _journal_days(gid, _path, _revision):
    days, seats = defaultdict(_day), defaultdict(list)
    months, finished = 0, False
    for row in journal._iter(gid):
        turn = row.get("turn")
        if isinstance(turn, int) and not isinstance(turn, bool):
            months = max(months, turn)
        finished = finished or row.get("type") == "game_over"
        pid = row.get("pid")
        accepted = row.get("do") == "act"
        refused = row.get("cat") == "rejected" and row.get("a")
        if not pid or not (accepted or refused):
            continue
        stamp = row.get("t")
        local = _local_time(stamp / 1000) if isinstance(stamp, (int, float)) else None
        if local is None:
            continue
        day = days[local.date()]
        if accepted:
            day["a"] += 1
            day["h"][local.hour] += 1
            day["c"][ACTION_CATEGORY.get(row.get("type"), len(CATEGORIES) - 1)] += 1
            day["at"][str(row.get("type") or "unknown")] += 1
            seats[pid].append((stamp, local))
        else:
            day["r"] += 1
            day["rt"][str(row.get("type") or "unknown")] += 1
    for actions in seats.values():
        _seat_activity(days, actions)
    if not seats:
        return dict(days), None
    played = [day for day in sorted(days) if days[day]["a"]]
    voyage = {"start": played[0].isoformat(), "end": played[-1].isoformat(),
              "active": round(sum(day["t"] for day in days.values()) / 1000),
              "actions": sum(day["a"] for day in days.values()), "months": months, "seats": len(seats),
              "finished": finished}
    return dict(days), voyage


def _merge(total, part):
    for key in TOTAL_FIELDS:
        total[key] += part[key]
    for key in ARRAY_FIELDS:
        total[key] = [left + right for left, right in zip(total[key], part[key])]
    for key in COUNTER_FIELDS:
        total[key].update(part[key])
    total["sl"].extend(part["sl"])


def _speaker(cfg, key):
    if cfg is None:
        return ""
    try:
        return cast.speaker_for(cfg, key)
    except (KeyError, TypeError):
        return ""


def _say(family):
    wording = strings.FAMILY if family else strings.EN
    return {chapter: {mood: wording["ha.say.{}.{}".format(chapter, mood)] for mood in ("busy", "quiet", "none")}
            for chapter in harbor_activity_text.HOSTS}


def _collect(current_game, private_game, cfg, family):
    days = defaultdict(_day)
    journals = games = trials = 0
    voyages = []
    for meta in journal.games():
        gid = meta["id"]
        if gid == private_game:
            continue
        path = journal.events_path(gid)
        try:
            info = os.stat(path)
        except FileNotFoundError:
            continue
        recorded, voyage = _journal_days(gid, path, (info.st_mtime_ns, info.st_size))
        journals += 1
        games += voyage is not None
        if voyage is not None and (voyage["finished"] or gid != current_game):
            if voyage["actions"] >= VOYAGE_MIN_ACTIONS and voyage["active"] >= VOYAGE_MIN_ACTIVE_S:
                voyages.append(voyage)
            else:
                trials += 1
        for day, partial in recorded.items():
            _merge(days[day], partial)

    voice_since = None
    names = {}
    for stamp, key, heard, gid, *_ in usage.history():
        if (private_game and gid == private_game) or heard not in (0, 1):
            continue
        local = _local_time(stamp)
        if local is not None:
            day = local.date()
            days[day]["heard" if heard else "shown"] += 1
            who = _speaker(cfg, key)
            days[day]["sp"].setdefault(who, [0, 0])[heard] += 1
            if who and who not in names:
                names[who] = (cast.character(cfg, who) or {}).get("name") or who
            voice_since = day if voice_since is None else min(day, voice_since)

    first = min(days, default=None)
    last = max(date.today(), max(days)) if days else None
    rows = []
    if first is not None:
        for offset in range((last - first).days + 1):
            day = first + timedelta(days=offset)
            row = days[day]
            rows.append(dict(row, date=day.isoformat(), t=round(row["t"] / 1000)))
    return {"ok": True, "days": rows, "categories": list(CATEGORIES),
            "actionAreas": {name: list(actions) for name, actions in CATEGORIES.items()},
            "journalCount": journals, "games": games, "castNames": names,
            "say": _say(family), "hosts": dict(harbor_activity_text.HOSTS),
            "voyages": sorted(voyages, key=lambda voyage: (voyage["end"], voyage["start"]), reverse=True),
            "trials": trials,
            "voiceSince": voice_since.isoformat() if voice_since is not None else None,
            "privateGame": bool(private_game)}


_cfg = None


@lru_cache(maxsize=4)
def _cached_report(_folder, _history, current_game, private_game, _window, _cfg_id, family):
    return _collect(current_game, private_game, _cfg, family)


def report(current_game, private_game=None, cfg=None, family=False):
    """Return only aggregate figures, by calendar day and by voyage. Keep repeated loads off the journal disk."""
    global _cfg
    with _lock:
        _cfg = cfg
        return _cached_report(journal.GAMES, usage.history_file(), current_game, private_game,
                              int(time.monotonic() // 30), id(cfg), bool(family))
