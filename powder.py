"""Powder's pick (28 Nov 2026): the choice in a sea fight that is clearly the cheapest, or none.

Each choice is played out TRIALS times on copies of the fleet, the hold and the enemy, with dice of its
own, so nothing in the real fight is touched or foretold. A choice costs what the house is poorer by when
the fight is over: silver paid, cargo at its normal price, ships and guns at what they would sell for and
the yard's bill for the hull, less any booty. Fight and Run are played to the end on that same choice.

She only picks when one choice is clearly ahead (MARGIN, floor) and is not likely to lose the whole fleet;
a close call is the captain's own. The sums are simpler than the fight (nothing hidden from boarders),
which the margin allows for. tests/powder_test.py checks her against real fights.
"""
import random

TRIALS = 40
MARGIN = 0.25           # the best must beat the next by this share of the larger of the two
FLOOR = 500             # and by at least this much silver
FLOOR_FLEET = 0.002     # or this share of what the fleet and hold are worth, whichever is more
WRECK_MAX = 0.10        # never pick a choice that loses the whole fleet more often than this


def E():
    import engine                      # engine imports this module, so it is looked up when needed
    return engine


class _Fight:
    """One imagined playing of the fight, on copies."""

    def __init__(self, g, p, b, info, rng):
        self.g, self.b, self.i, self.rng = g, b, info, rng
        self.ships = [{"type": s["type"], "hull": s["hull"], "guns": s["guns"], "cannons": s.get("cannons", 0),
                       "k": k} for k, s in enumerate(p["ships"])]
        self.cargo = {k: q for k, q in p["cargo"].items() if q > 0}
        self.hp = list(b["hp"])
        self.eg = list(b.get("eg") or [1] * len(self.hp))[:len(self.hp)]
        self.crippled = set()
        self.cost = 0.0

    # ---- what things are worth ----
    def lose_cargo(self, goods):
        for k, q in goods.items():
            q = min(q, self.cargo.get(k, 0))
            if q > 0:
                self.cargo[k] -= q
                self.cost += q * self.i["price"][k]

    def used(self):
        return sum(self.cargo.values())

    def capacity(self):
        return sum(self.i["hold"][s["k"]] for s in self.ships)

    def guns_value(self, guns, cannons):
        f = E().R["fleet"]
        return (guns * f["gun_price"] + cannons * E().cannon_price()) * f["gun_resale"]

    def firepower(self):
        f = E().R["fleet"]
        return sum(s["guns"] + int(f.get("cannon_power", 2)) * s["cannons"] for s in self.ships)

    # ---- their broadside ----
    def target(self):
        alive = [s for s in self.ships if s["hull"] > 0]
        if not alive:
            return None
        alive = [s for s in alive if s["k"] not in self.crippled] or alive
        if not self.b.get("formation"):
            return self.rng.choice(alive)
        if self.b.get("focus") and self.rng.random() < self.b["focus"]:
            for rank in E().ROLES:
                front = [s for s in alive if E().role_of(s["type"]) == rank]
                if front:
                    return min(front, key=lambda s: s["hull"] / float(E().SHIPS[s["type"]]["hull"] or 1))
        weights = [self.g._formation_weight(s, alive) for s in alive]
        return self.rng.choices(alive, weights=weights)[0]

    def fire(self, keep_one=False):
        eng, rng, b = E(), self.rng, self.b
        bt = eng.R["battle"]
        formed = bool(b.get("formation"))
        slots = eng.cannon_slots()
        for j in range(len(self.hp)):
            shots = self.eg[j] if formed and j < len(self.eg) else 1
            s = self.target()
            if s is None:
                break
            role = eng.role_of(s["type"])
            for _ in range(shots):
                if s["hull"] <= 0:
                    break
                if rng.random() >= b["hit"]:
                    continue
                if not (formed and role == "cargo"):
                    armed = s["guns"] + slots * s["cannons"]
                    if armed > 0 and rng.random() < bt.get("gun_loss", 0.0):
                        if s["cannons"] and rng.random() * armed >= s["guns"]:
                            s["cannons"] -= 1
                            self.cost += self.guns_value(0, 1)
                        else:
                            k = min(s["guns"], 2 if rng.random() < bt.get("gun_loss_two", 0.0) else 1)
                            s["guns"] -= k
                            self.cost += self.guns_value(k, 0)
                        continue
                aboard = [k for k, q in self.cargo.items() if q > 0]
                hold_hit = (role == "trader" or not formed) and aboard and rng.random() < self.g._hold_chance(b)
                spec = eng.SHIPS[s["type"]]
                fill = self.used() / float(max(1, self.capacity()))
                if hold_hit:
                    k = rng.choice(aboard)
                    if b.get("spite") and rng.random() < float(bt.get("spite_aim", 0.0)):     # a spiteful crew aims
                        k = max(aboard, key=lambda x: (eng.GOODS[x]["base"], x))
                    if formed:
                        q = rng.randint(*b["dmg"]) / float(max(1, spec["hull"])) * spec["hold"] * fill \
                            * float(bt.get("cargo_spill", 1.0))
                    else:
                        q = self.cargo[k] * rng.uniform(bt.get("cargo_hit_min", 0.1), bt.get("cargo_hit_max", 0.3))
                    self.lose_cargo({k: max(1, int(round(q)))})
                    continue
                points = rng.randint(*b["dmg"])
                before = s["hull"]
                s["hull"] -= points
                self.g._flag_floor({"ships": self.ships}, s)
                self.cost += (before - max(0, s["hull"])) * self.i["repair"][s["k"]]
                if formed and role == "cargo" and self.used():
                    units = points / float(max(1, spec["hull"])) * spec["hold"] * fill * float(bt.get("cargo_spill", 1.0))
                    share = units / float(self.used())
                    heft = {k: eng.GOODS[k]["base"] if b.get("spite") else 1 for k in self.cargo}    # spite takes the dear goods
                    mean = sum(self.cargo[k] * heft[k] for k in self.cargo) / float(self.used())
                    self.lose_cargo({k: int(round(q * min(1.0, share * heft[k] / mean))) for k, q in self.cargo.items()})
        if keep_one and self.ships and all(s["hull"] <= 0 for s in self.ships):
            max(self.ships, key=lambda s: s["hull"])["hull"] = max(1, int(bt["retreat_floor"]))
        self.sink()

    def sink(self):
        eng = E()
        f = eng.R["fleet"]
        for s in list(self.ships):
            if s["hull"] > 0:
                continue
            if eng.role_of(s["type"]) == "escort" and s["k"] not in self.crippled \
                    and self.rng.random() < float(f.get("cripple_chance", 0.0)):
                self.cost += self.guns_value(s["guns"], s["cannons"])
                s.update(hull=1, guns=0, cannons=0)
                self.crippled.add(s["k"])
                continue
            self.cost += eng.SHIPS[s["type"]]["price"] * f["ship_resale"] + self.guns_value(s["guns"], s["cannons"])
            self.ships.remove(s)
        over = self.used() - self.capacity()
        for k in sorted(self.cargo, key=lambda x: eng.GOODS[x]["base"]):     # the cheapest goes first
            if over <= 0:
                break
            drop = min(over, self.cargo[k])
            self.lose_cargo({k: drop})
            over -= drop

    # ---- the choices ----
    def play(self, choice):
        """Cost of staying with "fight" or "run" to the end, or of one "retreat"."""
        eng, rng, b = E(), self.rng, self.b
        pi = eng.R["pirates"]
        if choice == "retreat":
            self.lose_cargo(self.i["dump"])
            self.fire(keep_one=True)
            return self.cost
        limit = self.g._round_limit(b)
        rnd, runs = b["round"], b["runs"]
        while self.ships:
            rnd += 1
            way = "run" if choice == "run" or not self.firepower() else "fight"
            if way == "fight":
                for _ in range(self.firepower()):
                    if not self.hp:
                        break
                    if rng.random() < pi["gun_hit"]:
                        self.hp[-1] -= 1
                        if self.hp[-1] <= 0:
                            self.hp.pop()
                if not self.hp:
                    return self.cost - self.i["prize"]
            else:
                odds = pi["run_base"] + (pi["run_fast"] if b["fast"] else 0) + pi["run_round"] * rnd + self.g._raider_run(b)
                if rng.random() < odds:
                    return self.cost
                runs += 1
            self.fire()
            if self.ships and rnd >= limit:
                if runs:
                    share = runs / float(rnd)
                    self.lose_cargo({k: int(q * rng.uniform(pi["plunder_min"], pi["plunder_max"]) * share)
                                     for k, q in self.cargo.items()})
                break
        return self.cost


