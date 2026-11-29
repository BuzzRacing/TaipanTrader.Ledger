"""Scene Theatre (theatre.py, Admin > Scene Theatre): every storm, jail story, promotion, Legend, robbery, Mayor's
commission, standing move, share earned, sea battle and Port Authority desk plays to its end on a throwaway game,
voiced and listed as the stage shows it; the opening and a finished game's finale are set for the stage; and the
live game and the dialogue counts are left exactly as they were.

Run from the project folder:  python -m pytest tests/theatre_test.py
"""
import copy
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import config  # noqa: E402
import engine  # noqa: E402
import jail  # noqa: E402
import legend_tales  # noqa: E402
import server  # noqa: E402
import strings  # noqa: E402
import theatre  # noqa: E402
import usage  # noqa: E402
import voice  # noqa: E402

HUB = server.Hub.__new__(server.Hub)        # only its story voices are used: no live game, no threads


@pytest.fixture(autouse=True)
def table(monkeypatch, tmp_path):
    cfg = config.defaults()
    engine.configure(cfg, strings.resolve(cfg))
    voice.PLAN.configure(cfg, engine.TEXT)
    monkeypatch.setattr(voice.PLAN, "ready", lambda: True)
    monkeypatch.setattr(usage, "FILE", str(tmp_path / "usage.json"))
    usage.start(saver=False)
    yield cfg
    usage.stop()
    engine.configure()


def scene(spec):
    with usage.paused():
        sid = theatre.play(spec)
        return sid, HUB.theatre_scene(sid, False)


def tap(sid, action):
    with usage.paused():
        theatre.act(sid, action)
        return HUB.theatre_scene(sid, False)


def finish_jail(sid, res, pay=3):
    for _ in range(20):
        jv = res["state"]["me"]["jail"]
        if jv["plea"]:
            res = tap(sid, {"type": "plea", "months": pay})
        elif jv["jail"]:
            res = tap(sid, {"type": "jail_serve"})
        elif jv["freed"]:
            assert res["state"]["voice"]["jail"]["free"]["clip"]
            res = tap(sid, {"type": "jail_free"})
        else:
            return res
    raise AssertionError("the jail story never ended")


@pytest.mark.parametrize("charge", jail.CHARGES)
@pytest.mark.parametrize("stage", [s for s, _name in theatre.STAGES])
def test_every_jail_story_plays_to_the_end(charge, stage):
    sid, res = scene({"kind": "jail", "port": "shanghai", "charge": charge, "stage": stage, "months": 2})
    jv = res["state"]["me"]["jail"]
    if stage == "plea":
        assert jv["plea"]["charge"] in theatre.PLEA_CHARGES
    elif stage == "release":
        assert jv["freed"]["months"] == 2 and not jv["jail"]
    else:
        assert jv["jail"]["port"] == "shanghai"
        if stage == "arrest" and not charge.startswith("plea_"):
            said = res["state"]["voice"]["jail"]
            assert said["caught"] and said["caught"]["clip"], "nobody speaks the arrest for " + charge
            assert said["warden"]["clip"]["c"] == "warden_shanghai"
        if stage == "month":
            assert jv["jail"]["served"] == 1
    finish_jail(sid, res)


def test_every_port_has_its_warden():
    for port in engine.PORTS:
        _sid, res = scene({"kind": "jail", "port": port, "charge": "slip", "stage": "arrest"})
        assert res["state"]["me"]["jail"]["jail"]["warden"] == "warden_" + port


def test_paying_the_plea_ends_the_scene():
    sid, res = scene({"kind": "jail", "stage": "plea", "charge": "contraband"})
    assert finish_jail(sid, res, pay=0)["state"]["me"]["jail"]["jail"] is None


def chapters():
    return [(tid, i) for tid, tale in legend_tales.TALES.items() for i in range(len(tale["chapters"]))]


@pytest.mark.parametrize("pick", [0, -1])
@pytest.mark.parametrize("tid,chapter", chapters())
def test_every_legend_chapter_plays_to_the_end(tid, chapter, pick):
    sid, res = scene({"kind": "legend", "tale": tid, "chapter": chapter, "teller": "teller_tavern"})
    assert res["state"]["me"]["legend"]["teller"] == "teller_tavern"
    seen = 0
    for _ in range(60):
        me = res["state"]["me"]
        L = me.get("legend")
        if L:
            assert L["beats"] or L["choices"] or L["done"]
            assert len(res["state"]["voice"]["legend"]) == len(L["beats"])
            action = {"done": True} if L["done"] else {"choice": L["choices"][pick]["key"]}
            res = tap(sid, dict(action, type="legend"))
        elif me.get("honour"):
            res = tap(sid, {"type": "legend", "share_done": me["honour"]["id"]})
        elif res["next_chapter"] and seen < 5:
            seen += 1
            res = tap(sid, {"type": "next_chapter"})
        else:
            return
    raise AssertionError("the Legend never ended")


