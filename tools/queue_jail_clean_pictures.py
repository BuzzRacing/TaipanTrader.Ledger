"""Queue a clean (not NSFW) photo of each port's warden on the live game (the Pi): 10 pictures, one job each.

Each is her clean look from her Persona Sheet (persona_sheet.py), filed as NOT NSFW and tagged "jail warden, clean". They go in Media Library > Personas > (her
name) with the roles "portrait" and "speaking", next to her nude photo. Family-friendly screens show
only these; other screens show the nude photo first (web/jail.js), and this one if she has no other.

The Pi must already run the jail update (Deploy_To_Pi.bat), or it doesn't know the wardens yet.
Run from BIGBOX (the Pi trusts its Admin requests): Queue_Jail_Clean_Pictures.bat, or
    python tools/queue_jail_clean_pictures.py [server]      (default http://192.168.1.69:8765)
"""
import json
import urllib.request
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_sheets  # noqa: E402  (also puts the game folder on the path)
import persona_sheet  # noqa: E402

SERVER = (sys.argv[1] if len(sys.argv) > 1 else "http://192.168.1.69:8765").rstrip("/")
def prompts():
    """{warden: her clean look, from her Persona Sheet}."""
    return {cid: persona_sheet.compose(cid, "clean") for cid in sorted(persona_sheet.SHEETS)
            if cid.startswith("warden_") and persona_sheet.has_home(cid)}


def main():
    live_sheets.use(SERVER)
    ok, todo = 0, prompts()
    for cid, prompt in todo.items():
        job = {"kind": "persona", "subject": cid, "roles": ["portrait", "speaking"], "prompt": prompt,
               "aspect": "3:4", "count": 1, "nsfw": "no", "tags": "jail warden, clean"}
        req = urllib.request.Request(SERVER + "/api/admin/media/generate", data=json.dumps(job).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                res = json.loads(r.read().decode("utf-8"))
        except Exception as e:                      # the Pi is off, or Admin asked for a password
            res = {"ok": False, "error": str(e)}
        print("{:20} {}".format(cid, res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
        ok += bool(res.get("ok"))
    print()
    print("{} of {} jobs queued. Watch them in Admin > Media Library (jobs).".format(ok, len(todo)))
    return 0 if ok == len(todo) else 1


if __name__ == "__main__":
    sys.exit(main())