def costs(g, p, b):
    """{choice: (average cost in silver, share of playings that lost the whole fleet)} for every choice open."""
    eng = E()
    reward = g._battle_reward(p, b)
    info = {"price": {k: eng.normal_price(k) for k in p["cargo"]},
            "hold": [g.capacity({"ships": [s], "cargo": {}}) for s in p["ships"]],
            "repair": [g.repair_rate(p, s) for s in p["ships"]],
            "dump": g._retreat_dump(p, b),
            "prize": (reward["silver_min"] + reward["silver_max"]) / 2.0 + reward["cargo_worth"]}
    out = {}
    for choice in ["run", "retreat"] + (["fight"] if g.firepower(p) else []):
        total, wrecks = 0.0, 0
        for n in range(TRIALS):
            fight = _Fight(g, p, b, info, random.Random("{}:{}:pick:{}".format(b["seed"], b["step"], n)))
            total += fight.play(choice)
            wrecks += not fight.ships
        out[choice] = (total / TRIALS, wrecks / float(TRIALS))
    if b["stage"] == "parley":
        plan = g.toll_plan(p, b["price"])
        ways = []
        if plan["can_pay"]:
            ways.append((b["price"], "pay"))
        else:
            if plan["can_cargo"]:
                ways.append((plan["cash"] + plan["bank"] + plan["cargo_value"], "pay_cargo"))
            if plan["can_wu"]:
                ways.append((b["price"] + plan["fee"], "pay_wu"))
        if ways:
            price, way = min(ways)
            out[way] = (float(price), 0.0)
    offer = g.battle_offer(p, b)
    if offer:
        out["accept"] = (-float(offer["silver"] + offer["worth"]), 0.0)
    if g.can_spare(b):
        out["spare"] = (0.0, 0.0)
    return out


