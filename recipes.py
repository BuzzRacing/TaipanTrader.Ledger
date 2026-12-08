"""Media recipes: saved "fill to target" batches for Admin > Media Library (Anthony, 21 Nov 2026).

A recipe says what to fill (a kind, some subjects, some roles), how to count it (per subject or per subject and role),
and the target (for pairs: N clean + N NSFW; for plain pictures: N). The Media Library page counts what is filed
and still queued, previews the shortfall and queues only that. Recipes live in config/media_recipes.json, so they are
the same from every browser and survive a restart. config/ is not touched by Deploy_To_Pi.bat.

An EXACT recipe ("exact": true, Anthony, 26 Nov 2026) does no counting at all: it does not look at what is filed or
waiting, finds no gaps and fills no holes. Every time it runs it queues exactly the numbers on its sliders for each
subject (and role) it covers, so running it twice makes twice as many.
"""
import json
import os
import re
import threading

import group_shot
import recipe_scenes

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "config", "media_recipes.json")
LOCK = threading.Lock()
KEY = re.compile(r"^[a-z0-9_]{1,40}$")
MOMENTS = ["sighting", "broadside", "enemy_hit", "we_are_hit", "ship_lost", "boarding", "got_away", "retreat",
           "victory", "defeat"]

STARTERS = [
    {"id": "starter_portwomen", "name": "Port women: 1 clean + 5 NSFW each", "kind": "port", "subjects": [],
     "roles": ["keeper", "shipmaster", "mayor", "taxlady"], "by": "role", "mode": "pairs", "clean": 1, "nsfw": 5,
     "count": 3, "mood": "", "pose": True, "tag": "port-women"},
    {"id": "starter_battle", "name": "Sea battle moments: 3 each", "kind": "scene",
     "subjects": ["seafight_pirates", "seafight_lord"], "roles": MOMENTS, "by": "role", "mode": "plain",
     "clean": 1, "nsfw": 0, "count": 3, "mood": "", "pose": True, "tag": "battle-moments"},
    # The tax-lady desk tells and the weather pictures, as recipes (24 Nov 2026). Prompts come from recipe_scenes.py, which
    # runs the same code as the Queue_TaxLady_*_Pairs.bat and Queue_Weather_*.bat files. The roles are recipe_scenes' own
    # names for each exact picture; only an officer (or the crier) has prompts for them, so the others are skipped.
    {"id": "tax_desk_faces", "name": "Port Authority desk tells: 1 clean + 1 NSFW each", "kind": "persona",
     "subjects": [], "roles": recipe_scenes.TAX_ENTRY_ROLES, "by": "role", "mode": "pairs", "clean": 1, "nsfw": 1,
     "count": 1, "mood": "", "pose": False, "tag": "tax-desk"},
    {"id": "weather_nude_looks", "name": "Newspaper weather NSFW: nude, 4 poses each weather", "kind": "persona",
     "subjects": ["crier"], "roles": recipe_scenes.WEATHER_NUDE_ROLES, "by": "role", "mode": "pairs", "clean": 0,
     "nsfw": 4, "count": 1, "mood": "", "pose": True, "tag": "weather"},
    {"id": "weather_topless_looks", "name": "Newspaper weather NSFW: topless, 5 poses each weather", "kind": "persona",
     "subjects": ["crier"], "roles": recipe_scenes.WEATHER_TOPLESS_ROLES, "by": "role", "mode": "pairs", "clean": 0,
     "nsfw": 5, "count": 1, "mood": "", "pose": True, "tag": "weather"},
    {"id": "weather_clean_looks", "name": "Newspaper weather clean: 5 poses each weather", "kind": "persona",
     "subjects": ["crier"], "roles": recipe_scenes.WEATHER_CLEAN_ROLES, "by": "role", "mode": "pairs", "clean": 5,
     "nsfw": 0, "count": 1, "mood": "", "pose": True, "tag": "weather"},
    # Exact count (26 Nov 2026): no gap-finding. Queues precisely the clean and NSFW numbers set here for every subject and
    # role picked, on every run. Pick the subjects and the numbers in Recipes, then Queue.
    {"id": "exact_count", "name": "Exact count: make exactly N clean + N NSFW (no gap fill)", "kind": "persona",
     "subjects": [], "roles": [], "by": "subject", "mode": "pairs", "clean": 1, "nsfw": 1, "count": 1, "mood": "",
     "pose": True, "tag": "exact-count", "exact": True},
    {"id": "rot_cargo_looks", "name": "Rotten cargo (choose who): 2 clean + 2 NSFW each cargo", "kind": "persona",
     "subjects": ["narrator"], "roles": recipe_scenes.ROT_ROLES, "by": "role", "mode": "pairs", "clean": 2, "nsfw": 2,
     "count": 1, "mood": "", "pose": True, "tag": "rot"},
    {"id": "powder_pick_looks", "name": "Pick button poses (choose who): 3 clean + 3 NSFW each", "kind": "persona",
     "subjects": ["bosun"], "roles": recipe_scenes.PICK_ROLES, "by": "role", "mode": "pairs", "clean": 3, "nsfw": 3,
     "count": 1, "mood": "", "pose": True, "tag": "pick-button"},
    # The Voyage Chronicle's own look (28 Nov 2026): what Queue_Voyage_End_Pictures.bat paints.
    {"id": "voyage_end_looks", "name": "Voyage Chronicle: voyage's end, 1 clean + 1 NSFW each place", "kind": "persona",
     "subjects": [], "roles": recipe_scenes.CHRON_ROLES, "by": "role", "mode": "pairs", "clean": 1, "nsfw": 1,
     "count": 1, "mood": "", "pose": False, "tag": "voyage-end"},
    # The Chronicle's last picture (28 Nov 2026, group_shot.py): the chosen women together on the dock. Exact count,
    # because a change of cast is a new picture however many are already filed.
    {"id": "finale_group_shot", "name": "Voyage Chronicle: the poster paintings (wide + phone)", "kind": "scene",
     "subjects": ["finale", "finale_tall"], "roles": ["event"], "by": "subject", "mode": "pairs", "exact": True, "clean": 1,
     "nsfw": 1, "count": 1, "mood": "", "pose": False, "tag": "chronicle-finale",
     "cast": ["narrator", "bosun", "comprador", "banker"]},
    # Harbor Activity's closing company pictures (8 Dec 2026, group_shot.STATS): the page picks a version at random,
    # then one of its pictures. Exact count, like the poster.
] + [
    {"id": "stats_group_" + version, "name": "Harbor Activity: " + group_shot.SAYS[version] + " (wide + phone)",
     "kind": "scene", "subjects": ["stats_" + version, "stats_{}_tall".format(version)], "roles": ["event"],
     "by": "subject", "mode": "pairs", "exact": True, "clean": 1, "nsfw": 1, "count": 1, "mood": "", "pose": False,
     "tag": "stats-" + version, "cast": list(scene["cast"])}
    for version, scene in group_shot.STATS.items()
] + [
    # The Manual's empty mood slots (28 Nov 2026), word for word. Exact count: every run paints this many again.
    {"id": "manual_mood_looks", "name": "Manual mood pictures: 1 clean + 1 NSFW each mood", "kind": "persona",
     "subjects": [], "roles": recipe_scenes.MOOD_ROLES, "by": "role", "mode": "pairs", "exact": True, "clean": 1,
     "nsfw": 1, "count": 1, "mood": "", "pose": True, "tag": "manual-moods"},
    {"id": "starter_persona", "name": "Cast top-up: 2 clean + 2 NSFW each", "kind": "persona", "subjects": [],
     "roles": [], "by": "subject", "mode": "pairs", "clean": 2, "nsfw": 2, "count": 3, "mood": "", "pose": True,
     "tag": "cast-topup"},
]

