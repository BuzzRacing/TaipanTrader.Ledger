"""The data behind Admin > Needs Attention (web/attention.js): one row for each kind of thing waiting on you.

Read only. A row with nothing in it is left out. Art gaps are not worked out here: the recipe counting lives in
web/media-admin.js, and the page adds those rows itself so the two can never disagree."""
import time
import traceback

import config
import dialogue_report
import media
import picture_use
import voice
import voiceclips
import voicelib

SAMPLES = 4
# Overworked: shown this often, with no more than this many pictures to choose from. Only kinds where variety is
# the point; a cargo icon or the browser mark is meant to be the same one every time.
BUSY, THIN = 20, 2
VARIED = ("persona", "captain", "port", "scene")
# A line is only worth calling unused once this many games have had a chance to say it.
NEVER_AFTER = 5


def _plural(n, one, many=""):
    return one if n == 1 else (many or one + "s")


def _row(rid, group, title, count, detail, section, link, samples=(), show=None):
    return {"id": rid, "group": group, "title": title, "count": count, "detail": detail, "section": section,
            "link": link, "show": show or {}, "samples": list(samples)[:SAMPLES]}


def _name(subjects, kind, subject):
    for key, label in subjects.get(kind) or []:
        if key == subject:
            return label
    return subject or kind


def _pic(subjects, it):
    return {"label": it.get("title") or _name(subjects, it["kind"], it["subject"]), "item": it["id"],
            "img": it["url"] if it["type"] == "image" and media._exists(it["url"]) else ""}


def _live(cfg):
    """The library without held pictures (media.HELD): nothing about them ever needs you."""
    return [i for i in media.load(cfg)["items"] if not media.is_held(i)]


def _pictures(cfg):
    items = _live(cfg)
    subjects = media.subjects(cfg)
    rows = []
    newest = sorted(items, key=lambda i: str(i.get("added") or ""), reverse=True)

    gone = [i for i in newest if i["enabled"] and not media._exists(i["url"])]
    if gone:
        rows.append(_row("missing_files", "Pictures", "Files missing from disk", len(gone),
                         "Switched on in the Media Library, but the file is not there.", "media", "Open the first",
                         [_pic(subjects, i) for i in gone], {"item": gone[0]["id"]}))

    review = [i for i in newest if not i["reviewed"]]
    if review:
        clips = sum(i["type"] == "video" for i in review)
        pics = len(review) - clips
        rows.append(_row("review", "Pictures", "Waiting for your review", len(review),
                         "{} {} and {} {} you have not passed yet.".format(
                             pics, _plural(pics, "picture"), clips, _plural(clips, "clip")),
                         "media", "Review them", [_pic(subjects, i) for i in review], {"review": True}))

    # The same test as the Media Library's Coverage & gaps list, so the two counts match.
    groups = {}
    for i in newest:
        if i["type"] == "image" and i["subject"] and media._exists(i["url"]):
            groups.setdefault((i["kind"], i["subject"]), []).append(i)
    bare = [g for g in groups.values()
            if any(i["nsfw"] for i in g) and not any(not i["nsfw"] or "clean" in i["tags"] for i in g)]
    bare.sort(key=len, reverse=True)
    if bare:
        rows.append(_row("family", "Pictures", "No family-friendly picture", len(bare),
                         "{} with only NSFW pictures. They vanish when family-friendly is on.".format(
                             _plural(len(bare), "A subject", "Subjects")),
                         "media", "Coverage & gaps",
                         [dict(_pic(subjects, g[0]), label=_name(subjects, g[0]["kind"], g[0]["subject"])) for g in bare],
                         {"coverage": True}))

    slots = media.slot_status(cfg)
    changed = [key for key, s in slots.items() if s["file_changed"]]
    if changed:
        rows.append(_row("slots", "Pictures", "Graphics files changed on disk", len(changed),
                         "A file behind a Graphics slot was replaced after the slot was set.", "graphics",
                         "Open Graphics", [{"label": k.replace(":", ": ")} for k in changed]))
    return rows


