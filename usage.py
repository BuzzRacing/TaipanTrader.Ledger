"""What each line of dialogue has actually done in play, for Admin > Dialogue Banks.

Per line key: how often it was delivered (put in front of a player) and heard (a screen started its audio), the
first and last time, the last game, month and captain, and your own keep / rework / cut mark and note. Counts
belong to one wording: reword a line and its count starts again, with the old one kept under "past".

Kept in config/banks/usage.json, so a deploy leaves it alone and the Pi backup copies it. Every delivery and play
is also added to usage_history.jsonl beside it, one line each ([time, key, 0 delivered / 1 heard, game, month,
captain, port]), which the Voices > Dialogue Results report draws its charts from. Nothing is counted
until the game server calls start(): tests, replays and tools leave no trace. Counting never stops the game.
"""
import contextlib
import json
import os
import re
import threading
import time
import zlib
from collections import OrderedDict

import config
import strings

FILE = os.path.join(config.CONFIG_DIR, "banks", "usage.json")
MARKS = ("", "keep", "rework", "cut")
HOLD = 8.0                  # an event waits this long before it is written, so its captain can still be named
MAX_NOTE = 300
KEEP_PAST = 5
REMEMBER = 6000             # moments, texts and clips kept in memory
SAVE_EVERY = 5.0            # seconds between writes while counts are changing
SAME_PLAY = 3.0             # one screen reporting one clip twice this close together is one play

_lock = threading.RLock()
_local = threading.local()
_data = None                # None until start()
_pending = []               # history rows not yet written
_open = OrderedDict()       # wording as filled in -> its history row still waiting for a captain
_context = None             # () -> (game id, month)
_dirty = False
_warned = False
_log = None
_moments = OrderedDict()    # (game, month, key, text) already counted
_texts = OrderedDict()      # wording as filled in -> key
_clips = OrderedDict()      # clip id -> key
_plays = OrderedDict()      # (screen, clip) -> when
_offers = OrderedDict()     # wording handed to a screen that reports what it shows -> (key, port)
_scenes = OrderedDict()     # (wording, scene) a screen has shown and that is counted
_recorded = {"stamp": None, "keys": {}, "rows": []}


def history_file():
    return os.path.splitext(FILE)[0] + "_history.jsonl"


def _fail(what, e):
    global _warned
    if not _warned:
        _warned = True
        message = "Line statistics: could not {} ({!r}). The game carries on.".format(what, e)
        if _log:
            _log("WARN", "usage", message)
        else:
            print(message)


def _stamp():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def _put(box, k, v):
    box[k] = v
    box.move_to_end(k)
    while len(box) > REMEMBER:
        box.popitem(last=False)