# Starters added after a game's recipes were first saved. load() appends each one once; a recipe the user deletes later
# stays deleted (the file keeps a "seeded" list of the ones already offered).
ADDED = ["exact_count", "rot_cargo_looks", "powder_pick_looks", "voyage_end_looks", "finale_group_shot",
         "manual_mood_looks", "stats_group_backstage", "stats_group_dock", "stats_group_lunch"]


# Starter names that changed when these recipes learned to paint anyone. A name the user typed is left alone.
RENAMED = {"rot_cargo_looks": "Rotten cargo: First Mate, 2 clean + 2 NSFW each cargo",
           "powder_pick_looks": "Powder's pick button: 3 clean + 3 NSFW each pose"}


def _num(v, lo, hi, dflt):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return dflt


def _keys(v, limit=300):
    return [x for x in (v or []) if isinstance(x, str) and KEY.match(x)][:limit]


# A recipe's own extra tags to require on top of role, comma-separated and free-form (tags can have spaces,
# e.g. "mood hungry"), unlike the single "tag" slug stamped onto pictures the recipe makes.
def _tag_list_str(v, limit=400):
    parts = [re.sub(r"[^a-z0-9 _-]", "", p.strip().lower())[:40] for p in str(v or "")[:limit].split(",")]
    return ", ".join(p for p in parts if p)[:limit]


