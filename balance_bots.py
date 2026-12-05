"""The four captains with real temperaments, playable against any settings (for balance_lab.py and
anything else that wants a full game played well, not just played legally).

Lifted out of tests/sim10.py (25-27 Nov 2026) and brought current: jail (the plea, "Serve the month",
the release card) and forbidden cargo (a port that does not trade a good has no price for it, so a
plan or an est_price must never assume one) were added to the game after sim10.py's bots were written,
and they stalled on both. tests/sim10.py keeps its own copy for its existing callers (sim10_report.py,
tiers_sim.py); this module is the one balance_lab.py plays against.
"""
import collections

import engine
from engine import GOODS, PORTS, SHIPS
import jail


class Bot:
    name = "?"
    style = "?"

    def __init__(self, game, pid, rng):
        self.g, self.pid, self.rng = game, pid, rng
        self.refused = collections.Counter()
        self.refused_msgs = collections.Counter()
        self.counts = collections.Counter()

    @property
    def p(self):
        return self.g.s["players"][self.pid]

    def act(self, a):
        try:
            self.g.act(self.pid, a, present=self.g.s["order"])
            self.counts[a["type"]] += 1
            return True
        except engine.GameError as e:
            self.refused[a["type"]] += 1
            self.refused_msgs[(a["type"], str(e)[:90])] += 1
            return False

    # ---- knowledge: what a captain at the screen could know -------------------------------
    def est_price(self, port, g):
        """Last seen price there if seen within a year, else the port's usual level (0 if this port
        does not trade the good at all: a forbidden cargo has no market to estimate)."""
        if not engine.sold_here(port, g):
            return 0.0
        k = self.p["known"].get(port)
        usual = GOODS[g]["base"] * PORTS[port]["mods"].get(g, 1.0)
        if k and g in (k.get("prices") or {}) and self.g.s["turn"] - k["turn"] <= 12:
            seen = k["prices"][g]
            age = self.g.s["turn"] - k["turn"]
            w = max(0.2, 1 - age * 0.15)
            return w * seen + (1 - w) * usual
        return usual

    def home(self):
        return engine.home_of(self.p)

    # ---- jail: the plea, the cell, the release card ---------------------------------------
    def jail_turn(self):
        """Handles everything a captain can do from behind bars or on the step out. Returns True while
        there is nothing else to do this month (in a cell, or still answering the plea)."""
        p = self.p
        if jail.pending(p):
            self.act({"type": "plea", "months": self.plea_choice()})
        if jail.jailed(p):
            if not p["ready"]:
                self.act({"type": "jail_serve"})
            return True
        if p.get("jail_freed"):
            self.act({"type": "jail_free"})
        return False

    def plea_choice(self):
        """0 pays the fine in full; 1 or 3 swap it for months and a smaller share."""
        return self.rng.choice([0, 1, 3])

    # ---- the Port Authority ---------------------------------------------------------------
    def declare_share(self):
        return 1.0

    def customs(self):
        # A big fine can raise a plea mid-declare; the warden wants it answered before anything else
        # ashore (customs_buyback and customs_done both refuse while it sits unanswered).
        p = self.p
        cu = p.get("customs")
        if not cu:
            return
        if cu["status"] == "declare":
            share = self.declare_share()
            vals = {ln["good"]: int(ln["value"] * share) for ln in cu["lines"]}
            sealed = self.seal_list(cu)
            bribe = self.bribe(cu)
            a = {"type": "customs_declare", "values": vals}
            if sealed:
                a["sealed"] = sealed
            if bribe:
                a["bribe"] = True
            if not self.act(a):
                self.act({"type": "customs_declare", "values": {}})
        if jail.pending(p):
            self.act({"type": "plea", "months": self.plea_choice()})
        if jail.jailed(p):
            return                               # the desk fine locked her up; nothing left ashore
        cu = p.get("customs")
        if cu and cu["status"] == "verdict":
            for r in cu["result"]["lines"]:
                if r["units"] and not r.get("back"):
                    cost = self.g.buyback_cost(r)
                    if cost < p["cash"] * 0.4 and self.rng.random() < 0.5:
                        self.act({"type": "customs_buyback", "good": r["good"]})
        if jail.pending(p):
            self.act({"type": "plea", "months": self.plea_choice()})
        if jail.jailed(p):
            return
        if p.get("customs"):
            self.act({"type": "customs_done"})

    def seal_list(self, cu):
        return []

    def bribe(self, cu):
        return False

    # ---- trading ------------------------------------------------------------------------------
    def sell_all_good(self, threshold=1.0):
        p, here = self.p, self.p["port"]
        for g, q in list(p["cargo"].items()):
            if g not in self.g.s["prices"][here] or self.g.sealed(p, g) >= q:
                continue                            # a forbidden cargo here has no price to sell at
            price = self.g.s["prices"][here][g]
            best_else = max(self.est_price(k, g) for k in PORTS if k != here)
            if price >= best_else * threshold * 0.85 or price > GOODS[g]["base"] * 1.4:
                self.act({"type": "sell", "good": g, "qty": q - self.g.sealed(p, g)})

    # ---- windfalls: every captain reads the same news, not just the Speculator -----------------
    def sell_into_boom(self):
        """A boom under her own bow is free money sitting in the hold; no captain, however cautious,
        would let that ride instead of selling."""
        p, here = self.p, self.p["port"]
        for w in self.g.s.get("windfalls", []):
            if w["port"] == here and w["kind"] == "boom":
                g = w["good"]
                q = p["cargo"].get(g, 0)
                if q and g in self.g.s["prices"][here]:
                    self.act({"type": "sell", "good": g, "qty": q - self.g.sealed(p, g)})

    def chase_boom(self, goods_ok=None):
        """Buy a hold of whatever's booming elsewhere (within goods_ok, if given) and sail for it, so
        long as it'll still be running when she'd arrive. Returns True if she changed course for one,
        so the caller can skip its usual plan/sail this turn.
        """
        p, here = self.p, self.p["port"]
        target = None
        for w in self.g.s.get("windfalls", []):
            if w["kind"] != "boom" or w["port"] == here or w["turns"] < 2:
                continue
            if goods_ok and w["good"] not in goods_ok:
                continue
            target = w
        if not target:
            return False
        g = target["good"]
        if g not in self.g.banned(target["port"]) and engine.sold_here(here, g):
            qty = min(self.g.capacity(p) - self.g.used(p), int(GOODS[g]["depth"]))
            if qty > 0:
                self.buy(g, qty)
        self.sail(target["port"])
        return True

    def plan(self, goods_ok=None, budget_share=0.92):
        """Best (good, dest, qty) by expected profit per trip."""
        p, here = self.p, self.p["port"]
        if here not in self.g.s["prices"]:
            return None
        room = self.g.capacity(p) - self.g.used(p)
        best = None
        for g in GOODS:
            if goods_ok and g not in goods_ok:
                continue
            if g not in self.g.s["prices"][here]:
                continue                            # not traded here at all
            buy = self.g.s["prices"][here][g]
            for dest in PORTS:
                if dest == here or g in self.g.banned(dest) or not engine.sold_here(dest, g):
                    continue
                sell = self.est_price(dest, g)
                margin = sell * 0.92 - buy * 1.05
                if margin <= 0:
                    continue
                qty = room
                cash = p["cash"] * budget_share
                if qty <= 0:
                    continue
                qty = min(qty, int(cash / (buy * 1.1)) if buy > 0 else 0)
                qty = min(qty, int(GOODS[g]["depth"] * 0.8))
                if qty <= 0:
                    continue
                risk = engine.distance(here, dest) / 300.0
                score = margin * qty / (1 + risk)
                if best is None or score > best[0]:
                    best = (score, g, dest, qty)
        return best

    def buy(self, g, qty):
        p = self.p
        while qty > 0 and self.g.quote(p, g, qty, "buy")[0] > p["cash"] * 0.97:
            qty = int(qty * 0.85)
        if qty > 0:
            return self.act({"type": "buy", "good": g, "qty": qty})
        return False

    # ---- fleet --------------------------------------------------------------------------------
    def repair(self):
        p = self.p
        if any(sh["hull"] < SHIPS[sh["type"]]["hull"] for sh in p["ships"]):
            self.act({"type": "repair", "index": "all"})

    def maybe_ship(self, kinds, keep):
        p = self.p
        if not PORTS[p["port"]]["shipyard"] or len(p["ships"]) >= engine.R["fleet"]["max_fleet"]:
            return
        for k in kinds:
            if k in SHIPS and p["cash"] > SHIPS[k]["price"] + keep:
                if self.act({"type": "buy_ship", "ship": k}):
                    return

    def guns_up(self, keep, max_per_ship=None):
        p = self.p
        for i, sh in enumerate(p["ships"]):
            cap = SHIPS[sh["type"]]["slots"] if max_per_ship is None else min(max_per_ship, SHIPS[sh["type"]]["slots"])
            while sh["guns"] < cap and p["cash"] > keep + engine.R["fleet"]["gun_price"]:
                if not self.act({"type": "buy_gun", "index": i}):
                    break

    # ---- home business ---------------------------------------------------------------------------
    def at_home(self):
        return self.p["port"] == self.home()

    def bank_here(self):
        return engine.port_has(self.p, self.p["port"], "bank")

    def draw_bank(self):
        """Take everything out before shopping: silver left at the counter buys no cargo."""
        p = self.p
        if self.bank_here() and p["bank"] > 0:
            self.act({"type": "bank", "op": "withdraw", "amount": int(p["bank"])})

    def bank_surplus(self):
        p = self.p
        if self.bank_here() and p["cash"] > 60000:
            self.act({"type": "bank", "op": "deposit", "amount": int(p["cash"] - 40000)})

    def battle(self, v):
        return "fight" if v["can_fight"] else "run"

    def sail(self, dest):
        if self.banks_surplus:
            self.bank_surplus()               # only now, with the cargo already bought
        self.act({"type": "sail", "dest": dest, "orders": self.orders})

    orders = "fight"
    banks_surplus = False

    def rescue(self):
        """Out of silver with one big ship: trade her down at a shipyard (or sail for the nearest yard)."""
        p = self.p
        offer = self.g.trade_down_offer(p)
        if not offer or p["cash"] + p["bank"] >= 1000:
            return False
        self.customs()
        if PORTS[p["port"]]["shipyard"]:
            for g, q in list(p["cargo"].items()):
                if g in self.g.s["prices"][p["port"]] and self.g.used(p) > offer["hold"]:
                    self.act({"type": "sell", "good": g, "qty": q - self.g.sealed(p, g)})
            if self.act({"type": "trade_down"}):
                self.counts["rescued"] += 1
                return False          # back in business: carry on with a normal turn
            return False
        yards = [k for k in PORTS if PORTS[k]["shipyard"]]
        self.sail(min(yards, key=lambda k: engine.distance(p["port"], k)))
        return True

    def turn(self):
        raise NotImplementedError


