"""Queue NSFW + clean PAIRS of persona pictures in one go (19 Nov 2026), so the image farm can crank
through a whole group while you tinker. See the project doc "SeaTrader Image Batches".

For every persona in the group, two jobs are queued from that persona's OWN cast prompt (the live
game's, so a face stays close to her profile picture):
  NSFW   her prompt + the mood + openly nude              filed NSFW,     tags "<tag>"
  clean  her prompt dressed modestly + the mood + clean   filed NOT NSFW, tags "<tag>, clean"
Family-friendly screens only ever get the clean one. A tag works as a mood anywhere the game looks
for one (the Port Authority's bored / curious / hungry tells, happy / angry rulings...).

Usage (run on BIGBOX; the Pi trusts its Admin requests):
    python tools/queue_persona_pairs.py --who officer_ --mood hungry
    python tools/queue_persona_pairs.py --who warden_,officer_hongkong --mood happy --count 2
    python tools/queue_persona_pairs.py --who officer_ --mood "laughing at a joke" --tag laughing --only clean
    python tools/queue_persona_pairs.py --who officer_ --mood hungry --dry      (print the prompts, queue nothing)
Options:
    --who      cast keys or key prefixes, comma-separated (officer_ = every Port Authority officer)
    --mood     a mood below, or your own words for her expression
    --tag      the tag filed on the pictures (default: the mood's name, or "mood")
    --roles    persona roles, comma-separated (default: the mood if it is a persona role, else "idle")
    --count    pictures per version (default 1)
    --only     nsfw or clean (default both)
    --server   default http://192.168.1.69:8765 (http://127.0.0.1:8765 for the dev server)
    --dry      print the prompts only
"""
import argparse
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_SETTINGS = os.path.join(ROOT, "config", "settings.json")
sys.path.insert(0, ROOT)
import persona_pairs
import live_sheets
from persona_pairs import nsfw_prompt, clean_prompt, split, NUDE, CLEAN_STYLE, DECENT  # noqa: F401  (kept for older callers)
try:
    import persona_prompts_v2 as pp
except ImportError:
    pp = None

# Expressions. The first five match the Media Library's own persona moods (media-admin.js PERSONA_MOODS);
# bored / curious / hungry / sad are the Port Authority's tells.
MOODS = {
    "speaking": "caught mid-sentence, lips parted, one hand raised as she makes her point",
    "happy": "a broad, triumphant, delighted smile, eyes bright, good news written all over her face",
    "angry": "narrowed eyes, jaw set, a sharp warning gesture, plainly furious at bad news",
    "sly": "a sly conspiratorial half-smile and a knowing wink, leaning in close as if sharing a secret, one finger raised to her lips",
    "idle": "a relaxed, unguarded moment, looking off to one side, lost in thought",
    "bored": "utterly bored, chin propped on one hand, heavy-lidded eyes drifting away from the papers, stifling a yawn",
    "curious": "suddenly interested, one eyebrow arched, head tilted, studying the viewer closely over the papers",
    "sad": "a wistful, wounded little pout, eyes lowered then lifting to the viewer, one hand resting over her heart "
           "beside a thin declaration, plainly disappointed to be offered less than she is due",
    "hungry": "leaning in over her desk with a hungry, predatory look, eyes lit with greed and fixed on the viewer, "
              "lips parted in a wolfish smile, as if she has just spotted a big lie in the manifest and can already "
              "taste the cargo",
}
# The bookkeeper's own looks (Queue_Bookkeeper_Pairs.bat).
MOODS.update({
    "portrait": "a slow, sultry come-hither look over her spectacles, quill resting against her lower lip",
    "ledger_happy": "a delighted, wicked smile, leaning back with the crimson ledger hugged to her chest, "
                    "as if your profits have thoroughly excited her",
    "ledger_angry": "a cool, smouldering glare over her spectacles, red quill poised to strike out a loss, lips pursed",
    "ledger_sly": "a slow sly smile and one raised eyebrow, a finger tracing down a column of figures, "
                  "as if she has found a secret in your books she means to keep",
})
PERSONA_ROLES = ("portrait", "speaking", "idle", "happy", "angry", "sly")