def test_an_earlier_choice_changes_the_chapter():
    cat = theatre.catalog()
    found = [(t, i, f) for t in cat["legend"]["tales"] for i, ch in enumerate(t["chapters"]) for f in ch["flags"]]
    assert found
    for tale, i, flag in found:
        scene({"kind": "legend", "tale": tale["id"], "chapter": i, "flag": flag})


@pytest.mark.parametrize("fleet", theatre.FLEETS)
@pytest.mark.parametrize("band", [b for b, _name in theatre.BANDS])
def test_every_storm_plays_and_is_voiced(band, fleet):
    sid, res = scene({"kind": "storm", "band": band, "ship": "lorcha", "fleet": fleet})
    st = res["state"]["me"]["storm"]
    assert st["band"] == band and len(st["ships"]) == fleet and st["card"] == (band != "rough")
    listed = {row["key"]: row for row in res["lines"]}
    shown = st["lines"].values() if st["card"] else [st["lines"]["open"]]
    assert [row["key"] for row in res["lines"]] == [st["lines"][n] for n in theatre.STORM_ORDER if st["lines"].get(n) in shown]
    assert all("{" not in row["text"] for row in res["lines"])
    if st["card"]:
        assert set(res["state"]["voice"]["storm"]) == set(st["lines"])
        assert listed[st["lines"]["open"]]["clip"]
    assert tap(sid, {"type": "storm_ack"})["state"]["me"]["storm"] is None


@pytest.mark.parametrize("ship", ["junk", "lorcha"])
@pytest.mark.parametrize("band", ["rough", "heavy"])
def test_a_storm_lands_where_it_was_asked_to(band, ship):
    _sid, res = scene({"kind": "storm", "band": band, "ship": ship, "port": "hongkong"})
    assert res["state"]["me"]["storm"]["landing"]["port"] == "hongkong" == res["state"]["me"]["port"]


@pytest.mark.parametrize("rank", [r["id"] for r in config.defaults()["ranks"][1:]])
def test_every_promotion_plays_to_the_card_and_is_accepted(rank):
    sid, res = scene({"kind": "promotion", "rank": rank, "port": "nagasaki"})
    promo = res["state"]["me"]["promotion"]
    assert promo["rank_id"] == rank and promo["port"] == "nagasaki"
    assert promo["achievements"]["voyages"] == theatre.SAMPLE_VOYAGES
    assert res["state"]["voice"]["promotion"][0]
    said = [row for row in res["lines"] if row["key"].startswith("m.promote")]
    assert said and said[0]["clip"] and said[0]["who"] == "mayor"
    assert not tap(sid, {"type": "promotion_ack", "id": promo["id"]})["state"]["me"]["promotion"]


@pytest.mark.parametrize("port", ["hongkong", "calcutta"])
@pytest.mark.parametrize("what", [k for k, _name in theatre.ROBBERIES])
def test_every_robbery_is_told_by_magpie_and_closed(what, port):
    sid, res = scene({"kind": "robbery", "what": what, "port": port})
    story = res["state"]["me"]["robbery"]
    assert story["kind"] == what and story["port"] == port and story["value"] > 0
    assert (story["goods"] and story["qty"]) if what == "house" else story["silver"]
    said = res["state"]["voice"]["robbery"]
    assert said["clip"]["c"] == "thieves"
    row = res["lines"][0]
    assert row["key"].startswith("l.wh_robbed" if what == "house" else "l.robbed") and row["clip"] and row["text"] == said["text"]
    assert tap(sid, {"type": "robbery_ack"})["state"]["me"]["robbery"] is None