class Merchant(Bot):
    """Careful trader: honest declarations, protection, repays debt, steady upgrades."""
    name, style = "Ada", "careful merchant"
    orders = "run"

    def turn(self):
        p = self.p
        self.customs()
        self.sell_into_boom()
        self.sell_all_good()
        self.repair()
        if self.at_home():
            if p["debt"] > 0 and p["cash"] > 4000:
                self.act({"type": "loan", "op": "repay", "amount": int(min(p["debt"] + 1, p["cash"] - 3000))})
            if p["protect"] <= 2 and p["cash"] > 3 * self.g.protection_cost(p):
                self.act({"type": "protection"})
        if self.bank_here() and p["bank"] > 0 and p["cash"] < 30000:
            self.act({"type": "bank", "op": "withdraw", "amount": int(min(p["bank"], 30000 - p["cash"]))})
        self.maybe_ship(["barque", "lorcha"], keep=25000)
        self.guns_up(keep=20000, max_per_ship=4)
        if self.rng.random() < 0.15 and p["cash"] > 20000:
            gv = self.g.gift_view(p)
            if not gv["given"] and gv["max"] >= gv["min"]:
                self.act({"type": "gift", "amount": max(gv["min"], int(gv["max"] * 0.3) // 50 * 50)})
        goods_ok = [g for g in GOODS if not GOODS[g].get("contraband")]
        if self.chase_boom(goods_ok=goods_ok):
            return
        plan = self.plan(goods_ok=goods_ok)
        if plan:
            _, g, dest, qty = plan
            self.buy(g, qty)
            if self.bank_here() and p["cash"] > 60000:
                self.act({"type": "bank", "op": "deposit", "amount": int(p["cash"] - 40000)})
            self.sail(dest)
        else:
            self.sail(self.rng.choice([k for k in PORTS if k != p["port"]]))

    def battle(self, v):
        if v["stage"] == "parley" and v["can_pay"] and v["price"] < self.p["cash"] * 0.25:
            return "pay"
        return "run"


class Smuggler(Bot):
    """Opium and gold, shaves declarations, bribes the odd officer, seals cargo in bond."""
    name, style = "Bao", "smuggler"
    orders = "run"
    banks_surplus = True

    def declare_share(self):
        return self.rng.choice([0.4, 0.55, 0.7, 0.85])

    def bribe(self, cu):
        return self.rng.random() < 0.25 and sum(ln["value"] for ln in cu["lines"]) > 30000

    def seal_list(self, cu):
        # Seal what isn't worth selling here (bound for a better market).
        here = self.p["port"]
        out = []
        for ln in cu["lines"]:
            g = ln["good"]
            if self.g.s["prices"][here].get(g, 0) < max(self.est_price(k, g) for k in PORTS if k != here) * 0.8:
                out.append(g)
        return out

    def plea_choice(self):
        return self.rng.choice([1, 1, 3])           # time over a fine: fines on contraband run high

    def turn(self):
        p = self.p
        self.customs()
        self.draw_bank()
        self.sell_into_boom()
        self.sell_all_good(threshold=0.95)
        self.repair()
        if self.at_home():
            if p["debt"] > 0 and p["cash"] > 15000:
                self.act({"type": "loan", "op": "repay", "amount": int(min(p["debt"] + 1, p["cash"] - 10000))})
            if p["protect"] <= 1 and p["cash"] > 5 * self.g.protection_cost(p):
                self.act({"type": "protection"})
        self.maybe_ship(["clipper", "lorcha"], keep=40000)
        self.guns_up(keep=30000, max_per_ship=6)
        if self.chase_boom(goods_ok=["opium", "gold", "silk"]):
            return
        plan = self.plan(goods_ok=["opium", "gold", "silk"]) or self.plan()
        if plan:
            _, g, dest, qty = plan
            self.buy(g, qty)
            self.sail(dest)
        else:
            self.sail(self.rng.choice([k for k in PORTS if k != p["port"]]))

    def battle(self, v):
        if v["stage"] == "parley" and v["can_pay"] and v["price"] < self.p["cash"] * 0.15:
            return "pay"
        if v["moods"]["run"] != "grim":
            return "run"
        return "fight" if v["can_fight"] else "retreat"


class Speculator(Bot):
    """Borrows hard, chases booms and crashes from the news, keeps warehouses in other ports."""
    name, style = "Cy", "leveraged speculator"
    orders = "fight"

    def turn(self):
        p, s = self.p, self.g.s
        self.customs()
        here = p["port"]
        # Windfalls: a crash here is a lottery buy; a boom here is a dump.
        for w in s.get("windfalls", []):
            if w["port"] == here and w["kind"] == "boom":
                for g, q in list(p["cargo"].items()):
                    if g == w["good"] and g in self.g.s["prices"][here]:
                        self.act({"type": "sell", "good": g, "qty": q - self.g.sealed(p, g)})
                if self.g._store_here(p) and self.g._store_here(p)["goods"].get(w["good"]):
                    self.act({"type": "sell", "src": "all", "good": w["good"], "qty": 1})
        self.sell_all_good()
        self.repair()
        if self.at_home():
            c = self.g.collectors(p)
            if c and c["calls_in"] and p["cash"] > c["to_clear"] + 5000:
                self.act({"type": "loan", "op": "repay", "amount": c["to_clear"] + 1})
            elif p["cash"] < 80000 and s["turn"] < 100:
                self.act({"type": "loan", "op": "borrow", "amount": 50000})
            elif s["turn"] >= 96 and p["debt"] > 0:
                self.act({"type": "loan", "op": "repay", "amount": int(min(p["debt"] + 1, p["cash"]))})
        # Open a warehouse at a warehouse port that isn't home, once rich enough.
        if engine.port_has(p, here, "warehouse") and here != self.home() and here not in engine.depots_of(p) \
                and p["cash"] > 60000:
            self.act({"type": "depot", "op": "open"})
        store = self.g._store_here(p)
        if store:
            # store cheap goods ashore, take dear goods back aboard to sell
            for g in list(store["goods"]):
                if g in s["prices"][here] and s["prices"][here][g] > GOODS[g]["base"] * PORTS[here]["mods"].get(g, 1.0) * 1.3:
                    self.act({"type": "warehouse", "op": "take", "good": g, "qty": store["goods"][g]})
                    self.act({"type": "sell", "good": g, "qty": p["cargo"].get(g, 0)})
            crash = [w for w in s.get("windfalls", []) if w["port"] == here and w["kind"] == "crash"]
            for w in crash:
                g = w["good"]
                if g not in s["prices"][here]:
                    continue
                qty = min(store["cap"] - sum(store["goods"].values()), int(p["cash"] * 0.5 / max(1, s["prices"][here][g])))
                if qty > 0 and self.buy(g, qty):
                    self.act({"type": "warehouse", "op": "store", "good": g, "qty": p["cargo"].get(g, 0)})
        self.maybe_ship(["indiaman", "barque"], keep=30000)
        self.guns_up(keep=25000, max_per_ship=3)
        # Chase booms seen in the news: sail cargo there.
        target = None
        for w in s.get("windfalls", []):
            if w["kind"] == "boom" and w["port"] != here and w["turns"] >= 2:
                target = w
        if target:
            g = target["good"]
            qty = self.g.capacity(p) - self.g.used(p)
            if g not in self.g.banned(target["port"]) and engine.sold_here(here, g):
                self.buy(g, min(qty, int(GOODS[g]["depth"])))
            self.sail(target["port"])
            return
        plan = self.plan(budget_share=0.98)
        if plan:
            _, g, dest, qty = plan
            self.buy(g, qty)
            self.sail(dest)
        else:
            self.sail(self.rng.choice([k for k in PORTS if k != here]))

    def battle(self, v):
        return "fight" if v["can_fight"] else "run"


class Admiral(Bot):
    """Guns first: big armed fleet, never pays tribute, sometimes skips protection."""
    name, style = "Dee", "gunboat admiral"
    orders = "fight"
    banks_surplus = True

    def declare_share(self):
        return 0.9

    def turn(self):
        p = self.p
        self.customs()
        self.draw_bank()
        self.sell_into_boom()
        self.sell_all_good()
        self.repair()
        if self.at_home():
            if p["debt"] > 0 and p["cash"] > 8000:
                self.act({"type": "loan", "op": "repay", "amount": int(min(p["debt"] + 1, p["cash"] - 6000))})
            if self.g.s["turn"] < 6 and p["debt"] < 15000:
                self.act({"type": "loan", "op": "borrow", "amount": 10000})
        self.guns_up(keep=8000)
        self.maybe_ship(["barque", "lorcha"], keep=15000)
        if self.chase_boom():
            return
        plan = self.plan()
        if plan:
            _, g, dest, qty = plan
            self.buy(g, qty)
            self.sail(dest)
        else:
            self.sail(self.rng.choice([k for k in PORTS if k != p["port"]]))

    def battle(self, v):
        if not v["can_fight"]:
            return "retreat" if v["moods"]["run"] == "grim" else "run"
        if v["moods"]["fight"] == "grim" and v["left"] > 8:
            return "retreat"
        return "fight"


BOTS = [Merchant, Smuggler, Speculator, Admiral]