def _use(cfg):
    """Rows from the picture counter (picture_use.py, the /pictures page)."""
    report = picture_use.report(0)
    items = _live(cfg)
    subjects = media.subjects(cfg)
    rows = []

    stray = [x for x in report["top"] if not x["id"] and x["url"].startswith(("/media/", "/uploads/"))
             and media._exists(x["url"])]
    if stray:
        rows.append(_row("stray", "Pictures", "Shown but not in the library", len(stray),
                         "Files the game has served that the Media Library does not list. Scan in the library files them.",
                         "media", "Open Media Library",
                         [{"label": "{} (shown {} {})".format(x["url"], x["n"], _plural(x["n"], "time"))} for x in stray]))

    pool = {}
    for i in items:
        if i["enabled"] and i["type"] == "image" and media._exists(i["url"]):
            for role in i["roles"]:
                pool[(i["kind"], i["subject"], role)] = pool.get((i["kind"], i["subject"], role), 0) + 1
    queued = {(j["kind"], j["subject"], role) for j in media.JOBS.list()
              if j["status"] in ("waiting", "running", "cancelling") and j.get("type") != "video" for role in j["roles"]}
    by_id = {i["id"]: i for i in items}
    slots = {}
    for x in report["top"]:                              # most shown first
        it = by_id.get(x["id"])
        if x["n"] < BUSY or not it or it["kind"] not in VARIED or not it["subject"] or it["type"] != "image":
            continue
        keys = [(it["kind"], it["subject"], role) for role in it["roles"] if role != "icon"]
        # A picture that also serves a well-stocked role is not the only thing standing in.
        if not keys or any(pool.get(k, 0) > THIN for k in keys) or not it["enabled"]:
            continue
        for k in keys:
            if k not in queued and k not in slots:
                slots[k] = {"kind": k[0], "subject": k[1], "role": k[2], "n": x["n"], "item": it["id"],
                            "nsfw": bool(it["nsfw"] and "clean" not in it["tags"])}
    if slots:
        busiest = list(slots.values())
        since = time.strftime("%d %b", time.localtime(report["since"])).lstrip("0")
        rows.append(_row("overworked", "Pictures", "Overworked pictures", len(busiest),
                         "Roles with only one or two pictures, one of them fetched {} times or more since {}.".format(
                             BUSY, since), "media", "Open the busiest",
                         [dict(_pic(subjects, by_id[s["item"]]),
                               label="{}, {}: {} times".format(_name(subjects, s["kind"], s["subject"]), s["role"], s["n"]))
                          for s in busiest], {"item": busiest[0]["item"]}))
        rows[-1]["slots"] = busiest
    return rows


def _dialogue(cfg):
    """Rows from Voices > Dialogue Results, counted the way that page counts them."""
    data = dialogue_report.build(cfg, config.load_lang("en"))
    if not data["ok"]:
        raise RuntimeError(data["error"])
    lines = data["lines"]
    shown, heard = {}, {}
    for event in data["events"]:
        i = event[2]
        shown[i] = shown.get(i, 0) + event[-2]
        heard[i] = heard.get(i, 0) + event[-1]
    live = [(i, x) for i, x in enumerate(lines) if not x["re"]]
    rows = []

    def say(found):
        return [{"label": "{}: {}{}".format(x["o"], x["t"], " (your note: {})".format(x["note"]) if x["note"] else "")}
                for x in found]

    for mark, title in (("rework", "Lines marked Rework"), ("cut", "Lines marked Cut")):
        found = [x for _i, x in live if x["mark"] == mark and not x["mark_old"]]
        if found:
            rows.append(_row("mark_" + mark, "Dialogue", title, len(found),
                             "You marked these and the wording is still the same.", "dreport", "Show them", say(found),
                             {"mark": mark, "kind": ""}))

    unheard = [x for i, x in live if x["sp"] and shown.get(i) and not heard.get(i)]
    if unheard:
        rows.append(_row("unheard", "Dialogue", "Delivered but never heard", len(unheard),
                         "Shown to a player, but no screen spoke it: no clip, voice off, or the voice failing.",
                         "dreport", "Show them", say(unheard), {"outcome": "shown"}))

    games = sum(1 for g in data["games"] if g)
    unused = [x for i, x in live if x["sp"] and not shown.get(i) and not heard.get(i)]
    if unused and games >= NEVER_AFTER:
        rows.append(_row("unused", "Dialogue", "Spoken lines never used", len(unused),
                         "Not delivered or heard in {} games. For information.".format(games), "dreport", "Show them",
                         say(unused), {"outcome": "never"}))
        rows[-1]["info"] = True
    return rows


