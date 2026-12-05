"""Checks the line statistics (usage.py): what counts as a delivery and a play, what is never counted, that a
reworded line starts again, that marks are kept, and that Dialogue Banks shows it all.
Run from the game folder: python tests/usage_test.py"""
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import banks       # noqa: E402
import cast        # noqa: E402
import config      # noqa: E402
import dialogue_report  # noqa: E402
import engine      # noqa: E402
import strings     # noqa: E402
import usage       # noqa: E402
import voice       # noqa: E402

TMP = tempfile.mkdtemp()
usage.FILE = os.path.join(TMP, "usage.json")
KEY = "m.borrowed.easy.0"
MONTH = {"now": "Jan 1860"}


def fresh():
    usage.stop()
    for path in (usage.FILE, usage.history_file()):
        if os.path.exists(path):
            os.remove(path)
    engine.configure(config.defaults())
    MONTH["now"] = "Jan 1860"
    usage.start(lambda: ("g1", MONTH["now"]), saver=False)


def say():
    return engine.tx(KEY, amount="$10", rate="6", home="Hong Kong")


def test_nothing_is_counted_until_started():
    usage.stop()
    engine.configure(config.defaults())
    say()
    assert not usage.active() and usage.report(KEY)["shown"] == 0
    assert not usage.heard("screen", "abc")


def test_a_table_line_counts_when_a_table_shows_it_not_when_it_is_sent():
    fresh()
    key = "gm.arrival"
    with usage.paused():
        text = engine.tx(key, name="Ann", port="Manila")
    usage.offer(key, text, "manila")
    usage.offer(key, text, "manila")                            # the Table polls: sent again and again
    assert usage.report(key)["shown"] == 0                      # sent, and dropped or skipped: never shown
    assert usage.shown_on_screen(text, "g1:arrival:7:0")
    assert not usage.shown_on_screen(text, "g1:arrival:7:0")    # a second Table showing the same scene
    assert usage.shown_on_screen(text, "g1:arrival:9:0")        # the same words on a later voyage
    assert not usage.shown_on_screen("Words the server never sent.", "g1:arrival:9:0")
    assert not usage.shown_on_screen("", "x") and not usage.shown_on_screen(None, None)
    assert usage.report(key)["shown"] == 2
    rows = [r for r in usage.history() if r[1] == key]
    assert [r[2] for r in rows] == [0, 0] and rows[0][6] == "manila" and rows[0][3] == "g1", rows
    usage.stop()
    assert not usage.shown_on_screen(text, "g1:arrival:11:0")   # statistics off: nothing breaks, nothing counts


def test_a_screen_asking_again_counts_once_a_month():
    fresh()
    for _ in range(5):
        say()
    assert usage.report(KEY)["shown"] == 1
    MONTH["now"] = "Feb 1860"
    say()
    r = usage.report(KEY)
    assert (r["shown"], r["month"], r["game"]) == (2, "Feb 1860", "g1"), r
    assert r["first"] and r["last"]


def test_every_action_counts_but_only_once_each():
    fresh()
    for _ in range(3):
        with usage.acting():
            say()
            say()                        # the same words worked out twice in one action are one delivery
    assert usage.report(KEY)["shown"] == 3


def test_previews_are_not_counted():
    fresh()
    with usage.paused():
        say()
    assert usage.report(KEY)["shown"] == 0


def test_the_captain_is_named():
    fresh()
    text = say()
    usage.seen_by([text, "words nobody wrote"], "Ann")
    assert usage.report(KEY)["captain"] == "Ann"


def test_a_play_is_counted_from_the_clip_a_screen_was_given():
    fresh()
    cfg = config.defaults()
    plan = voice.Planner()
    plan.configure(cfg, engine.TEXT)
    who = cfg["characters"]["lender"]
    who["voice_id"] = who.get("voice_id") or "Test"
    text = say()
    keyed = plan._clip(cast.SAY[KEY], "lender", KEY)
    cid = keyed["u"].split("/")[-1][:-4]
    assert usage.heard("one", cid)
    assert not usage.heard("one", cid)                  # the same screen reporting it twice
    assert usage.heard("two", cid)
    assert not usage.heard("one", "0" * 24)             # not a clip the game planned
    assert usage.report(KEY)["heard"] == 2 and usage.report(KEY)["heard_last"]
    # A scene passes no key: the clip is recognised by the words the engine filled in.
    plain = plan._clip(engine.tx(KEY, amount="a purse", rate="6", home="Hong Kong"), "lender")   # no sum: voice.FIGURE
    assert usage.heard("three", plain["u"].split("/")[-1][:-4])
    assert usage.report(KEY)["heard"] == 3


