"""Crimson Ledger: a voyage opened up from the Harbor Clock on /stats (8 Dec 2026).

The Harbor Activity feed (harbor_activity.py) names each listed voyage by a key ("v1", "v2", ...) so no game id
leaves the server. A sitting in the clock's drill-down can open its voyage: this module finds the game behind a key
the same way the feed made it, and gives what the voyage card shows:

    card(key, current_game, private_game, cfg, family)
        houses   each house's certificate facts (certificate.py), winner first, with the recipe it was drawn with,
                 so the page paints the same certificate the Captain was handed. Only once the books have closed.
        voices   who spoke during the voyage, most lines first (usage.history)
        chronicle  whether a Voyage Chronicle can be opened for it

    game_for(key, current_game, private_game)   the game behind a key, or None

The game being played is never opened: a running game is "live" in the feed and has no key, and a multiplayer game
in progress (private_game) is left out entirely, as the feed leaves it out.
"""
import os

import cast
import certificate
import chronicle
import finale
import harbor_activity
import harbor_clock_text
import journal
import stats
import strings
import usage

VOICES = 8          # speakers listed on a voyage card


def game_for(key, current_game, private_game=None):
    """The game id the Harbor Activity feed calls key, worked out by the feed's own rule (harbor_activity._collect)."""
    if not isinstance(key, str) or not key.startswith("v") or not key[1:].isdigit():
        return None
    count = 0
    for meta in journal.games():
        gid = meta["id"]
        if gid == private_game:
            continue
        path = journal.events_path(gid)
        try:
            info = os.stat(path)
        except FileNotFoundError:
            continue
        _days, voyage = harbor_activity._journal_days(gid, path, (info.st_mtime_ns, info.st_size))
        if voyage is None or not (voyage["finished"] or gid != current_game):
            continue
        if voyage["actions"] >= harbor_activity.VOYAGE_MIN_ACTIONS and voyage["active"] >= harbor_activity.VOYAGE_MIN_ACTIVE_S:
            count += 1
            if "v{}".format(count) == key:
                return gid
    return None


def _houses(gid, cfg, family):
    """Every house's certificate facts, winner first. None when the books never closed (a voyage stopped early)."""
    book = finale.book(gid)
    if not book:
        return None
    out = []
    for house in sorted(book["houses"], key=lambda h: h.get("place") or 99):
        career = stats.career(house["name"]) or {}
        facts = certificate.facts(gid, house["id"], career_games=career.get("games"))
        if not facts:
            continue
        facts.pop("game", None)
        for woman in facts["women"]:
            woman["name"] = cast.display_name(cfg, woman["who"]) if cfg is not None else woman["who"]
            if family:
                woman["text"] = woman["family"]
            woman.pop("family", None)
        out.append(facts)
    return out


def _voices(gid, cfg):
    tally = {}
    for _stamp, key, heard, played_in, *_ in usage.history():
        if played_in != gid or heard not in (0, 1):
            continue
        who = harbor_activity._speaker(cfg, key)
        if who:
            tally.setdefault(who, [0, 0])[heard] += 1
    ranked = sorted(tally.items(), key=lambda item: -item[1][0])[:VOICES]
    return [{"who": who, "name": (cast.character(cfg, who) or {}).get("name") or who if cfg is not None else who,
             "shown": shown, "heard": heard} for who, (shown, heard) in ranked]


def card(key, current_game, private_game=None, cfg=None, family=False):
    gid = game_for(key, current_game, private_game)
    if gid is None:
        return {"ok": False, "error": "That voyage is not on record."}
    houses = _houses(gid, cfg, family)
    return {"ok": True, "key": key, "houses": houses or [], "closed": houses is not None,
            "voices": _voices(gid, cfg), "chronicle": houses is not None}


def chronicle_book(key, current_game, private_game=None):
    """The Voyage Chronicle of the voyage a key names, for /chronicle?voyage=<key>; None when it has none."""
    gid = game_for(key, current_game, private_game)
    book = chronicle.book(gid) if gid else None
    # The page only seeds its picture choices with "game"; the key does that as well and keeps the id here.
    return dict(book, game=key) if book else None


def say(family):
    """What Mrs. Marlowe says when a square, day or hour of the clock is chosen, by kind of choice."""
    wording = strings.FAMILY if family else strings.EN
    own = harbor_clock_text.FAMILY if family else harbor_clock_text.EN
    return {pick: wording.get("ha.say.clock.pick." + pick) or own["ha.say.clock.pick." + pick]
            for pick in harbor_clock_text.PICKS}
