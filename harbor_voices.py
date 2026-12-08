"""Crimson Ledger: the lines quoted in Voices of the harbor (/stats, harbor_activity.py).

For each line key on record: who says it, its words as this screen shows them (the clean wording on a
Family-friendly screen), and a saved recording of it when there is one. Recordings are only ever looked up on
disk (voice.clip_path), never asked for, so the page cannot pay for a new one.

A line with no names or amounts in it has one recording, found from its clip id. A line with names in it is
recorded once per player, so its recordings are found by matching the saved clips' words back to the line
(voiceclips, the same matching as Admin > Clips). That takes seconds on the Pi, so it runs in the background
and remembers each clip it has placed; the page shows those lines without a recording until it is done.
"""
import os
import re
import threading

import cast
import strings
import voice
import voiceclips

FIELD = re.compile(r"\{\w+\}")
SENTENCE = re.compile(r"(?<=[.!?])\s+")
MARKUP = re.compile(r"[<>/]")     # the voice's pronunciation marks (voice._pronounce), not for the screen

_placed = {}               # clip id -> (line key, "now" / "family" / "old", the words said)
_matching = threading.Lock()


def _who(cfg, key):
    try:
        return cast.speaker_for(cfg, key)
    except (KeyError, TypeError):
        return ""


def _template(cfg, key, family):
    """The words of a line as the voice says them (figure-free where the Admin or the cast gave a spoken version)."""
    said = cast.spoken_template(cfg, strings.EN, key)
    if family:
        said = cast.SAY_FAMILY.get(key) or strings.FAMILY.get(key) or said
    return said


def _words(cfg, key, family):
    """The line to quote: its sentences without names or amounts, or, when every sentence has one, the line
    with each blank as an ellipsis."""
    text = _template(cfg, key, family) or (strings.FAMILY.get(key) if family else None) or strings.EN.get(key) or ""
    whole = [part for part in SENTENCE.split(re.sub(r"\s+", " ", text).strip()) if part]
    plain = [part for part in whole if not FIELD.search(part)]
    return " ".join(plain) if plain else FIELD.sub("…", " ".join(whole))


def _own_clip(cfg, key, who, family):
    """The one recording of a line with no names in it, in today's voice and wording, when it is saved."""
    ch = cast.character(cfg, cast.played_by(cfg, who)) or {}
    said = _template(cfg, key, family)
    if not ch.get("voice_id") or not said or FIELD.search(said):
        return ""
    cid = voice.clip_id(voice._params(voice.speech_text(said), ch, cfg["voice"]))
    return cid if os.path.isfile(voice.clip_path(cid)) else ""


def _place_new(cfg):
    """Match every saved clip not yet placed to its line (background thread)."""
    if not _matching.acquire(blocking=False):
        return
    try:
        rows = {cid: row for cid, row in voiceclips.index_rows().items() if cid not in _placed}
        if not rows:
            return
        patterns = voiceclips._patterns(cfg, strings.EN)
        for cid, row in rows.items():
            key, _names, kind = voiceclips._key_of(patterns, row.get("text"))
            _placed[cid] = (key, kind, str(row.get("text") or "").strip())
    except Exception as e:      # the page still shows every line, only without the recordings found this way
        print("Harbor Activity: could not match saved voice clips to their lines: {!r}".format(e))
    finally:
        _matching.release()


def _matched(keys, family):
    """{key: (clip id, words said)} from the clips placed so far, newest clip last-wins, that are still saved.
    A Family-friendly screen takes a clean recording, or one of a line that has no clean wording of its own."""
    found = {}
    for cid, (key, kind, said) in list(_placed.items()):
        if key not in keys or kind == "old":
            continue
        twin = cast.SAY_FAMILY.get(key) or strings.FAMILY.get(key)
        if (kind == "family") != bool(family and twin):
            continue
        found[key] = (cid, said)
    return {key: pick for key, pick in found.items() if os.path.isfile(voice.clip_path(pick[0]))}


def lines(cfg, keys, family):
    """{key: {"w": who says it, "t": its words, "a": a saved recording of it or ""}} for line keys with a speaker."""
    if cfg is None:
        return {}
    threading.Thread(target=_place_new, args=(cfg,), name="harbor-voices", daemon=True).start()
    out = {}
    for key in sorted(keys):
        who = _who(cfg, key)
        words = _words(cfg, key, family)
        if who and words:
            out[key] = {"w": who, "t": words, "a": ""}
    matched = _matched(set(out), family)
    for key, line in out.items():
        own = _own_clip(cfg, key, line["w"], family)
        if own:
            line["a"] = "/voice/{}.mp3".format(own)
        elif key in matched:
            cid, said = matched[key]
            line["a"] = "/voice/{}.mp3".format(cid)
            if said and not MARKUP.search(said):
                line["t"] = said                # the words the recording says, names and all
    return out


def notes(family):
    """Tilly's notebook lines (harbor_activity_text, ha.voices.*), in this screen's wording."""
    wording = strings.FAMILY if family else strings.EN
    return {key.split(".")[-1]: wording.get(key) or strings.EN[key] for key in strings.EN if key.startswith("ha.voices.")}
