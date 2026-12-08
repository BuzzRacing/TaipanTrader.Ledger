"""Aggregate real-world activity from the game journals and dialogue history."""

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from functools import lru_cache
import os
import threading
import time

import journal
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
_lock = threading.Lock()


def _day():
    return {"a": 0, "s": 0, "t": 0, "shown": 0, "heard": 0, "r": 0, "h": [0] * 24,
            "c": [0] * len(CATEGORIES), "d": [0] * 4, "gaps": Counter()}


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
    for row in journal._iter(gid):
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
            seats[pid].append((stamp, local))
        else:
            day["r"] += 1
    for actions in seats.values():
        _seat_activity(days, actions)
    return dict(days), bool(seats)


def _merge(total, part):
    for key in TOTAL_FIELDS:
        total[key] += part[key]
    for key in ARRAY_FIELDS:
        total[key] = [left + right for left, right in zip(total[key], part[key])]
    total["gaps"].update(part["gaps"])


def _collect(private_game):
    days = defaultdict(_day)
    journals = games = 0
    for meta in journal.games():
        gid = meta["id"]
        if gid == private_game:
            continue
        path = journal.events_path(gid)
        try:
            info = os.stat(path)
        except FileNotFoundError:
            continue
        recorded, has_actions = _journal_days(gid, path, (info.st_mtime_ns, info.st_size))
        journals += 1
        games += has_actions
        for day, partial in recorded.items():
            _merge(days[day], partial)

    voice_since = None
    for stamp, _key, heard, gid, *_ in usage.history():
        if (private_game and gid == private_game) or heard not in (0, 1):
            continue
        local = _local_time(stamp)
        if local is not None:
            day = local.date()
            days[day]["heard" if heard else "shown"] += 1
            voice_since = day if voice_since is None else min(day, voice_since)

    first = min(days, default=None)
    last = max(date.today(), max(days)) if days else None
    rows = []
    if first is not None:
        for offset in range((last - first).days + 1):
            day = first + timedelta(days=offset)
            row = days[day]
            rows.append(dict(row, date=day.isoformat(), t=round(row["t"] / 1000)))
    return {"ok": True, "days": rows, "categories": list(CATEGORIES), "journalCount": journals, "games": games,
            "voiceSince": voice_since.isoformat() if voice_since is not None else None,
            "privateGame": bool(private_game)}


@lru_cache(maxsize=3)
def _cached_report(_folder, _history, _current_game, private_game, _window):
    return _collect(private_game)


def report(current_game, private_game=None):
    """Return only aggregate calendar-day figures. Keep repeated dashboard loads off the journal disk."""
    with _lock:
        return _cached_report(journal.GAMES, usage.history_file(), current_game, private_game, int(time.monotonic() // 30))