def clean_one(r):
    if not isinstance(r, dict):
        return None
    rid = str(r.get("id") or "")
    if not re.match(r"^[A-Za-z0-9_-]{1,40}$", rid):
        return None
    return {
        "id": rid,
        "name": str(r.get("name") or "Recipe").strip()[:80] or "Recipe",
        "kind": str(r.get("kind") or "persona")[:20],
        "subjects": _keys(r.get("subjects")),
        "roles": _keys(r.get("roles"), 60),
        "matchTags": _tag_list_str(r.get("matchTags")),
        "by": "role" if r.get("by") == "role" else "subject",
        "mode": "plain" if r.get("mode") == "plain" else "pairs",
        "exact": bool(r.get("exact", False)),
        "clean": _num(r.get("clean"), 0, 500 if r.get("exact") else 10, 1),
        "nsfw": _num(r.get("nsfw"), 0, 500 if r.get("exact") else 20, 5),
        "count": _num(r.get("count"), 0, 500 if r.get("exact") else 20, 3),
        "mood": str(r.get("mood") or "").strip()[:400],
        "pose": bool(r.get("pose", True)),
        "cast": _keys(r.get("cast"), 6),
        "tag": re.sub(r"[^a-z0-9_-]", "", str(r.get("tag") or "").lower())[:40],
        "last_run": str(r.get("last_run") or "")[:30],
        "last_made": _num(r.get("last_made"), 0, 100000, 0),
    }


def _write(recipes, seeded):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"recipes": recipes, "seeded": sorted(set(seeded))}, f, indent=1, ensure_ascii=False)
    os.replace(tmp, PATH)


def load():
    with LOCK:
        try:
            with open(PATH, encoding="utf-8") as f:
                data = json.load(f)
            out = [c for c in (clean_one(r) for r in data.get("recipes", [])) if c]
            seeded = [x for x in data.get("seeded", []) if isinstance(x, str)]
            for r in out:           # the group shot became two paintings, wide and phone (28 Nov 2026)
                if r["id"] == "finale_group_shot" and r["subjects"] == ["finale"]:
                    r["subjects"] = ["finale", "finale_tall"]
                    r["name"] = next(s["name"] for s in STARTERS if s["id"] == r["id"])
            for r in out:
                if r["name"] == RENAMED.get(r["id"]):
                    r["name"] = next(s["name"] for s in STARTERS if s["id"] == r["id"])
            if any(x not in seeded for x in ADDED):
                have = {r["id"] for r in out}
                out += [clean_one(s) for s in STARTERS if s["id"] in ADDED and s["id"] not in seeded and s["id"] not in have]
                try:
                    _write(out, seeded + ADDED)
                except OSError as ex:
                    print("recipes: could not save the new starter recipes:", ex)
            return out
        except (OSError, ValueError, AttributeError):
            return [clean_one(r) for r in STARTERS]


def save(recipes):
    out, seen = [], set()
    for r in (recipes or [])[:100]:
        c = clean_one(r)
        if c and c["id"] not in seen:
            seen.add(c["id"])
            out.append(c)
    with LOCK:
        try:
            with open(PATH, encoding="utf-8") as f:
                seeded = [x for x in json.load(f).get("seeded", []) if isinstance(x, str)]
        except (OSError, ValueError, AttributeError):
            seeded = []
        _write(out, seeded + ADDED)
    return out
