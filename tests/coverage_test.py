"""Content Coverage Auditor (coverage.py): gaps are found, graded and counted from a made-up library.
Run:  python tests/coverage_test.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config    # noqa: E402
import coverage  # noqa: E402
import media     # noqa: E402

cfg = config.defaults()
PORT = next(iter(cfg["ports"]))
N = [0]


def pic(kind, subject, roles=(), nsfw=False, tags=(), enabled=True, url=""):
    N[0] += 1
    return {"id": "m{:010x}".format(N[0]), "url": url or "/media/t{}.png".format(N[0]), "type": "image", "kind": kind,
            "subject": subject, "roles": list(roles), "tags": list(tags), "nsfw": nsfw, "enabled": enabled}


def run(items, gone=(), sound=((), {}, ()), signs=None, harbours=None):
    return coverage.build(cfg, {"items": items}, exists=lambda url: url not in gone, sound=sound,
                          signs=signs or coverage._blank_signs(), harbours=harbours or {})


def row(report, group, subject):
    return next(r for g in report["groups"] if g["id"] == group for r in g["rows"] if r["subject"] == subject)


def roles(cell):
    return {g["role"]: g["level"] for g in cell["gaps"]}


# Every role the Media Library defines for an audited kind is placed in RULES.
assert coverage.unclassified() == [], coverage.unclassified()
for moment in coverage.MOMENTS:
    assert any(moment == r for r, _ in media.KINDS["scene"]["roles"]), moment

# An empty library: every must-have is critical, and nothing is double-counted in the clean column.
empty = run([])
bosun = row(empty, "personas", "bosun")
assert bosun["cells"]["required"]["level"] == "critical"
assert roles(bosun["cells"]["required"])["portrait"] == "critical"
assert bosun["cells"]["clean"]["level"] == "ok" and bosun["cells"]["adult"]["level"] == "ok"
assert [c for c, _ in coverage.COLUMNS] == list(bosun["cells"]), "every row has every column, in order"
assert row(empty, "ports", PORT)["cells"]["required"]["level"] == "critical"
assert row(empty, "events", "storm")["cells"]["required"]["level"] == "critical"
assert row(empty, "events", "typhoon")["cells"]["required"]["level"] == "optional"     # any picture will do
assert row(empty, "events", "storm")["cells"]["adult"]["level"] == "na"
assert not [r for r in empty["groups"][2]["rows"] if r["subject"] == "holding_nsfw"], "held pictures are not audited"

# Only an adult portrait: fine with NSFW on, nothing to show while family-friendly.
r = row(run([pic("persona", "bosun", ["portrait"], nsfw=True)]), "personas", "bosun")
assert "portrait" not in roles(r["cells"]["required"])
assert roles(r["cells"]["clean"]) == {"portrait": "critical"}, r["cells"]["clean"]
assert r["cells"]["adult"]["level"] == "ok"

# An adult portrait and a clean speaking picture: family-friendly shows the stand-in, so only optional.
r = row(run([pic("persona", "bosun", ["portrait"], nsfw=True), pic("persona", "bosun", ["speaking"])]), "personas", "bosun")
assert roles(r["cells"]["clean"])["portrait"] == "optional"
assert r["cells"]["clean"]["level"] == "optional"

# A clean portrait only: no adult look yet (optional), moods missing (optional), nothing critical.
r = row(run([pic("persona", "bosun", ["portrait"])]), "personas", "bosun")
assert r["cells"]["required"]["level"] == "optional" and "happy" in roles(r["cells"]["required"])
assert roles(r["cells"]["adult"]) == {"portrait": "optional"}

# A picture filed under no role fits every role.
r = row(run([pic("persona", "bosun"), pic("persona", "bosun", nsfw=True)]), "personas", "bosun")
assert all(c["level"] in ("ok", "na") for c in r["cells"].values()), r

# A wallpaper is made for one slot: it is never her portrait, and never a stand-in.
r = row(run([pic("persona", "bosun", ["wallpaper"])]), "personas", "bosun")
assert roles(r["cells"]["required"])["portrait"] == "critical"
r = row(run([pic("persona", "bosun", tags=["masthead-1"])]), "personas", "bosun")
assert roles(r["cells"]["required"])["portrait"] == "critical"

# Switched off, or the file gone from disk: as good as not there.
lost = pic("persona", "bosun", ["portrait"])
assert row(run([lost], gone={lost["url"]}), "personas", "bosun")["cells"]["required"]["level"] == "critical"
off = pic("persona", "bosun", ["portrait"], enabled=False)
assert row(run([off]), "personas", "bosun")["cells"]["required"]["level"] == "critical"

# A port with only its banner: the women behind the counters fall back to the banner (optional).
r = row(run([pic("port", PORT, ["banner"])]), "ports", PORT)
got = roles(r["cells"]["required"])
assert "banner" not in got and got["keeper"] == "optional" and got["taxlady"] == "optional"
assert r["cells"]["required"]["level"] == "optional"
assert not any(role.startswith("mayor_") and role not in coverage.RULES["port"] for role in got)   # rank sets are not audited

# A sea battle needs every moment; one picture with no role covers all ten.
r = row(run([pic("scene", "seafight_lord", ["sighting"])]), "events", "seafight_lord")
assert r["cells"]["required"]["level"] == "critical" and "sighting" not in roles(r["cells"]["required"])
r = row(run([pic("scene", "seafight_lord")]), "events", "seafight_lord")
assert r["cells"]["required"]["level"] == "ok"

# A Brand role played by another cast member is judged on her pictures.
cfg["brand"]["lender_cast"] = "bosun"
r = row(run([pic("persona", "bosun", ["portrait"])]), "personas", "lender")
assert "portrait" not in roles(r["cells"]["required"])
cfg["brand"]["lender_cast"] = "lender"

def line(key, twin=True, same=False, flags=(), retired=False):
    return {"key": key, "twin": twin, "same": same, "flags": list(flags), "retired": retired}


def bank(owner, lines, kind="spoken", who=""):
    return {"id": owner, "owner": owner, "who": who or owner, "kind": kind, "lines": lines}


# Voice: a missing or withdrawn voice is critical; a shared one is only a note.
voices = [{"character": "bosun", "voice_id": "", "problem": "none", "detail": "No voice set."},
          {"character": "crier", "voice_id": "A", "problem": "shared", "detail": "Also used by mayor."},
          {"character": "mayor", "voice_id": "B", "problem": "gone", "detail": "x"}]
rep = run([], sound=(voices, {}, ()))
assert roles(row(rep, "personas", "bosun")["cells"]["voice"]) == {"none": "critical"}
assert row(rep, "personas", "mayor")["cells"]["voice"]["level"] == "critical"
crier = row(rep, "personas", "crier")["cells"]["voice"]
assert crier["level"] == "ok" and crier["notes"] == ["Also used by mayor."]
assert row(rep, "ports", PORT)["cells"]["voice"]["level"] == "na"
assert row(rep, "events", "storm")["cells"]["clips"]["level"] == "na"

# Clips: unrecorded and out-of-date clips are optional, one cell however many there are.
rep = run([], sound=((), {"bosun": {"clips": 9, "missing": 3, "stale": 1}, "crier": {"clips": 4, "missing": 0, "stale": 0}}, ()))
cell = row(rep, "personas", "bosun")["cells"]["clips"]
assert cell["level"] == "optional" and cell["have"] == 9 and roles(cell) == {"missing": "optional", "stale": "optional"}
assert "3 lines" in cell["gaps"][0]["text"] and "1 clip " in cell["gaps"][1]["text"]
assert row(rep, "personas", "crier")["cells"]["clips"]["level"] == "ok"

# Wording: a spoken line with no clean version is critical; a retired one is not counted; a written story
# line is optional; a shared officers' bank gives each line to the officer named in its key.
OFFICER = cfg["ports"][PORT]["officer"]
books = [bank("bosun", [line("l.a.0"), line("l.a.1", twin=False), line("l.a.2", twin=False, retired=True)]),
         bank("crier", [line("n.a.0", same=True), line("n.a.1", flags=["fields"])]),
         bank("officers", [line("l.welcome." + OFFICER, twin=False), line("l.welcome.nobody", twin=False)], who="taxlady"),
         bank("story:storm", [line("storm.a.0", twin=False), line("storm.a.1")], kind="written")]
rep = run([], sound=((), {}, books))
cell = row(rep, "personas", "bosun")["cells"]["wording"]
assert roles(cell) == {"no_clean": "critical"} and cell["have"] == 2 and cell["gaps"][0]["text"].startswith("1 spoken line has")
assert roles(row(rep, "personas", "crier")["cells"]["wording"]) == {"fields": "critical", "same": "optional"}
assert roles(row(rep, "personas", OFFICER)["cells"]["wording"]) == {"no_clean": "critical"}
assert row(rep, "personas", "taxlady")["cells"]["wording"]["have"] == 1       # the line that names no officer is hers
assert roles(row(rep, "events", "storm")["cells"]["wording"]) == {"no_clean": "optional"}
assert row(rep, "events", "typhoon")["cells"]["wording"]["level"] == "na"
assert row(rep, "ports", PORT)["cells"]["wording"]["level"] == "na"

# Table: a port with no harbour painting is optional; one whose painting is not in the library is critical.
banner = pic("port", PORT, ["banner"])
assert roles(row(run([banner]), "ports", PORT)["cells"]["table"]) == {"harbour": "optional"}
assert row(run([banner], harbours={PORT: {"mediaId": banner["id"]}}), "ports", PORT)["cells"]["table"]["level"] == "ok"
assert roles(row(run([banner], harbours={PORT: {"mediaId": "m0000000000"}}), "ports", PORT)["cells"]["table"]) == {"harbour_art": "critical"}
assert row(run([]), "personas", "bosun")["cells"]["table"]["level"] == "na"
# An event the Game Master speaks to needs a line in his bank; the Table's own row answers for the ship pieces.
assert roles(row(run([]), "events", "storm")["cells"]["table"]) == {"gm_line": "optional"}
rep = run([], sound=((), {}, [dict(bank("gamemaster", [line("gm.storm.0")]), id="gm.storm")]))
assert row(rep, "events", "storm")["cells"]["table"]["level"] == "ok"
assert row(rep, "events", "typhoon")["cells"]["table"]["level"] == "na"
SHIP = next(iter(cfg["ships"]))
assert "topdown" in roles(row(run([pic("ship", SHIP, ["card"])]), "events", "table_cloth")["cells"]["table"])
every = [pic("ship", key, ["topdown"]) for key, _ in media.subjects(cfg)["ship"]]
assert row(run(every), "events", "table_cloth")["cells"]["table"]["level"] == "ok"

# Phone: a sign-off holds until the screen's files change. Never critical.
assert roles(row(run([]), "events", "storm")["cells"]["phone"]) == {"unchecked": "optional"}
good = dict(coverage._blank_signs(), phone={"storm": {"at": 1, "print": coverage.screen_print("storm")}})
assert coverage.screen_print("storm") and row(run([], signs=good), "events", "storm")["cells"]["phone"]["level"] == "ok"
old = dict(coverage._blank_signs(), phone={"storm": {"at": 1, "print": "an older fingerprint"}})
assert roles(row(run([], signs=old), "events", "storm")["cells"]["phone"]) == {"changed": "optional"}
assert row(run([]), "events", "typhoon")["cells"]["phone"]["level"] == "na"
# The screens with no scene of their own are rows too.
jail = row(run([]), "events", "jail")
assert jail["cells"]["required"]["level"] == "na" and jail["cells"]["phone"]["level"] == "optional"
for name, files in coverage.PHONE_SCREENS.items():
    assert coverage.screen_print(name), "a phone screen file is missing: {} {}".format(name, files)

# Waiving a gap takes it out of the count and keeps it on the cell with its note.
key = coverage.gap_key("persona", "bosun", "required", "portrait")
waived = dict(coverage._blank_signs(), waived={key: {"at": 5, "note": "She is never shown."}})
before, after = run([]), run([], signs=waived)
cell = row(after, "personas", "bosun")["cells"]["required"]
assert "portrait" not in roles(cell) and cell["level"] == "optional"
assert cell["waived"][0]["note"] == "She is never shown." and after["totals"]["waived"] == 1
assert after["totals"]["critical"] == before["totals"]["critical"] - 1

# The store: sign() writes, refuses nonsense, and reads back.
import tempfile  # noqa: E402
coverage.SIGN_FILE = os.path.join(tempfile.mkdtemp(), "coverage_signoffs.json")
assert coverage.load_signs() == coverage._blank_signs()
gap = {"kind": "persona", "subject": "bosun", "col": "required", "role": "portrait"}
for bad in (("waive", gap), ("waive", dict(gap, col="nonsense", note="x")), ("phone", {"subject": "typhoon"}), ("explode", {})):
    try:
        coverage.sign(*bad)
        raise AssertionError("should have been refused: {}".format(bad))
    except coverage.CoverageError:
        pass
coverage.sign("waive", dict(gap, note="  She is never shown.  "))
coverage.sign("phone", {"subject": "storm"})
saved = coverage.load_signs()
assert saved["waived"][key]["note"] == "She is never shown." and saved["phone"]["storm"]["print"] == coverage.screen_print("storm")
coverage.sign("unwaive", gap)
coverage.sign("unphone", {"subject": "storm"})
assert coverage.load_signs() == coverage._blank_signs()

# The headline counts cells, not pictures.
report = run([])
cells = [c for g in report["groups"] for x in g["rows"] for c in x["cells"].values()]
assert sum(report["totals"].values()) == len(cells)
assert report["totals"]["critical"] == sum(1 for c in cells if c["level"] == "critical")
assert report["headline"] == "{} critical gaps, {} optional gaps".format(report["totals"]["critical"], report["totals"]["optional"])

print("coverage_test: ok")
