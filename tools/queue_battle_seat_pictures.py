"""Queue the sea battle's right-hand seat pictures on the live game (the Pi): 22 mood pictures,
11 for Admiral Li Yue (cast key "pirate") and 11 for Madam Shek Yu-lan ("agent"):
3 speaking, 3 happy (gloating), 3 angry (cursing), 2 sly. Each is her portrait look from her Persona Sheet
with the mood put in before the style line.

Run from BIGBOX (the Pi trusts its Admin requests): Queue_Battle_Seat_Pictures.bat, or
    python tools/queue_battle_seat_pictures.py [server]      (default http://192.168.1.69:8765)
The pictures are made on the AI farm and filed into Media Library > Personas as they finish.
"""
import json
import urllib.request
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_sheets  # noqa: E402  (also puts the game folder on the path)
import persona_sheet  # noqa: E402

SERVER = (sys.argv[1] if len(sys.argv) > 1 else "http://192.168.1.69:8765").rstrip("/")
LOOK = "topless"      # the look her cast portrait is painted in
MOODS = {
    "speaking": "caught mid-sentence, lips parted, one hand raised as she makes her point",
    "happy": "a broad, triumphant, delighted smile, eyes bright, good news written all over her face",
    "angry": "narrowed eyes, jaw set, a sharp warning gesture, plainly furious at bad news",
    "sly": "a sly conspiratorial half-smile and a knowing wink, leaning in close as if sharing a secret, one finger raised to her lips"
}
COUNTS = {"speaking": 3, "happy": 3, "angry": 3, "sly": 2}


def prompt(who, mood):
    return persona_sheet.compose(who, LOOK, mood=MOODS[mood])


def main():
    live_sheets.use(SERVER)
    ok = 0
    for who in ("pirate", "agent"):
        for mood, n in COUNTS.items():
            job = {"kind": "persona", "subject": who, "roles": [mood], "prompt": prompt(who, mood), "aspect": "3:4",
                   "count": n, "nsfw": "auto", "tags": "mood-set battle-seat"}
            req = urllib.request.Request(SERVER + "/api/admin/media/generate", data=json.dumps(job).encode("utf-8"),
                                         headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    res = json.loads(r.read().decode("utf-8"))
            except Exception as e:                      # the Pi is off, or Admin asked for a password
                res = {"ok": False, "error": str(e)}
            print("{:7} {:9} x{}  {}".format(who, mood, n, res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
            ok += bool(res.get("ok"))
    print()
    print("{} of 8 jobs queued. Watch them in Admin > Media Library (jobs).".format(ok))
    return 0 if ok == 8 else 1


if __name__ == "__main__":
    sys.exit(main())
