"""Aggregate real-world activity from the game journals and dialogue history."""

from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from functools import lru_cache
import os
import threading
import time

import cast
import harbor_activity_text
import harbor_voices
import journal
import media
import picture_use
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
COUNTER_FIELDS = ("gaps", "at", "rt", "nx")
HOUR_TOTALS = ("a", "r", "t", "shown", "heard")
VOYAGE_MIN_ACTIONS = 20
VOYAGE_MIN_ACTIVE_S = 300
_lock = threading.Lock()


def _day():
    return {"a": 0, "s": 0, "t": 0, "shown": 0, "heard": 0, "r": 0, "h": [0] * 24,
            "c": [0] * len(CATEGORIES), "d": [0] * 4, "gaps": Counter(), "at": Counter(), "rt": Counter(), "nx": Counter(),
            "sl": [], "ss": [], "sp": {}, "ln": {}, "mv": {}, "hx": defaultdict(_hour)}


def _hour():
    return {"a": 0, "r": 0, "t": 0, "c": [0] * len(CATEGORIES), "at": Counter(), "rt": Counter(), "nx": Counter(),
            "shown": 0, "heard": 0, "sp": {}, "mv": {}}


def _hour_row(bucket):
    """One hour as sent to the page: t in seconds, and keys with nothing in them left out."""
    row = dict(bucket, t=round(bucket["t"] / 1000))
    return {key: value for key, value in row.items() if (any(value) if isinstance(value, list) else value)}


def _local_time(stamp):
    if not isinstance(stamp, (int, float)) or stamp <= 0:
        return None
    try:
        return datetime.fromtimestamp(stamp)
    except (OverflowError, OSError, ValueError):
        return None


def _session(days, first, last, count, gid):
    day = days[first[1].date()]
    day["s"] += 1
    day["d"][sum(last[0] - first[0] >= bound for bound in SESSION_BANDS_MS)] += 1
    length = round((last[0] - first[0]) / 1000)
    day["sl"].append(length)
    start = first[1]
    months = [first[2], last[2]] if first[2] is not None and last[2] is not None else None
    # One sitting for the day's drill-down: b seconds after local midnight, l length, a actions, m game months.
    day["ss"].append({"b": start.hour * 3600 + start.minute * 60 + start.second, "l": length, "a": count,
                      "m": months, "g": gid})


def _add_time(days, start, end):
    """Active time from start to end (ms), split at every hour boundary it crosses, midnight among them."""
    while start < end:
        local = datetime.fromtimestamp(start / 1000)
        edge = round((local.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)).timestamp() * 1000)
        part = min(end, edge) - start
        day = days[local.date()]
        day["t"] += part
        day["hx"][local.hour]["t"] += part
        start += part


def _seat_activity(days, actions, gid):
    actions.sort(key=lambda action: action[0])
    first = last = actions[0]
    count = 1
    for current in actions[1:]:
        gap = current[0] - last[0]
        if gap >= IDLE_MS:
            _session(days, first, last, count, gid)
            first = current
            count = 0
        else:
            days[last[1].date()]["gaps"][round(gap / 1000)] += 1
            _add_time(days, last[0], current[0])
        last = current
        count += 1
    _session(days, first, last, count, gid)


# What a voyage went through, counted from its journal: (cat, type) -> the voyage's figure.
STORY = {("battle", "battle"): "fights", ("battle", "won"): "won", ("voyage", "ship_lost"): "lost",
         ("voyage", "storm_damage"): "storms", ("customs", "caught_fine"): "caught",
         ("players", "promotion"): "promotions", ("legend", "told"): "legends"}
TYPICAL = 3                 # voyages nearest the median net worth compared beside the latest, best and worst


def _leader(firms):
    """(net worth, ships, rank) of the richest house in a snapshot or final standing, or None. No names."""
    best = None
    for firm in firms if isinstance(firms, list) else ():
        worth = firm.get("worth") if isinstance(firm, dict) else None
        if isinstance(worth, (int, float)) and not isinstance(worth, bool) and (best is None or worth > best[0]):
            ships = firm.get("ships")
            best = (round(worth), len(ships) if isinstance(ships, list) else 0, str(firm.get("rank") or ""))
    return best