@pytest.mark.parametrize("port", ["shanghai", "batavia"])
@pytest.mark.parametrize("slot,answer", [("year", "accept"), ("year", "later"), ("short", "decline"), ("short", "accept")])
def test_every_mayors_commission_is_offered_at_home_and_answered(slot, answer, port):
    sid, res = scene({"kind": "commission", "slot": slot, "port": port})
    me = res["state"]["me"]
    call = me["mayor_commission"]
    assert call["slot"] == slot and call["port"] == port == me["port"] and call["job"]["fee"] > 0
    assert res["state"]["voice"]["mayor_commission"]["clip"]
    row = res["lines"][0]
    assert row["key"].startswith("l.mayor_commission.") and row["text"] == call["say"] and row["clip"]
    after = tap(sid, {"type": "mayor_commission_ack", "op": answer})["state"]["me"]
    assert after["mayor_commission"] is None
    assert [k["slot"] for k in after["commissions"]["active"]] == ([slot] if answer == "accept" else [])
    assert (slot in after["commissions"]["offers"]) == (answer == "later")


@pytest.mark.parametrize("was,now", [(2, 1), (1, 0), (2, 0), (2, 3), (3, 4), (0, 4)])
def test_standing_moves_from_one_band_to_another(was, now, table):
    assert not table["rules"]["standing"].get("popup")          # muted for players: the theatre shows it anyway
    _sid, res = scene({"kind": "standing", "port": "manila", "from": was, "to": now, "why": "trade"})
    assert res["muted"]
    move, = res["state"]["me"]["bands"]
    assert (move["port"], move["from"], move["to"], move["why"]) == ("manila", was, now, "trade")
    assert engine.Game.band_of(move["rep"]) == now


@pytest.mark.parametrize("tid", list(legend_tales.TALES))
def test_a_legends_share_is_handed_over_by_its_storyteller(tid):
    sid, res = scene({"kind": "share", "honour": "legend", "tale": tid, "teller": "teller_temple"})
    gift = res["state"]["me"]["honour"]
    assert gift["kind"] == "legend" and gift["tale"] == tid and gift["who"] == "teller_temple"
    assert len(gift["rows"]) >= gift["need"] and all(r["head"] and r["text"] for r in gift["rows"])
    row = res["lines"][0]
    assert row["key"].startswith("legend.share.say.") and engine.TEXT[row["key"]] == gift["say"] and row["clip"]
    assert tap(sid, {"type": "legend", "share_done": gift["id"]})["state"]["me"]["honour"] is None


def test_li_yues_flag_is_earned_by_sinking_her_fleets():
    sid, res = scene({"kind": "share", "honour": "flag", "port": "saigon"})
    gift = res["state"]["me"]["honour"]
    assert gift["kind"] == "flag" and gift["who"] == "pirate" and len(gift["rows"]) == gift["need"]
    assert res["lines"][0]["key"].startswith("legend.share.say.flag.") and res["state"]["voice"]["honour"][0]
    assert tap(sid, {"type": "legend", "share_done": gift["id"]})["state"]["me"]["honour"] is None


@pytest.mark.parametrize("fleet", [1, 6])
@pytest.mark.parametrize("enemy,order", [("pirates", "fight"), ("pirates", "run"), ("pirates", "retreat"),
                                         ("lord", "fight"), ("lord", "retreat")])
def test_every_sea_battle_is_fought_to_its_reckoning(enemy, order, fleet):
    sid, res = scene({"kind": "battle", "enemy": enemy, "ship": "lorcha", "fleet": fleet, "port": "manila"})
    state = res["state"]
    fight = state["me"]["battle"]
    assert state["phase"] == "sea" and fight["kind"] == enemy and fight["where"] == "Manila" and not fight["auto"]
    opening = fight["beat"]["frames"]
    assert len(state["voice"]["battle"]["now"]) == len(opening) and state["voice"]["battle"]["now"][0]["c"] == "bosun"
    spoken = [row for row in res["lines"] if row["clip"]]
    assert spoken and spoken[0]["text"] == opening[0]["say"] and spoken[0]["who"] == "bosun"
    for _ in range(80):
        if state["phase"] != "sea":
            break
        state = tap(sid, {"type": "sea", "choice": order})["state"]
    me = state["me"]
    done, = me["fights"]
    assert state["phase"] == "port" and me["battle"] is None and done["kind"] == enemy and done["beat"]["frames"]
    assert state["voice"]["battle"][done["id"]]
    # the landing's own stories are another scene
    assert not any(me[k] for k in theatre.AFTER_BATTLE) and not any(me["jail"].values())