def cast_prompts(server):
    """Every cast member's portrait prompt: the live game's own, then config/settings.json, then this folder's cast.py.
    Reading the cast also puts its Persona Sheets in force (live_sheets.py), so prompts composed after this follow
    the cards as edited in Admin."""
    try:
        req = urllib.request.Request(server + "/api/admin/all", headers={"X-SeaTrader": "admin"})
        with urllib.request.urlopen(req, timeout=20) as r:
            chars = live_sheets.apply(json.loads(r.read().decode("utf-8"))["config"])["characters"]
        print("Cast cards from the live game at", server)
        prompts = {k: v.get("portrait_prompt") or "" for k, v in chars.items()}
        names = {k: v.get("name", k) for k, v in chars.items()}
        # Someone new in this folder's cast.py (the bookkeeper, say) that the live game has not seeded yet.
        sys.path.insert(0, ROOT)
        import cast
        for k, v in cast.CHARACTERS.items():
            if k not in prompts:
                prompts[k], names[k] = v["portrait_prompt"], v["name"]
        return prompts, names
    except Exception as e:
        try:                                    # the Pi is off: this folder's own saved settings come next
            with open(LOCAL_SETTINGS, encoding="utf-8") as f:
                chars = live_sheets.apply(json.load(f))["characters"]
            print("Could not read the live game's cast ({}); using config/settings.json".format(e))
            return ({k: v.get("portrait_prompt") or "" for k, v in chars.items()},
                    {k: v.get("name", k) for k, v in chars.items()})
        except (OSError, ValueError, KeyError, TypeError) as local_error:
            print("Could not read the live cast ({}) or config/settings.json ({}); using this folder's cast.py".format(
                e, local_error))
        sys.path.insert(0, ROOT)
        import cast
        return ({k: v["portrait_prompt"] for k, v in cast.CHARACTERS.items()},
                {k: v["name"] for k, v in cast.CHARACTERS.items()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--who", required=True)
    ap.add_argument("--mood", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--roles", default="")
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--only", choices=["nsfw", "clean"], default="")
    ap.add_argument("--server", default="http://192.168.1.69:8765")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    server = a.server.rstrip("/")
    mood = MOODS.get(a.mood, a.mood)
    tag = a.tag or (a.mood if a.mood in MOODS else "mood")
    roles = [r for r in a.roles.split(",") if r] or ([a.mood] if a.mood in PERSONA_ROLES else ["idle"])
    prompts, names = cast_prompts(server)
    keys = [w.strip() for w in a.who.split(",") if w.strip()]
    who = [cid for cid in sorted(prompts) if any(cid == k or (k.endswith("_") and cid.startswith(k)) for k in keys)]
    if not who:
        print("Nobody in the cast matches", a.who)
        return 1
    ok = total = 0
    for cid in who:
        base = prompts[cid]
        if len(base) < 20:
            print("{:20} has no portrait prompt; skipped".format(cid))
            continue
        for kind in ("nsfw", "clean"):
            if a.only and kind != a.only:
                continue
            total += 1
            prompt = nsfw_prompt(base, mood) if kind == "nsfw" else clean_prompt(base, mood)
            look = "nude" if kind == "nsfw" else "clean"
            from_sheet = bool(pp and cid in pp.LOOKS)
            if from_sheet:
                prompt = pp.build(cid, look, mood)
            job = {"kind": "persona", "subject": cid, "roles": roles, "prompt": prompt[:6000], "aspect": "3:4",
                   "count": max(1, min(8, a.count)), "nsfw": "yes" if kind == "nsfw" else "no",
                   "tags": tag if kind == "nsfw" else tag + ", clean"}
            if a.dry:
                print("\n== {} ({}) {}\n{}".format(cid, names.get(cid, ""), kind.upper(), prompt))
                ok += 1
                continue
            if from_sheet:
                del job["prompt"]
                job["selection"] = {"look": look, "mood": mood}
            req = urllib.request.Request(server + "/api/admin/media/generate", data=json.dumps(job).encode("utf-8"),
                                         headers={"Content-Type": "application/json", "X-SeaTrader": "admin"})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    res = json.loads(r.read().decode("utf-8"))
            except Exception as e:                  # the Pi is off, or Admin asked for a password
                res = {"ok": False, "error": str(e)}
            print("{:20} {:30} {:5} {}".format(cid, names.get(cid, "")[:30], kind,
                                               res.get("msg") if res.get("ok") else "FAILED: " + str(res.get("error"))))
            ok += bool(res.get("ok"))
    print()
    print("{} of {} jobs {}.".format(ok, total, "shown" if a.dry else "queued. Watch them in Admin > Media Library (jobs)"))
    return 0 if ok == total and total else 1


if __name__ == "__main__":
    sys.exit(main())