def _curve(snapshots, moves):
    """The leading house month by month: m game month, w net worth, s ships, p seconds of play so far (the
    table's moves with gaps of five idle minutes or more left out)."""
    moves.sort()
    played, total = [], 0
    for index, stamp in enumerate(moves):
        gap = stamp - moves[index - 1] if index else 0
        total += gap if gap < IDLE_MS else 0
        played.append(total)
    curve = {"m": [], "w": [], "s": [], "p": []}
    for month in sorted(snapshots):
        stamp, (worth, ships, _rank) = snapshots[month]
        upto = bisect_right(moves, stamp)
        curve["m"].append(month)
        curve["w"].append(worth)
        curve["s"].append(ships)
        curve["p"].append(round(played[upto - 1] / 1000) if upto else 0)
    return curve


@lru_cache(maxsize=96)
def _journal_days(gid, _path, _revision):
    days, seats = defaultdict(_day), defaultdict(list)
    last = {}
    months, finished = 0, False
    story, snapshots, moves, final = Counter(), {}, [], None
    for row in journal._iter(gid):
        turn = row.get("turn")
        closed = finished
        if isinstance(turn, int) and not isinstance(turn, bool) and not closed:
            months = max(months, turn)
        finished = finished or row.get("type") == "game_over"
        stamp = row.get("t")
        if row.get("type") == "game_over":
            final = _leader(row.get("standings")) or final
        elif row.get("type") == "turn_begin" and row.get("cat") == "snapshot" and not closed:
            leading = _leader(row.get("firms"))
            if leading and isinstance(turn, int) and not isinstance(turn, bool) and isinstance(stamp, (int, float)):
                snapshots[turn] = (stamp, leading)
        figure = STORY.get((row.get("cat"), row.get("type")))
        if figure:
            story[figure] += 1
        pid = row.get("pid")
        accepted = row.get("do") == "act"
        refused = row.get("cat") == "rejected" and row.get("a")
        if not pid or not (accepted or refused):
            continue
        local = _local_time(stamp / 1000) if isinstance(stamp, (int, float)) else None
        if local is None:
            continue
        day = days[local.date()]
        hour = day["hx"][local.hour]
        kind = str(row.get("type") or "unknown")
        if accepted:
            area = ACTION_CATEGORY.get(row.get("type"), len(CATEGORIES) - 1)
            day["a"] += 1
            hour["a"] += 1
            day["h"][local.hour] += 1
            day["c"][area] += 1
            hour["c"][area] += 1
            day["at"][kind] += 1
            hour["at"][kind] += 1
            # What a captain did next, within one sitting: "buy>sail", filed under the later move.
            before = last.get(pid)
            if before is not None and 0 <= stamp - before[0] < IDLE_MS:
                pair = "{}>{}".format(before[1], kind)
                day["nx"][pair] += 1
                hour["nx"][pair] += 1
            last[pid] = (stamp, kind)
            seats[pid].append((stamp, local, turn if isinstance(turn, int) and not isinstance(turn, bool) else None))
            if not closed:
                moves.append(stamp)
        else:
            story["refused"] += 1
            day["r"] += 1
            hour["r"] += 1
            day["rt"][kind] += 1
            hour["rt"][kind] += 1
    for actions in seats.values():
        _seat_activity(days, actions, gid)
    if not seats:
        return dict(days), None
    played = [day for day in sorted(days) if days[day]["a"]]
    voyage = {"start": played[0].isoformat(), "end": played[-1].isoformat(),
              "active": round(sum(day["t"] for day in days.values()) / 1000),
              "actions": sum(day["a"] for day in days.values()), "months": months, "seats": len(seats),
              "finished": finished}
    last = final or (snapshots[max(snapshots)][1] if snapshots else None)
    voyage.update(worth=last[0] if last else None, rank=last[2] if last else "", refused=story["refused"],
                  curve=_curve(snapshots, moves), **{figure: story[figure] for figure in STORY.values()})
    voyage["spark"] = _spark(voyage["curve"]["w"])
    return dict(days), voyage


