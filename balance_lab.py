"""Plays the four captains of balance_bots.py through full games against any settings, and hands
back one plain record per game for the Balance Lab to compare (Admin > Balance Lab; see also
tests/balance_lab_test.py, which keeps this from silently breaking the next time a mechanic changes).

    python balance_lab.py [games] [years] [players]     one-off report to the console

The record from play() holds no engine objects, so it survives json.dumps and a trip through a
worker process untouched.
"""
import collections
import copy
import json
import multiprocessing
import os
import random
import statistics
import sys
import threading
import time
import traceback

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import balance_bots  # noqa: E402
import config  # noqa: E402
import engine  # noqa: E402
from engine import Game, GameError  # noqa: E402

GUARD_SEA = 500          # a battle resolving forever would otherwise hang a game outright
# Every action kind a captain can take (engine.ACTION_CAT's keys, minus the three the host issues once
# a game to start it, plus the two the jail screen offers). "Unused mechanics" in the report is this
# catalog minus what a run's bots actually used, not a hand-kept list that would drift the day a new
# action is added.
ACTION_CATALOG = sorted((set(engine.ACTION_CAT) - {"settings", "start", "force"}) | {"jail_serve", "jail_free"})


def _name_for(cls, i, n):
    """balance_bots.BOTS has four styles; past four players, repeat them with a house number."""
    return cls.name if i < len(balance_bots.BOTS) else "{}{}".format(cls.name, i // len(balance_bots.BOTS) + 1)


def play(cfg, seed, years=10, n_players=4, level="normal"):
    """One full game. Never raises for an in-game rule problem: a crash or a stall is reported in the
    record (crashed / stalled / error), not thrown, so a sweep of many games and settings can run
    unattended. cfg is the whole settings dict (config.defaults()-shaped); it is deep-copied and
    engine.configure() is called with the copy, so the caller's cfg is never mutated. level is the
    difficulty level the table is set to in the lobby, as a host would.
    """
    engine.configure(copy.deepcopy(cfg))
    game = Game(seed=seed)
    # Several of the engine's side dice are seeded from game_id, which is otherwise clock + random.
    game.s["game_id"] = "lab-{}".format(seed)
    events = []
    game.on_event = events.append
    classes = balance_bots.BOTS
    bots = {}
    for i in range(n_players):
        cls = classes[i % len(classes)]
        name = _name_for(cls, i, n_players)
        tok = game.join(name, "House of " + name)
        pid = game.pid_for_token(tok)
        bots[pid] = cls(game, pid, random.Random(seed * 7919 + i))

    host = game.s["order"][0]
    game.act(host, {"type": "settings", "years": years, "difficulty": level}, present=game.s["order"])
    game.act(host, {"type": "start"}, present=game.s["order"])

    history = collections.defaultdict(list)
    bankrupt_turns = {}
    promotions = collections.defaultdict(list)
    error, stalled, stuck = None, False, 0
    months_run = 0
    # A month usually costs one loop; a plea or verdict left hanging for a turn costs an extra one to
    # self-heal (balance_bots.Bot.customs). The budget is generous on purpose: a game that is merely
    # slow to untangle itself should finish, not be counted as stalled.
    max_months = years * 12 * 2 + 60

    try:
        while game.s["phase"] in ("port", "sea") and months_run < max_months:
            t = game.s["turn"]
            for pid, bot in bots.items():
                try:
                    if bot.jail_turn():
                        continue
                    if bot.rescue():
                        continue
                    bot.turn()
                except GameError:
                    pass          # a refused action is normal play; see refused_msgs for what and why
                p = game.s["players"][pid]
                if not p["ready"]:
                    bot.act({"type": "sail", "dest": None})
            game.maybe_advance(set(game.s["order"]))
            guard = 0
            while game.s["phase"] == "sea" and guard < GUARD_SEA:
                guard += 1
                for pid, bot in bots.items():
                    p = game.s["players"][pid]
                    if p.get("battle") is None:
                        continue
                    v = game.battle_view(p)
                    if v is None:
                        game.act(pid, {"type": "sea", "choice": "skip"}, game.s["order"])
                        continue
                    ch = bot.battle(v)
                    if ch == "pay" and not v["can_pay"]:
                        ch = "run"
                    if ch == "fight" and not v["can_fight"]:
                        ch = "run"
                    try:
                        game.act(pid, {"type": "sea", "choice": ch}, game.s["order"])
                        bot.counts["sea_" + ch] += 1
                    except GameError:
                        game.act(pid, {"type": "sea", "choice": "auto"}, game.s["order"])
            if guard >= GUARD_SEA:
                stalled, error = True, "a sea battle never resolved"
                break
            if game.s["turn"] == t:
                stuck += 1
                if stuck > 3:
                    stalled, error = True, "the turn did not advance"
                    break
            else:
                stuck = 0
            months_run += 1
            for pid, bot in bots.items():
                p = game.s["players"][pid]
                history[bot.name].append(
                    {"turn": game.s["turn"], "worth": int(game.worth(p)), "debt": int(p["debt"])})
            # save/load round trip each month, as the server does: catches anything that only breaks on reload
            state = json.loads(json.dumps(game.s))
            g2 = Game(state=state, seed=seed * 1000 + t)
            g2.on_event = events.append
            for bot in bots.values():
                bot.g = g2
            game = g2
        if months_run >= max_months and game.s["phase"] != "ended":
            stalled, error = True, "did not end within {} months".format(max_months)
    except Exception:
        error = traceback.format_exc()

    for e in events:
        if e.get("cat") == "finance" and e.get("type") == "bankrupt" and e.get("who") not in bankrupt_turns:
            bankrupt_turns[e["who"]] = e["turn"]
        if e.get("cat") == "players" and e.get("type") == "promotion":
            promotions[e.get("who")].append({"turn": e["turn"], "rank": e.get("rank")})

    arrivals = collections.Counter(e["port"] for e in events if e.get("cat") == "voyage" and e.get("type") == "arrived")
    trade = collections.defaultdict(lambda: {"bought": 0.0, "sold": 0.0, "buy_qty": 0, "sell_qty": 0})
    trade_by_player = collections.defaultdict(lambda: collections.defaultdict(lambda: {"bought": 0.0, "sold": 0.0}))
    for e in events:
        if e.get("cat") == "trade" and e.get("type") in ("buy", "sell") and e.get("good"):
            row = trade[e["good"]]
            row["bought" if e["type"] == "buy" else "sold"] += float(e.get("total") or 0)
            row["buy_qty" if e["type"] == "buy" else "sell_qty"] += int(e.get("qty") or 0)
            if e.get("who"):
                prow = trade_by_player[e["who"]][e["good"]]
                prow["bought" if e["type"] == "buy" else "sold"] += float(e.get("total") or 0)

    players = []
    for pid, bot in bots.items():
        p = game.s["players"].get(pid)
        if p is None:
            continue
        pt = trade_by_player.get(bot.name) or {}
        top_cargo = max(pt, key=lambda g: pt[g]["bought"] + pt[g]["sold"]) if pt else None
        players.append({
            "name": bot.name, "style": bot.style, "home": engine.home_of(p), "worth": int(game.worth(p)),
            "cash": int(p["cash"]), "bank": int(p["bank"]), "debt": int(p["debt"]), "ships": len(p["ships"]),
            "wrecks": p["wrecks"], "jail_count": p.get("jail_count", 0),
            "bankrupt_turn": bankrupt_turns.get(bot.name),
            "rank": game.commissioned_rank(p)["title"] if p.get("id") is not None else None,
            "promotions": promotions.get(bot.name, []),
            "actions": dict(bot.counts), "refused": {"|".join(k): v for k, v in bot.refused_msgs.items()},
            "top_cargo": top_cargo, "trade": {g: dict(v) for g, v in pt.items()},
        })
    players.sort(key=lambda r: -r["worth"])

    return {
        "seed": seed, "years": years, "n_players": n_players, "level": level,
        "stalled": stalled, "error": error, "months_run": months_run,
        "turn": game.s["turn"], "phase": game.s["phase"],
        "winner": players[0]["name"] if players else None,
        "players": players,
        "history": {name: h for name, h in history.items()},
        "arrivals": dict(arrivals),
        "trade": {g: dict(v) for g, v in trade.items()},
        "event_types": sorted({(e.get("cat"), e.get("type")) for e in events}),
        "action_types": sorted({e.get("type") for e in events if e.get("cat") not in ("dice",)}),
    }


def _percentile(sorted_vals, q):
    """q in [0, 1], linear interpolation between the two nearest ranks."""
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo, hi = int(pos), min(len(sorted_vals) - 1, int(pos) + 1)
    frac = pos - lo
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac


def _spread(values):
    values = sorted(values)
    return {"median": _percentile(values, 0.5), "p10": _percentile(values, 0.1), "p90": _percentile(values, 0.9),
            "min": values[0], "max": values[-1], "n": len(values)}


def aggregate(records):
    """The nine Balance Lab report items, from a list of play() records (one settings side; call twice,
    once for "saved" and once for "proposed", and let the page diff the two). A stalled or errored game
    is counted (outliers, unused mechanics) but left out of every wealth/rate average, so one broken
    game can't silently tilt a median."""
    games = len(records)
    bad = [r for r in records if r["stalled"] or r["error"]]
    good = [r for r in records if not r["stalled"] and not r["error"]]
    n_players = records[0]["n_players"] if records else 0

    worth_by_name, debt_by_name = collections.defaultdict(list), collections.defaultdict(list)
    wins, winning_cargo = collections.Counter(), collections.Counter()
    bankrupt_games, wrecked_games, total_wrecks = 0, 0, 0
    debt_games = 0
    rank_turns = collections.defaultdict(list)
    actions_seen = collections.Counter()
    fortune_curves = collections.defaultdict(lambda: collections.defaultdict(list))   # name -> turn -> [worth,...]
    arrivals = collections.Counter()
    for r in good:
        if r["winner"]:
            wins[r["winner"]] += 1
        for pl in r["players"]:
            worth_by_name[pl["name"]].append(pl["worth"])
            debt_by_name[pl["name"]].append(pl["debt"])
            if pl["debt"] > 0:
                debt_games += 1
            if pl["bankrupt_turn"] is not None:
                bankrupt_games += 1
            if pl["wrecks"]:
                wrecked_games += 1
                total_wrecks += pl["wrecks"]
            for k, v in pl["actions"].items():
                # balance_bots.Bot counts each sea-battle choice separately ("sea_fight", "sea_run", ...)
                # for its own reporting; the engine's action kind underneath all of them is just "sea".
                actions_seen["sea" if k.startswith("sea_") else k] += v
            for pr in pl["promotions"]:
                rank_turns[pr["rank"]].append(pr["turn"])
            if r["winner"] == pl["name"] and pl["top_cargo"]:
                winning_cargo[(pl["style"], pl["top_cargo"])] += 1
        for name, rows in r["history"].items():
            for row in rows:
                fortune_curves[name][row["turn"]].append(row["worth"])
        arrivals.update(r["arrivals"])

    worth = {name: _spread(ws) for name, ws in worth_by_name.items()}
    debt = {name: _spread(ds) for name, ds in debt_by_name.items()}
    curves = {name: [{"turn": t, **_spread(ws)} for t, ws in sorted(by_turn.items())]
              for name, by_turn in fortune_curves.items()}
    rank_timing = {rank: round(statistics.median(ts)) for rank, ts in rank_turns.items()}
    player_games = len(good) * n_players

    # Outliers: every stalled/errored game, plus the games whose winner's worth is far from the run's
    # own median (so an odd-settings run and a well-behaved one both get a sensible bar, not a fixed number).
    outliers = [{"seed": r["seed"], "cause": "stalled: {}".format((r["error"] or "unknown")[:160])} for r in bad]
    winner_worths = sorted(r["players"][0]["worth"] for r in good if r["players"])
    if len(winner_worths) >= 8:
        med = statistics.median(winner_worths)
        lo, hi = _percentile(winner_worths, 0.05), _percentile(winner_worths, 0.95)
        for r in good:
            if not r["players"]:
                continue
            w = r["players"][0]["worth"]
            if w <= lo or w >= hi:
                outliers.append({"seed": r["seed"], "cause": "winner's worth {:,} is far from the median {:,}".format(
                    int(w), int(med))})

    return {
        "games": games, "stalled_games": len(bad), "good_games": len(good), "n_players": n_players,
        "winners": dict(wins), "winning_cargo": {"{} ({})".format(st, g): n for (st, g), n in winning_cargo.items()},
        "worth": worth, "fortune_curves": curves,
        "bankruptcy_rate": bankrupt_games / player_games if player_games else None,
        "ship_loss_rate": wrecked_games / player_games if player_games else None, "total_wrecks": total_wrecks,
        "debt": debt, "debt_rate": debt_games / player_games if player_games else None,
        "port_traffic": dict(arrivals.most_common()),
        "unused_actions": sorted(set(ACTION_CATALOG) - set(actions_seen)),
        "rank_timing": rank_timing,
        "outliers": sorted(outliers, key=lambda o: o["seed"])[:30],
    }


def _play_one(args):
    """Picklable top-level target for a process pool (play() itself is a fine target too, but a single
    positional tuple keeps Pool.imap_unordered's bookkeeping simple)."""
    cfg, seed, years, n_players, level = args
    return play(cfg, seed, years=years, n_players=n_players, level=level)


class Runner:
    """Runs one Balance Lab sweep at a time, in child processes: play() calls engine.configure(), which
    would otherwise clobber the live server's rules if it ran in this process. Comparing "saved" against
    "proposed" on the same seeds is the whole point of the lab (Admin > Balance Lab), so both sides
    always run together under one run.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._pool = None
        self._thread = None
        self._status = {"state": "idle"}

    def status(self):
        with self._lock:
            out = dict(self._status)
        out.pop("records", None)      # bulky and only this object needs it; result() hands those back once
        return out

    def result(self):
        """The finished run's records, {level: {"saved": [...], "proposed": [...]}}, or None while it is
        running or if nothing has run yet."""
        with self._lock:
            if self._status.get("state") not in ("done", "cancelled", "error"):
                return None
            return self._status.get("records")

    def busy(self):
        with self._lock:
            return self._status.get("state") == "running"

    def start(self, cfg_saved, cfg_proposed, years, n_players, games, levels=("normal",)):
        """levels: the difficulty levels to sail at; each runs both sides on the same seeds, so the only
        difference between two levels' columns is the level."""
        levels = list(levels)
        with self._lock:
            if self._status.get("state") == "running":
                raise RuntimeError("A Balance Lab run is already going. Wait for it to finish, or cancel it.")
            self._status = {"state": "running", "phase": "saved", "level": levels[0], "levels": levels, "done": 0,
                             "total": games * 2 * len(levels), "started": time.time(), "finished": None,
                             "years": years, "n_players": n_players, "games": games, "error": None,
                             "records": {lv: {"saved": [], "proposed": []} for lv in levels}}
        self._thread = threading.Thread(
            target=self._run, args=(cfg_saved, cfg_proposed, years, n_players, games, levels), daemon=True,
            name="balance-lab")
        self._thread.start()

    def _run(self, cfg_saved, cfg_proposed, years, n_players, games, levels):
        try:
            workers = max(1, (os.cpu_count() or 2) - 1)
            with multiprocessing.Pool(workers) as pool:
                with self._lock:
                    self._pool = pool
                for level in levels:
                    for label, cfg in (("saved", cfg_saved), ("proposed", cfg_proposed)):
                        with self._lock:
                            if self._status["state"] != "running":
                                return
                            self._status["phase"], self._status["level"] = label, level
                        args = [(cfg, seed, years, n_players, level) for seed in range(1, games + 1)]
                        for rec in pool.imap_unordered(_play_one, args):
                            with self._lock:
                                if self._status["state"] != "running":
                                    return
                                self._status["records"][level][label].append(rec)
                                self._status["done"] += 1
            with self._lock:
                if self._status["state"] == "running":
                    self._status["state"], self._status["finished"] = "done", time.time()
        except Exception:
            with self._lock:
                self._status["state"], self._status["error"] = "error", traceback.format_exc()
        finally:
            with self._lock:
                self._pool = None

    def cancel(self):
        with self._lock:
            if self._status.get("state") != "running":
                return False
            self._status["state"], self._status["finished"] = "cancelled", time.time()
            pool = self._pool
        if pool is not None:
            pool.terminate()          # kills the worker processes outright; no game is worth waiting for
        return True


RUNNER = Runner()


def _report(records):
    a = aggregate(records)
    print("{} games: {} finished cleanly, {} stalled or errored".format(a["games"], a["good_games"], a["stalled_games"]))
    for o in a["outliers"][:5]:
        if o["cause"].startswith("stalled"):
            print("  seed {}: {}".format(o["seed"], o["cause"]))
    if not a["good_games"]:
        return
    print("\n=== final worth ===")
    for name, w in a["worth"].items():
        print("  {:<6} median {:>14,}  p10 {:>14,}  p90 {:>14,}  wins {}".format(
            name, int(w["median"]), int(w["p10"]), int(w["p90"]), a["winners"].get(name, 0)))
    print("\nwinning cargo:", a["winning_cargo"])
    print("bankruptcy rate: {:.1%}   ship-loss rate: {:.1%} ({} ships)   in debt at game end: {:.1%}".format(
        a["bankruptcy_rate"] or 0, a["ship_loss_rate"] or 0, a["total_wrecks"], a["debt_rate"] or 0))
    print("\nport traffic:", a["port_traffic"])
    print("\nrank timing (median month first commissioned):", a["rank_timing"])
    print("\nunused mechanics (never once acted on):", a["unused_actions"])
    print("\noutliers:")
    for o in a["outliers"][:10]:
        print("  seed {}: {}".format(o["seed"], o["cause"]))


if __name__ == "__main__":
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    years = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    n_players = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    cfg = config.defaults()
    t0 = time.time()
    records = [play(cfg, seed, years=years, n_players=n_players) for seed in range(1, games + 1)]
    print("{} games in {:.1f}s".format(games, time.time() - t0))
    _report(records)