# ----------------------------------------------------------------------------------------------- start, save --
def start(context=None, log=None, saver=True):
    """Begin counting. `context` gives (game id, month) for each delivery."""
    global _data, _context, _log
    with _lock:
        _context, _log = context, log
        data = {}
        try:
            with open(FILE, encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as e:
            _fail("read the saved counts", e)
            try:
                os.replace(FILE, FILE + ".damaged")         # keep it: never write over counts we could not read
            except OSError:
                return
        if not isinstance(data, dict) or not isinstance(data.get("lines"), dict):
            data = {"since": _stamp(), "lines": {}}
        _data = data
    if saver:
        threading.Thread(target=_save_loop, daemon=True).start()


def stop():
    """Writes what is left and stops counting."""
    global _data
    flush(everything=True)
    with _lock:
        _data = None
        del _pending[:]
        for box in (_moments, _texts, _clips, _plays, _open, _offers, _scenes):
            box.clear()


def _save_loop():
    while _data is not None:
        time.sleep(SAVE_EVERY)
        flush()


def _write_history(everything):
    ready = time.time() - (0 if everything else HOLD)
    n = 0
    while n < len(_pending) and _pending[n][0] <= ready:
        n += 1
    if not n:
        return
    try:
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        with open(history_file(), "a", encoding="utf-8") as f:
            f.write("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in _pending[:n]))
        del _pending[:n]
    except OSError as e:
        _fail("add to the history", e)
        del _pending[:-REMEMBER]


def flush(everything=False):
    global _dirty
    with _lock:
        if _data is None:
            return
        _write_history(everything)
        if not _dirty:
            return
        try:
            os.makedirs(os.path.dirname(FILE), exist_ok=True)
            tmp = FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(_data, f, ensure_ascii=False)
            os.replace(tmp, FILE)
            _dirty = False
        except OSError as e:
            _fail("save the counts", e)


# ------------------------------------------------------------------------------------------------- recording --
@contextlib.contextmanager
def paused():
    """Lines worked out here are never shown (a preview, a copy of the game): count nothing."""
    before = getattr(_local, "paused", False)
    _local.paused = True
    try:
        yield
    finally:
        _local.paused = before


@contextlib.contextmanager
def acting():
    """While a player's action runs, every line it produces is a new delivery, even a repeat of the last."""
    before = getattr(_local, "action", None)
    _local.action = set()
    try:
        yield
    finally:
        _local.action = before


def wording(key):
    return "{:08x}".format(zlib.crc32((strings.EN.get(key) or "").encode("utf-8")))


def _entry(key):
    """The key's record for its present wording; an older wording's counts move to "past"."""
    e = _data["lines"].setdefault(key, {})
    now = wording(key)
    if e.get("w") != now:
        if e.get("shown") or e.get("heard"):
            old = {k: e[k] for k in ("w", "text", "shown", "first", "last", "heard", "heard_last") if k in e}
            e["past"] = (e.get("past") or [])[-(KEEP_PAST - 1):] + [old]
        for k in ("shown", "first", "last", "game", "month", "captain", "heard", "heard_first", "heard_last"):
            e.pop(k, None)
        e["w"], e["text"] = now, strings.EN.get(key, "")
    return e


def shown(key, text):
    """A line was put in front of a player. Screens ask for the same view again and again, so outside an action
    the same words count once per game month."""
    global _dirty
    if _data is None or getattr(_local, "paused", False) or key not in strings.EN or not text:
        return
    try:
        game, month = _context() if _context else ("", "")
        with _lock:
            if _data is None:
                return
            _put(_texts, text, key)
            moment = (game, month, key, text)
            action = getattr(_local, "action", None)
            if moment in (_moments if action is None else action):
                return
            if action is not None:
                action.add(moment)
            _put(_moments, moment, True)
            e, when = _entry(key), _stamp()
            e["shown"] = e.get("shown", 0) + 1
            e.setdefault("first", when)
            e.update(last=when, game=game, month=month, captain="", port="")
            row = [int(time.time()), key, 0, game, month, "", ""]
            _pending.append(row)
            _put(_open, text, row)
            _dirty = True
    except Exception as err:
        _fail("count a line", err)


def offer(key, text, port=""):
    """A line handed to a screen that may never show it (the Table drops scenes when it falls behind, and scenes
    can be skipped). Nothing is counted until that screen says it showed the line (shown_on_screen)."""
    if _data is None or key not in strings.EN or not text:
        return
    with _lock:
        if _data is not None:
            _put(_offers, str(text), (key, str(port or "")))


def shown_on_screen(text, scene):
    """A screen put an offered line in front of its audience: one delivery for each scene it is shown in,
    however many screens show that scene. True when it was counted."""
    global _dirty
    if _data is None:
        return False
    try:
        with _lock:
            if _data is None:
                return False
            found = _offers.get(str(text or ""))
            tag = (str(text), str(scene or "")[:120])
            if not found or tag in _scenes:
                return False
            _put(_scenes, tag, True)
            key, port = found
            game, month = _context() if _context else ("", "")
            e, when = _entry(key), _stamp()
            e["shown"] = e.get("shown", 0) + 1
            e.setdefault("first", when)
            e.update(last=when, game=game, month=month, captain="", port=port)
            _pending.append([int(time.time()), key, 0, game, month, "", port])
            _dirty = True
            return True
    except Exception as err:
        _fail("count a line a screen showed", err)
        return False


def seen_by(texts, captain, port=""):
    """Names the captain who was shown these lines, and the port (the server knows whose screen it is building)."""
    global _dirty
    if _data is None or not captain:
        return
    with _lock:
        if _data is None:
            return
        for text in texts or ():
            key = _texts.get(str(text))
            e = _data["lines"].get(key) if key else None
            if e and e.get("shown") and not e.get("captain"):
                e["captain"], e["port"], _dirty = str(captain), str(port or ""), True
            row = _open.pop(str(text), None)
            if row:
                row[5], row[6] = str(captain), str(port or "")


def clip(cid, key, text=""):
    """Remembers which line a planned clip reads, so a screen's "playing it now" can be counted."""
    if _data is None:
        return
    with _lock:
        key = key or _texts.get(str(text))
        if key in strings.EN:
            _put(_clips, cid, key)


def heard(screen, cid):
    """A screen started playing a clip. True when it was counted."""
    global _dirty
    if _data is None:
        return False
    try:
        with _lock:
            if _data is None:
                return False
            key = _clips.get(str(cid or ""))
            if not key:
                return False
            now, tag = time.time(), (str(screen)[:60], str(cid))
            if now - _plays.get(tag, 0) < SAME_PLAY:
                return False
            _put(_plays, tag, now)
            e, when = _entry(key), _stamp()
            e["heard"] = e.get("heard", 0) + 1
            e.setdefault("heard_first", when)
            e["heard_last"] = when
            game, month = _context() if _context else ("", "")
            _pending.append([int(now), key, 1, game, month, e.get("captain", ""), e.get("port", "")])
            _dirty = True
            return True
    except Exception as err:
        _fail("count a play", err)
        return False


def mark(key, value, note):
    """Your keep / rework / cut mark and note on a line. Returns an error message, or ""."""
    global _dirty
    if _data is None:
        return "Line statistics are not running. Restart the game server."
    if key not in strings.EN:
        return "That line does not exist."
    if value not in MARKS:
        return "A mark is keep, rework, cut or nothing."
    note = str(note or "").strip()
    if len(note) > MAX_NOTE:
        return "A note can be up to {} characters.".format(MAX_NOTE)
    with _lock:
        e = _entry(key)
        e["mark"], e["note"], e["marked_w"] = value, note, e["w"]
        _dirty = True
    flush()
    return ""


# --------------------------------------------------------------------------------------------------- reading --
def active():
    return _data is not None


def history():
    """Every delivery and play on record, oldest first."""
    rows = []
    with _lock:
        if _data is None:
            return rows
        try:
            with open(history_file(), encoding="utf-8") as f:
                for raw in f:
                    try:
                        row = json.loads(raw)
                    except ValueError:
                        continue
                    if isinstance(row, list) and len(row) == 7:
                        rows.append(row)
        except FileNotFoundError:
            pass
        except OSError as e:
            _fail("read the history", e)
        rows.extend(list(r) for r in _pending)
    return rows


def since():
    return (_data or {}).get("since", "")


def report(key):
    """What the Dialogue Banks page shows for one line."""
    with _lock:
        e = ((_data or {}).get("lines") or {}).get(key) or {}
        same = e.get("w") == wording(key)
        pick = (lambda k, none: e.get(k, none)) if same else (lambda k, none: none)
        past = list(e.get("past") or [])
        if not same and (e.get("shown") or e.get("heard")):
            past.append(e)
        return {"shown": pick("shown", 0), "first": pick("first", ""), "last": pick("last", ""),
                "game": pick("game", ""), "month": pick("month", ""), "captain": pick("captain", ""),
                "heard": pick("heard", 0), "heard_last": pick("heard_last", ""),
                "past_shown": sum(p.get("shown", 0) for p in past),
                "past_heard": sum(p.get("heard", 0) for p in past),
                "mark": e.get("mark", ""), "note": e.get("note", ""),
                "mark_old": bool((e.get("mark") or e.get("note")) and e.get("marked_w") != wording(key))}


# ------------------------------------------------------------------------------------------------ recordings --
FIELD = re.compile(r"\{\w+\}")
SLOT = "qxslot"             # stands for a {name} while the wording is tidied, which would drop it


def _norm(text):
    return " ".join(str(text or "").lower().split())


def recording_rows():
    """[(when, voice, characters, key or "")] for every paid recording, as last matched by recordings()."""
    with _lock:
        return list(_recorded["rows"])


def recordings(index_path, forms, tidy):
    """{key: {"n", "last", "chars", "voices"}} from the list of paid recordings (cache/voice/index.jsonl), for
    wording still in use. `forms` yields (key, wording) for every way a line is written or spoken; `tidy` turns
    wording into the words the voice is sent. A recording made with a player's name in it still counts."""
    forms = [(k, tidy(FIELD.sub(SLOT, t))) for k, t in forms if t]
    try:
        st = os.stat(index_path)
    except OSError:
        with _lock:
            _recorded.update(stamp=None, keys={}, rows=[])
        return {}
    stamp = (st.st_mtime, st.st_size, zlib.crc32(repr(forms).encode("utf-8")))
    with _lock:
        if _recorded["stamp"] == stamp:
            return _recorded["keys"]
    exact, patterns = {}, []
    for key, text in forms:
        text = _norm(text)
        literal = max(text.split(SLOT), key=len)
        if "captain" not in text and SLOT not in text:
            exact.setdefault(text, key)
        elif len(literal.strip()) >= 4:                  # too little fixed wording to recognise safely
            parts = [re.escape(p).replace("captain", r"(?:captain|[\w'\-]+)") for p in text.split(SLOT)]
            anchor = max(re.split("captain", literal), key=len)
            patterns.append((anchor, re.compile(".+?".join(parts)), key))
    keys, rows = {}, []
    try:
        with open(index_path, encoding="utf-8") as f:
            for raw in f:
                try:
                    row = json.loads(raw)
                except ValueError:
                    continue
                said = _norm(row.get("text"))
                key = exact.get(said) or next((k for a, rx, k in patterns if a in said and rx.fullmatch(said)), None)
                rows.append((str(row.get("at", "")), str(row.get("voice_id") or ""),
                             len(row.get("text") or ""), key or ""))
                if not key:
                    continue
                r = keys.setdefault(key, {"n": 0, "last": "", "chars": 0, "voices": []})
                r["n"] += 1
                if str(row.get("at", "")) >= r["last"]:
                    r["last"], r["chars"] = str(row.get("at", "")), len(row.get("text") or "")
                if row.get("voice_id") and row["voice_id"] not in r["voices"]:
                    r["voices"].append(row["voice_id"])
    except OSError as e:
        _fail("read the list of recordings", e)
    with _lock:
        _recorded.update(stamp=stamp, keys=keys, rows=rows)
    return keys
