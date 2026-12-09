"""Checks the lines quoted in Voices of the harbor (harbor_voices.py)."""

import os

import cast
import harbor_voices
import strings
import voice


def _lines(monkeypatch, tmp_path, wording, family_wording=None, speaker="celeste", saved=()):
    monkeypatch.setattr(strings, "EN", dict(strings.EN, **wording))
    monkeypatch.setattr(strings, "FAMILY", dict(strings.FAMILY, **(family_wording or {})))
    monkeypatch.setattr(cast, "speaker_for", lambda cfg, key: speaker)
    monkeypatch.setattr(cast, "spoken_template", lambda cfg, text, key: text.get(key, ""))
    monkeypatch.setattr(cast, "character", lambda cfg, who: {"voice_id": "v1", "speaking_rate": 1.0})
    monkeypatch.setattr(voice, "CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(harbor_voices, "_place_new", lambda cfg: None)
    for said in saved:
        cid = voice.clip_id(voice._params(voice.speech_text(said), {"voice_id": "v1", "speaking_rate": 1.0}, CFG["voice"]))
        open(voice.clip_path(cid), "wb").close()
    return harbor_voices.lines(CFG, set(wording), False), harbor_voices.lines(CFG, set(wording), True)


CFG = {"voice": {"model_id": "inworld-tts-2-flash", "temperature": 1.0}, "characters": {}, "brand": {}}


def test_quotes_drop_sentences_with_blanks(monkeypatch, tmp_path):
    now, _ = _lines(monkeypatch, tmp_path, {"m.t1": "Repairs done for {cost}. Every plank stroked back into shape, Captain."})
    assert now["m.t1"]["t"] == "Every plank stroked back into shape, Captain."


def test_a_line_all_blanks_keeps_an_ellipsis(monkeypatch, tmp_path):
    now, _ = _lines(monkeypatch, tmp_path, {"m.t2": "Sold {n} {goods} for {price}."})
    assert now["m.t2"]["t"] == "Sold … … for …."


def test_clean_wording_on_a_family_screen(monkeypatch, tmp_path):
    now, clean = _lines(monkeypatch, tmp_path, {"m.t3": "I'll keep it warm, Captain."}, {"m.t3": "I'll keep it safe, Captain."})
    assert now["m.t3"]["t"] == "I'll keep it warm, Captain."
    assert clean["m.t3"]["t"] == "I'll keep it safe, Captain."


def test_a_recording_only_when_it_is_saved(monkeypatch, tmp_path):
    now, clean = _lines(monkeypatch, tmp_path, {"m.t4": "Safe with me, Captain.", "m.t5": "Not yet said, Captain."},
                        {"m.t4": "Kept safe, Captain."}, saved=["Safe with me, Captain."])
    assert now["m.t4"]["a"].startswith("/voice/") and now["m.t4"]["a"].endswith(".mp3")
    assert now["m.t5"]["a"] == ""
    assert clean["m.t4"]["a"] == ""        # the clean wording was never recorded
    assert os.listdir(tmp_path) and len(os.listdir(tmp_path)) == 1    # nothing was asked of the voice service


def test_lines_with_no_speaker_are_left_out(monkeypatch, tmp_path):
    now, _ = _lines(monkeypatch, tmp_path, {"m.t6": "Nobody says this."}, speaker="")
    assert now == {}


def test_tilly_notes_have_clean_twins():
    notes, clean = harbor_voices.notes(False), harbor_voices.notes(True)
    assert set(notes) == {"favourite", "chatty", "skipped", "rising", "falling"}
    assert set(clean) == set(notes)
    assert all("{name}" in line for line in notes.values()) and "{hour}" in notes["chatty"]
    assert all(clean[kind] != notes[kind] for kind in notes)