def _spark(values, points=24):
    """At most `points` of a voyage's net worth, evenly spaced and always ending on the last: the small line
    every voyage keeps after the compared ones alone keep their whole curve."""
    if len(values) <= points:
        return list(values)
    return [values[round(index * (len(values) - 1) / (points - 1))] for index in range(points)]


def _pick_compared(voyages):
    """Mark, within each campaign length, the voyages compared month by month: the latest, the best and worst
    final net worth, and the few nearest the median. Finished voyages are ranked when there are any, so a voyage
    stopped in its second month is not the worst. Only marked voyages keep their curve. Voyages come newest first."""
    groups = {}
    for voyage in voyages:
        if voyage["years"] is None:
            voyage.pop("curve", None)
        else:
            groups.setdefault(voyage["years"], []).append(voyage)
    for group in groups.values():
        picks = {id(group[0]): ["latest"]}
        valued = [voyage for voyage in group if voyage["worth"] is not None]
        ranked = sorted([voyage for voyage in valued if voyage["finished"]] or valued, key=lambda voyage: voyage["worth"])
        if ranked:
            picks.setdefault(id(ranked[-1]), []).append("best")
        if len(ranked) > 1:
            picks.setdefault(id(ranked[0]), []).append("worst")
        middle = ranked[len(ranked) // 2]["worth"] if ranked else 0
        rest = sorted((voyage for voyage in ranked if id(voyage) not in picks), key=lambda voyage: abs(voyage["worth"] - middle))
        for voyage in rest[:TYPICAL]:
            picks[id(voyage)] = ["typical"]
        for voyage in group:
            if id(voyage) in picks:
                voyage["picks"] = picks[id(voyage)]
            else:
                voyage.pop("curve", None)


def _merge(total, part, voyage_key):
    total["ss"].extend(dict({k: v for k, v in sitting.items() if k != "g"}, v=voyage_key) for sitting in part["ss"])
    for key in TOTAL_FIELDS:
        total[key] += part[key]
    for key in ARRAY_FIELDS:
        total[key] = [left + right for left, right in zip(total[key], part[key])]
    for key in COUNTER_FIELDS:
        total[key].update(part[key])
    total["sl"].extend(part["sl"])
    for hour, bucket in part["hx"].items():
        into = total["hx"][hour]
        for key in HOUR_TOTALS:
            into[key] += bucket[key]
        into["c"] = [left + right for left, right in zip(into["c"], bucket["c"])]
        into["at"].update(bucket["at"])
        into["rt"].update(bucket["rt"])
        into["nx"].update(bucket["nx"])
        for who, (shown, heard) in bucket["sp"].items():
            pair = into["sp"].setdefault(who, [0, 0])
            pair[0] += shown
            pair[1] += heard
        for item, count in bucket["mv"].items():
            into["mv"][item] = into["mv"].get(item, 0) + count


def _speaker(cfg, key):
    if cfg is None:
        return ""
    try:
        return cast.speaker_for(cfg, key)
    except (KeyError, TypeError):
        return ""


def _say(family):
    wording = strings.FAMILY if family else strings.EN
    return {chapter: {mood: wording["ha.say.{}.{}".format(chapter, mood)]
                      for mood in ("busy", "quiet", "none") + harbor_activity_text.MOODS.get(chapter, ())}
            for chapter in harbor_activity_text.HOSTS}


def _pins(family):
    """The tide host's line for each story pin on the Activity over time chart, by kind."""
    wording = strings.FAMILY if family else strings.EN
    return {kind: wording["ha.pin." + kind] for kind in harbor_activity_text.PINS}


def _say_lead(family):
    """Lau's line for What gets used when one area leads, by area name."""
    wording = strings.FAMILY if family else strings.EN
    return {area: wording["ha.say.used.lead.{}".format(area.lower())] for area in CATEGORIES}


# Left out of Most viewed: icons, page backgrounds and working sheets are not the game's pictures, and a captain's
# own portrait and house crest are filed under their ids, which never leave the server from here.
NOT_COUNTED = ("brand", "reference", "other", "captain", "house")
HOURS = {str(hour) for hour in range(24)}


def _file_bytes(url):
    """The size on disk of a library file, or 0 when it is missing."""
    path = media.path_for(url)
    try:
        return os.path.getsize(path) if path else 0
    except OSError:
        return 0


def _views(cfg, family, hidden_from):
    """Pictures and clips fetched from the server (picture_use.py), by Media Library item: what each one is,
    its count on record, its counts by day and by hour, and when the counting, the daily and the hourly counting
    began. Files outside the library, page furniture and captains' own portraits are left out, and NSFW items too
    when the table or the asking screen is family-friendly."""
    if cfg is None:
        return {}, {}, {}, None, None, {}, None, {}
    # hidden_from: the day a multiplayer voyage still in progress began. What its screens fetched would show where
    # its captains are, so those days come off every count until it closes.
    counted = picture_use.daily()
    items = media.load(cfg)["items"]
    clean = family or media.family(cfg)
    urls = {it["id"]: it["url"] for it in items}
    known = {it["url"]: it for it in items
             if it["kind"] not in NOT_COUNTED and not (clean and it.get("nsfw"))}
    library, total = {}, {}
    for url, count in counted["files"].items():
        it = known.get(url)
        if it is None or count <= 0:
            continue
        entry = {"u": url, "t": it["type"], "title": it.get("title") or "", "kind": it["kind"], "subject": it["subject"],
                 "b": _file_bytes(url)}
        poster = known.get(urls.get(it.get("from_item")))
        if it["type"] == "video" and poster is not None:
            entry["po"] = poster["url"]
        library[it["id"]] = entry
        total[it["id"]] = count
    by_day = {}
    for stamp, fetched in counted["days"].items():
        try:
            day = date.fromisoformat(stamp)
        except ValueError:
            continue
        seen = {known[url]["id"]: count for url, count in fetched.items() if url in known and known[url]["id"] in library}
        if hidden_from is not None and day >= hidden_from:
            for item, count in seen.items():
                total[item] -= count
        elif seen:
            by_day[day] = seen
    by_hour = {}
    for stamp, hours in counted["hours"].items():
        try:
            day = date.fromisoformat(stamp)
        except ValueError:
            continue
        if hidden_from is not None and day >= hidden_from:
            continue
        for hour, fetched in hours.items():
            if hour not in HOURS:
                continue
            seen = {known[url]["id"]: count for url, count in fetched.items() if url in known and known[url]["id"] in library}
            if seen:
                by_hour.setdefault(day, {})[hour] = seen
    for item in [item for item, count in total.items() if count <= 0]:
        del total[item], library[item]
    since = date.fromtimestamp(counted["since"]) if counted["since"] else None
    # Every game picture and clip in the library, shown or not: how many and how much disk they take, by type.
    disk = {}
    for url, it in known.items():
        files, size = disk.get(it["type"], (0, 0))
        disk[it["type"]] = (files + 1, size + (library[it["id"]]["b"] if it["id"] in library else _file_bytes(url)))
    disk = {kind: {"n": files, "b": size} for kind, (files, size) in disk.items()}
    return library, total, by_day, since, min(by_day, default=None), by_hour, min(by_hour, default=None), disk


def _media_names(cfg, library):
    """Proper names for the characters and ports in Most viewed, by kind: a service called "lender" is not the
    lender herself."""
    names = {"persona": {}, "port": {}}
    if cfg is None:
        return names
    for it in library.values():
        subject = it["subject"]
        if it["kind"] == "persona" and subject not in names["persona"]:
            name = (cast.character(cfg, subject) or {}).get("name")
            if name:
                names["persona"][subject] = name
        elif it["kind"] == "port" and subject not in names["port"]:
            name = (cfg.get("ports", {}).get(subject) or {}).get("name")
            if name:
                names["port"][subject] = name
    return names


def _first_day(gid):
    """The first day a game has a move on record, or today when it has none yet."""
    try:
        info = os.stat(journal.events_path(gid))
    except (FileNotFoundError, TypeError):
        return date.today()
    recorded, _ = _journal_days(gid, journal.events_path(gid), (info.st_mtime_ns, info.st_size))
    return min(recorded, default=date.today())


def _collect(current_game, private_game, cfg, family):
    days = defaultdict(_day)
    journals = games = trials = 0
    hidden_from = None
    voyages = []
    for meta in journal.games():
        gid = meta["id"]
        if gid == private_game:
            hidden_from = _first_day(gid)
            continue
        path = journal.events_path(gid)
        try:
            info = os.stat(path)
        except FileNotFoundError:
            continue
        recorded, voyage = _journal_days(gid, path, (info.st_mtime_ns, info.st_size))
        journals += 1
        games += voyage is not None
        # Sittings point at their voyage by a key made here, so no game id leaves the server.
        voyage_key = "live" if voyage is not None and not voyage["finished"] and gid == current_game else "trial"
        if voyage is not None and (voyage["finished"] or gid != current_game):
            if voyage["actions"] >= VOYAGE_MIN_ACTIONS and voyage["active"] >= VOYAGE_MIN_ACTIVE_S:
                years = meta.get("years")
                voyage_key = "v{}".format(len(voyages) + 1)
                voyages.append(dict(voyage, id=voyage_key,
                                    years=years if isinstance(years, int) and not isinstance(years, bool) else None))
            else:
                trials += 1
        for day, partial in recorded.items():
            _merge(days[day], partial, voyage_key)

    voice_since = None
    names = {}
    for stamp, key, heard, gid, *_ in usage.history():
        if (private_game and gid == private_game) or heard not in (0, 1):
            continue
        local = _local_time(stamp)
        if local is not None:
            day = local.date()
            hour = days[day]["hx"][local.hour]
            days[day]["heard" if heard else "shown"] += 1
            hour["heard" if heard else "shown"] += 1
            who = _speaker(cfg, key)
            days[day]["sp"].setdefault(who, [0, 0])[heard] += 1
            hour["sp"].setdefault(who, [0, 0])[heard] += 1
            if who:
                days[day]["ln"].setdefault(key, [0, 0])[heard] += 1
            if who and who not in names:
                names[who] = (cast.character(cfg, who) or {}).get("name") or who
            voice_since = day if voice_since is None else min(day, voice_since)

    library, viewed, by_day, media_since, media_daily, by_hour, media_hourly, disk = _views(cfg, family, hidden_from)

    voyages.sort(key=lambda voyage: (voyage["end"], voyage["start"]), reverse=True)
    _pick_compared(voyages)

    first = min(days, default=None)
    last = max(date.today(), max(days)) if days else None
    rows = []
    if first is not None:
        for offset in range((last - first).days + 1):
            day = first + timedelta(days=offset)
            row = days[day]
            for hour, seen in by_hour.get(day, {}).items():
                row["hx"][int(hour)]["mv"] = seen
            rows.append(dict(row, date=day.isoformat(), t=round(row["t"] / 1000), mv=by_day.get(day, {}),
                             hx={str(hour): _hour_row(bucket) for hour, bucket in sorted(row["hx"].items())}))
    return {"ok": True, "days": rows, "categories": list(CATEGORIES),
            "actionAreas": {name: list(actions) for name, actions in CATEGORIES.items()},
            "journalCount": journals, "games": games, "castNames": names,
            "say": _say(family), "sayLead": _say_lead(family), "pins": _pins(family), "hosts": dict(harbor_activity_text.HOSTS),
            "voyages": voyages,
            "trials": trials,
            "media": library, "mediaAll": viewed, "mediaNames": _media_names(cfg, library),
            "mediaDisk": disk,
            "mediaSince": media_since.isoformat() if media_since is not None else None,
            "mediaDailySince": media_daily.isoformat() if media_daily is not None else None,
            "mediaHourlySince": media_hourly.isoformat() if media_hourly is not None else None,
            "voiceSince": voice_since.isoformat() if voice_since is not None else None,
            "lines": harbor_voices.lines(cfg, {key for row in rows for key in row["ln"]}, family),
            "voiceNotes": harbor_voices.notes(family),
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