def test_rewording_starts_the_count_again_and_keeps_the_mark():
    fresh()
    say()
    assert usage.mark(KEY, "rework", "too long") == ""
    old = strings.EN[KEY]
    strings.EN[KEY] = old + " Again."
    try:
        r = usage.report(KEY)
        assert (r["shown"], r["past_shown"], r["mark"], r["note"], r["mark_old"]) == (0, 1, "rework", "too long", True), r
        engine.TEXT[KEY] = strings.EN[KEY]
        say()
        r = usage.report(KEY)
        assert (r["shown"], r["past_shown"]) == (1, 1), r
    finally:
        strings.EN[KEY] = old


def test_marks_are_checked():
    fresh()
    assert usage.mark("no.such.key", "keep", "")
    assert usage.mark(KEY, "burn", "")
    assert usage.mark(KEY, "keep", "x" * (usage.MAX_NOTE + 1))
    res = banks.handle("mark", {"key": KEY, "mark": "cut", "note": " gone "}, config.defaults())
    assert res["ok"] and usage.report(KEY)["note"] == "gone", res


def test_counts_survive_a_restart_and_a_damaged_file_is_kept():
    fresh()
    say()
    usage.stop()
    usage.start(saver=False)
    assert usage.report(KEY)["shown"] == 1
    usage.stop()
    with open(usage.FILE, "w", encoding="utf-8") as f:
        f.write("{half")
    usage.start(saver=False)
    assert usage.report(KEY)["shown"] == 0 and os.path.exists(usage.FILE + ".damaged")


def test_recordings_are_matched_to_lines():
    path = os.path.join(TMP, "index.jsonl")
    rows = ["The tide is in, Captain.", "The tide is in, Ann.", "Bought 6 Rice for the road.", "Nothing like it."]
    with open(path, "w", encoding="utf-8") as f:
        for i, t in enumerate(rows):
            f.write(json.dumps({"text": t, "at": "2026-11-0{} 10:00:00".format(i + 1), "voice_id": "Sarah"}) + "\n")
    got = usage.recordings(path, [("a", "The tide is in, Captain."), ("b", "Bought {qty} {good} for the road.")],
                           voice.speech_text)
    assert got["a"]["n"] == 2 and got["a"]["voices"] == ["Sarah"] and got["a"]["last"].startswith("2026-11-02"), got
    assert got["b"]["n"] == 1 and set(got) == {"a", "b"}, got


def test_dialogue_banks_shows_it():
    fresh()
    say()
    cfg = config.defaults()
    d = banks.view(cfg, config.load_lang("en"), stats=True)
    line = next(x for b in d["banks"] for x in b["lines"] if x["key"] == KEY)
    assert d["usage"] and line["use"]["shown"] == 1 and "rec" in line["use"]
    plain = banks.view(cfg, config.load_lang("en"))
    assert plain["usage"] is None and "use" not in plain["banks"][0]["lines"][0]
    usage.stop()
    assert banks.view(cfg, config.load_lang("en"), stats=True)["usage"] is None


def test_history_keeps_who_where_and_when():
    fresh()
    with usage.acting():
        text = say()
    usage.seen_by([text], "Ann", "hongkong")
    usage.clip("c" * 24, KEY)
    assert usage.heard("one", "c" * 24)
    rows = usage.history()
    assert [r[1:] for r in rows] == [[KEY, 0, "g1", "Jan 1860", "Ann", "hongkong"],
                                     [KEY, 1, "g1", "Jan 1860", "Ann", "hongkong"]], rows
    usage.stop()                                        # everything held back is written on the way out
    usage.start(saver=False)
    assert usage.history() == rows


def test_the_report_is_built_from_it():
    fresh()
    for _ in range(3):
        with usage.acting():
            say()
    d = dialogue_report.build(config.defaults(), config.load_lang("en"))
    assert d["ok"] and sum(r[7] for r in d["events"]) == 3 and len(d["chart"]) >= 10, d["events"]
    assert d["lines"][d["events"][0][2]]["k"] == KEY and d["games"][d["events"][0][3]] == "g1"
    # Month names, weather words and estate stages are labels, not dialogue: drawn all day, left out of the report.
    with usage.acting():
        engine.tx("mon.0"), engine.tx("wx.1")
    d = dialogue_report.build(config.defaults(), config.load_lang("en"))
    assert sum(r[7] for r in d["events"]) == 3
    assert not [x for x in d["lines"] if x["b"] in dialogue_report.LABELS] and len(d["lines"]) > 1000
    # The Table's rationed voyage banks come with their settings, and every one is a real bank.
    assert [r["bank"] for r in d["routine"]] == ["gm.departure", "l.table_underway", "gm.arrival", "gm.customs_clear"]
    assert all(0 <= r["chance"] <= 1 and r["gap"] >= 0 and r["bank"] in {x["b"] for x in d["lines"]} for r in d["routine"])
    usage.stop()
    assert not dialogue_report.build(config.defaults())["ok"]


def main():
    try:
        for name, fn in sorted(globals().items()):
            if name.startswith("test_") and callable(fn):
                fn()
                print("ok", name)
    finally:
        usage.stop()
    print("OK: line statistics checks passed")


if __name__ == "__main__":
    main()