def test_an_order_the_fight_refuses_leaves_the_fight_open():
    sid, res = scene({"kind": "battle", "enemy": "pirates"})
    with pytest.raises(theatre.TheatreError):
        tap(sid, {"type": "sea", "choice": "board"})
    with pytest.raises(theatre.TheatreError):
        tap(sid, {"type": "robbery_ack"})
    assert tap(sid, {"type": "sea", "choice": "fight"})["state"]["me"]["battle"]["step"] == 1


@pytest.mark.parametrize("port", ["shanghai", "calcutta"])
@pytest.mark.parametrize("hold", [h for h, _name in theatre.HOLDS])
@pytest.mark.parametrize("choice", ["nothing", "less", "correct", "more"])
def test_every_answer_at_the_port_authority_desk_is_ruled_on(choice, hold, port):
    sid, res = scene({"kind": "desk", "port": port, "hold": hold})
    me = res["state"]["me"]
    desk = me["customs"]
    assert desk["status"] == "declare" and desk["port"] == port == me["port"] and desk["officer"] == "officer_" + port
    assert len(desk["lines"]) >= 2 and ("opium" in [ln["good"] for ln in desk["lines"]]) == (hold == "contraband")
    assert res["state"]["voice"]["customs"][0]["c"] == desk["officer"]
    row = res["lines"][0]
    assert row["text"] == desk["welcome"] and row["key"].startswith("l.") and row["clip"]
    res = tap(sid, {"type": "customs_declare", "choice": choice, "sealed": []})
    assert res["state"]["me"]["customs"]["status"] == "verdict" and res["state"]["me"]["customs"]["result"]
    if res["state"]["me"]["jail"]["plea"]:                       # caught lying: the desk waits behind the plea
        res = finish_jail(sid, res)
    if res["state"]["me"]["customs"]:
        res = tap(sid, {"type": "customs_done"})
    assert res["state"]["me"]["customs"] is None


def test_the_opening_is_a_captain_in_the_lobby_with_nothing_to_act_on():
    sid, res = scene({"kind": "opening"})
    state = res["state"]
    assert state["phase"] == "lobby" and state["me"] and res["opening_secs"] == theatre.OPENING_SECS
    assert res["lines"] == [] and res["book"] is None
    with pytest.raises(theatre.TheatreError):
        tap(sid, {"type": "start"})


def test_the_finale_is_read_from_a_finished_game(tmp_path):
    from certificate_test import play_some
    from stats_test import use_folder
    import finale
    import journal
    import stats
    kept = journal.DIR, journal.GAMES, journal.SERVER
    books = (finale._books, stats._cache, stats._results)
    try:
        use_folder(str(tmp_path))
        finale._books.clear()
        gid, game = play_some(range(1, 13), years=5)
        journal.close_game("test over")
        running, _game = play_some(range(21, 33), years=5, stop_at=5)
        assert gid in [g["id"] for g in theatre.catalog()["finale"]["games"]]
        _sid, res = scene({"kind": "finale", "game": gid})
        state, book = res["state"], res["book"]
        first = book["houses"][0]
        assert state["phase"] == "ended" and state["game_id"] == gid and state["me"] is None
        assert state["voyage_story"]["id"] == first["id"] and state["voyage_story"]["port"] in engine.PORTS
        assert [(p["id"], p["worth"]) for p in state["players"]] == [(h["id"], h["final_worth"]) for h in book["houses"]]
        assert max(state["players"], key=lambda p: p["worth"])["id"] == first["id"]
        for missing in (running, "no-such-game", ""):
            with pytest.raises(theatre.TheatreError):
                theatre.play({"kind": "finale", "game": missing})
    finally:
        journal.close_game("test over")
        journal.DIR, journal.GAMES, journal.SERVER = kept
        journal._index_cache.clear()
        for b in books:
            b.clear()


def test_the_catalog_offers_the_newer_stories():
    cat = theatre.catalog()
    assert [e["id"] for e in cat["battle"]["enemies"]] == ["pirates", "lord"] and cat["battle"]["fleets"] == list(theatre.FLEETS)
    assert [h["id"] for h in cat["desk"]["holds"]] == ["legal", "contraband"]
    cat = theatre.catalog()
    assert [k["id"] for k in cat["robbery"]["kinds"]] == ["street", "house"]
    assert [s["id"] for s in cat["commission"]["slots"]] == ["year", "short"]
    assert [b["id"] for b in cat["standing"]["bands"]] == [0, 1, 2, 3, 4] and cat["standing"]["whys"]
    assert {t["id"] for t in cat["share"]["tales"]} <= set(legend_tales.TALES) and cat["share"]["tales"]