def _queue(cfg):
    subjects = media.subjects(cfg)
    jobs = [j for j in media.JOBS.list() if not media.is_held(j)]
    rows = []
    failed = [j for j in jobs if media.is_failed(j)]
    if failed:
        samples = [{"label": "{}: {}".format(_name(subjects, j["kind"], j["subject"]),
                                             j.get("error") or "no reason recorded")} for j in failed]
        dead = sum(bool(media.redo_blocker(j)) for j in failed)
        detail = "Jobs that painted nothing, or only part of what was asked."
        if dead:
            detail += " {} cannot be redone: the source picture is gone.".format(dead)
        rows.append(_row("failed_jobs", "Render queue", "Failed render jobs", len(failed), detail, "media",
                         "Open the queue", samples, {"jobs": True, "failed": True}))
        rows[-1].update(redo=len(failed) - dead, dead=dead)
    lanes = media.JOBS.summary()["lanes"]
    for lane, s in lanes.items():
        if s["paused"]:
            rows.append(_row("paused_" + lane, "Render queue", "The {} queue is paused".format(lane), s["waiting"],
                             "{} {} waiting. Nothing in this lane renders until you resume it.".format(
                                 s["waiting"], _plural(s["waiting"], "job")),
                             "media", "Open the queue", (), {"jobs": True}))
    return rows


def _voice(cfg, text):
    rows = []
    chars = cfg.get("characters") or {}

    def who(cid):
        return (chars.get(cid) or {}).get("name") or cid or "Not placed"

    if not voice.key_status()["has_key"]:
        rows.append(_row("voice_key", "Voices", "No Inworld voice key", 1,
                         "New lines cannot be recorded without it.", "cast", "Cast & Voices"))

    view = voiceclips.view(cfg, text)
    live = [c for c in view["clips"] if not c["binned"]]

    def lines(found):
        return [{"label": "{}: {}".format(who(c["persona"]), c["text"])} for c in found]

    if view["missing"]:
        n = len(view["missing"])
        chars_needed = sum(m["chars"] for m in view["missing"])
        price = view.get("price_per_1k") or 0
        cost = " About ${:.2f} to record.".format(chars_needed * price / 1000.0) if price else ""
        rows.append(_row("voice_missing", "Voices", "Lines with no voice clip", n,
                         "{:,} characters of fixed wording nobody has recorded.{}".format(chars_needed, cost),
                         "clips", "Show them", lines(view["missing"]), {"view": "missing"}))
        if voice.key_status()["has_key"]:
            rows[-1].update(keys=[m["key"] for m in view["missing"]], chars=chars_needed,
                            cost=round(chars_needed * price / 1000.0, 2))
    redo = [c for c in live if c["redo"]]
    if redo:
        rows.append(_row("voice_redo", "Voices", "Clips you marked Redo", len(redo),
                         "Waiting to be recorded again.", "clips", "Show them", lines(redo), {"redo": True}))
    stale = [c for c in live if c["status"] == "stale"]
    if stale:
        rows.append(_row("voice_stale", "Voices", "Clips out of date", len(stale),
                         "The voice, speed, delivery or wording changed since they were recorded.", "clips",
                         "Show them", lines(stale), {"status": "stale"}))

    found = [p for p in voicelib.check_cast(chars) if p["problem"] in ("gone", "unknown", "none")]
    if found:
        rows.append(_row("casting", "Voices", "Casting problems", len(found),
                         "Characters with no voice, or a voice that is not available.", "cast", "Cast & Voices",
                         [{"label": "{}: {}".format(who(p["character"]), p["detail"])} for p in found]))
    return rows


def _rules(cfg):
    gaps = config.tier_gaps(cfg)
    if not gaps:
        return []
    ports = cfg.get("ports") or {}
    return [_row("tier_gaps", "Rules", "Ports with nothing to trade", len(gaps),
                 "A captain of that rank would have no cargo to deal in there.", "ports", "Open Ports",
                 [{"label": "{}: rank tier {}".format((ports.get(p) or {}).get("name", p), t)} for p, t in gaps])]


def build(cfg, text, log=None):
    """{"ok", "rows", "errors"}. One source failing must not hide the others, so each is reported on its own."""
    rows, errors = [], []
    for label, source in (("Pictures", lambda: _pictures(cfg)), ("Picture use", lambda: _use(cfg)),
                          ("Render queue", lambda: _queue(cfg)), ("Voices", lambda: _voice(cfg, text)),
                          ("Dialogue", lambda: _dialogue(cfg)), ("Rules", lambda: _rules(cfg))):
        try:
            rows.extend(source())
        except Exception as e:
            errors.append("{} could not be checked: {}".format(label, e))
            if log:
                log("ERROR", "Needs Attention: {} failed: {}".format(label, traceback.format_exc()))
    return {"ok": True, "rows": rows, "errors": errors}