def worth(g, p):
    """What the fleet and the hold are worth: the scale of the stakes."""
    eng = E()
    return sum(eng.SHIPS[s["type"]]["price"] * eng.R["fleet"]["ship_resale"] for s in p["ships"]) \
        + sum(q * eng.normal_price(k) for k, q in p["cargo"].items())


def choose(table, stakes):
    """The choice that is clearly best, or None."""
    ranked = sorted((cost, name, wreck) for name, (cost, wreck) in table.items())
    if len(ranked) < 2:
        return None
    (best, name, wreck), second = ranked[0], ranked[1][0]
    gap = second - best
    if wreck > WRECK_MAX or gap < max(FLOOR, FLOOR_FLEET * stakes) or gap < MARGIN * max(abs(best), abs(second)):
        return None
    return name


def pick(g, p, b):
    """Powder's pick for this moment of the fight, remembered so a redraw costs nothing."""
    key = (g.s.get("game_id"), g.s.get("turn"), p.get("id"), b.get("seed"), b.get("step"), b.get("stage"), b.get("price"))
    cache = g.__dict__.setdefault("_pick_cache", {})
    if key not in cache:
        if len(cache) > 64:
            cache.clear()
        cache[key] = choose(costs(g, p, b), worth(g, p))
    return cache[key]