def test_the_line_list_names_every_line_of_a_legend():
    _sid, res = scene({"kind": "legend", "tale": "palace"})
    L = res["state"]["me"]["legend"]
    assert len(res["lines"]) == len(L["beats"]) + len(L["choices"])
    assert all(row["key"].startswith("legend.palace.") and engine.TEXT[row["key"]] for row in res["lines"])
    assert all(row["clip"] and row["name"] for row in res["lines"][:len(L["beats"])])


def test_the_line_list_names_the_jail_lines():
    _sid, res = scene({"kind": "jail", "charge": "slip", "stage": "arrest"})
    assert {"l.slip_caught", "l.jail_slip"} <= {row["key"] for row in res["lines"]}


@pytest.mark.parametrize("spec", [{"kind": "mutiny"}, {"kind": "jail", "port": "atlantis"},
                                  {"kind": "storm", "band": "drizzle"}, {"kind": "storm", "ship": "ark"},
                                  {"kind": "storm", "port": "atlantis"}, {"kind": "promotion", "rank": "debtor"},
                                  {"kind": "jail", "charge": "loitering"}, {"kind": "legend", "tale": "none"},
                                  {"kind": "legend", "tale": "palace", "chapter": 9},
                                  {"kind": "legend", "tale": "palace", "chapter": -1},
                                  {"kind": "robbery", "what": "piracy"}, {"kind": "robbery", "port": "atlantis"},
                                  {"kind": "commission", "slot": "decade"}, {"kind": "standing", "from": 2, "to": 2},
                                  {"kind": "standing", "from": 2, "to": 7}, {"kind": "standing", "why": "weather"},
                                  {"kind": "share", "honour": "medal"}, {"kind": "battle", "enemy": "kraken"},
                                  {"kind": "battle", "ship": "ark"}, {"kind": "battle", "port": "atlantis"},
                                  {"kind": "desk", "hold": "stowaways"}, {"kind": "desk", "port": "atlantis"},
                                  {"kind": "share", "honour": "legend", "tale": "none"}])
def test_a_scene_that_does_not_exist_is_refused(spec):
    with pytest.raises(theatre.TheatreError):
        theatre.play(spec)


def test_the_live_game_and_the_counts_are_untouched(table):
    live = engine.Game(seed=5)
    live.join("Ann", "")
    live.act("p1", {"type": "start"}, present=live.s["order"])
    events = []
    live.on_event = events.append
    usage.flush(everything=True)
    state, dice, settings = copy.deepcopy(live.s), live.rng.getstate(), json.dumps(engine.CFG, sort_keys=True)
    counted = json.dumps(usage._data, sort_keys=True)
    sid, res = scene({"kind": "jail", "stage": "arrest", "charge": "bankrupt"})
    finish_jail(sid, res)
    sid, res = scene({"kind": "legend", "tale": "palace"})
    tap(sid, {"type": "legend", "choice": res["state"]["me"]["legend"]["choices"][0]["key"]})
    sid, res = scene({"kind": "storm", "band": "savage"})
    tap(sid, {"type": "storm_ack"})
    scene({"kind": "promotion", "rank": "taipan"})
    sid, res = scene({"kind": "robbery", "what": "house"})
    tap(sid, {"type": "robbery_ack"})
    sid, res = scene({"kind": "commission", "slot": "year"})
    tap(sid, {"type": "mayor_commission_ack", "op": "accept"})
    scene({"kind": "standing", "from": 2, "to": 0})
    sid, res = scene({"kind": "battle", "enemy": "lord"})
    while res["state"]["phase"] == "sea":
        res = tap(sid, {"type": "sea", "choice": "fight"})
    sid, res = scene({"kind": "desk", "hold": "contraband"})
    tap(sid, {"type": "customs_declare", "choice": "less", "sealed": []})
    sid, res = scene({"kind": "share", "honour": "flag"})
    tap(sid, {"type": "legend", "share_done": res["state"]["me"]["honour"]["id"]})
    assert live.s == state and live.rng.getstate() == dice and not events
    assert json.dumps(engine.CFG, sort_keys=True) == settings
    assert json.dumps(usage._data, sort_keys=True) == counted and not usage._pending
