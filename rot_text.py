"""Wording for perishable cargo that rots (rot.py, 20 Nov 2026). Merged into strings.EN / strings.FAMILY at
import, so every line can be edited in Admin > Language & Text like any other. The Captain's log line is
written in the house voice (house_voice.HOUSE_STYLE: sexy, funny, innuendo, never explicit) with a clean
version in FAMILY."""

EN = {
    # ---- Captain's log --------------------------------------------------------------------------
    "l.rot": "You left it hanging too long, Captain. {goods} went soft and sour in the hold. Cargo, like some people, will not wait forever.",
    # ---- the books and the Tally Book -----------------------------------------------------------
    "port.pl.rot": "Rotted in the hold",
    "st.line.rot": "Rotted in the hold",
    # ---- the market row on the player screen ----------------------------------------------------
    "rot.age": "{n} mo aboard",
    "rot.warn": "{n} mo aboard: rots at month end",
    "rot.tip": "{good} is perishable. This lot has been aboard {n} months on average. It is safe for {grace} months; after that a share of it rots every month. Selling it, or leaving it ashore in a warehouse, stops the clock.",
    "rot.tip_warn": "{good} is perishable and has been aboard {n} months on average. The month-end will rot a share of it (it is safe for {grace} months). Sell it, or land it in a warehouse.",
    # ---- the buy preview and its pop-up (28 Nov 2026) -------------------------------------------
    "rot.tag": "Perishable",
    "rot.flag": "{n} rot",
    "rot.chip_net": "Net",
    "rot.chip_rot": "Rot {pct}%",
    "rot.chip_tip": "Pay {cost}. About {lost} of these {qty} units rot before they can be sold in {port} (between {lo} and {hi}). The rest should fetch {sale}, over about {months} months.",
    "rot.chip_tip_noport": "About {lost} of these {qty} units would rot before the dealers could take them all. No other port's price is known yet, so there is no net figure.",
    "rot.pop_eyebrow": "Before you buy",
    "rot.pop_title": "A good part of this will rot",
    "rot.pop_title_loss": "This lot will not pay",
    "rot.pop_pay": "You pay",
    "rot.pop_rot": "Likely to rot",
    "rot.pop_rot_n": "{n} units \u00b7 {pct}%",
    "rot.pop_sale": "The rest should fetch",
    "rot.pop_net": "Net return",
    "rot.pop_unknown": "no price known",
    "rot.pop_safe": "{n} is the most that stays calm.",
    "rot.pop_none": "Even a small lot would run warm: what you already carry cannot all be sold in time.",
    "rot.pop_keep": "Buy {n} instead",
    "rot.pop_cancel": "Keep it",
    "rot.pop_yes": "Buy anyway",
    "rot.pop_units": "{n} units",
    "rot.sail_store": "Land your {good} here: the rot clock stops",
}

FAMILY = {
    "l.rot": "{goods} sat in the hold too long and went bad, Captain. Cargo does not keep forever.",
}

# The First Mate's warning on a perishable buy that will not all sell in time (28 Nov 2026): a bank for each
# cargo that spoils, and a general one. Each pair is (house voice, family). Add new lines at the end of a bank.
WARNINGS = {
    "marijuana": [
        ("All that green, Captain? Buy more than you can shift and it goes limp in the dark. I have seen it happen to better stock than yours.",
         "That is more {good} than anyone can sell in time, Captain. It will go mouldy in the dark."),
        ("Sweet smelling today. In a few months that hold will smell like a bosun's stocking, and I am not sleeping above it.",
         "It smells fine today. In a few months the hold will smell like old stockings, Captain."),
        ("You want the whole pile. I admire the appetite, darling, but nothing that damp stays fresh while you take your time.",
         "You want the whole pile. Nothing that damp stays fresh while it waits, Captain."),
        ("If it turns furry, I am not stroking it. Buy what you can move.",
         "If it turns furry, someone else is sweeping it out. Buy what you can sell."),
        ("Half of that will be compost before you find a willing buyer. Pace yourself, Captain. Stamina is not everything.",
         "Much of that will be compost before you find buyers, Captain. Buy less."),
        ("The ship's cat has been rolling in it already. By spring there will be more fur on the bales than on the cat.",
         "The ship's cat likes it today. By spring the bales will be furrier than the cat."),
    ],
    "rice": [
        ("That is a mountain of rice, Captain. Leave it lying long enough and the weevils will be enjoying it more thoroughly than you ever did.",
         "That is a mountain of rice, Captain. The weevils will get it before the buyers do."),
        ("Rice swells when it gets wet, darling. Flattering in some things. Ruinous in a hold.",
         "Rice swells when it gets damp, Captain, and then it is ruined."),
        ("Buy it by the shipload and you will be feeding rats with excellent manners and enormous waistlines.",
         "Buy that much and you will only be fattening the rats."),
        ("I like a captain who is well stocked. I like one who can finish what they started even better.",
         "A full hold is no good if you cannot sell it in time, Captain."),
        ("When rice starts to move on its own, the evening is over. Take less.",
         "When rice starts moving on its own, it is spoiled. Take less."),
    ],
    "tea": [
        ("Tea likes to be taken while it is still fragrant, Captain. So do several things I could name.",
         "Tea is best sold while it is still fragrant, Captain."),
        ("That many chests will go musty before the last one is opened. Nobody pays good silver for something that has lost its aroma.",
         "That many chests will go musty before the last one is sold."),
        ("Damp leaves, darling. Pleasant in the bottom of a cup. Less so by the ton.",
         "Damp leaves are fine in a cup, Captain, and worthless by the ton."),
        ("Keep it that long and we could not give it to a harbour master, and some of them will swallow anything.",
         "Keep it that long and we could not give it away."),
        ("A long slow steep is lovely. A long slow voyage is not what the leaves had in mind.",
         "Leaves do not like long voyages, Captain. Buy what you can sell soon."),
    ],
    "spices": [
        ("Spices lose their heat if you keep them waiting, Captain. I know the feeling.",
         "Spices lose their strength if they wait too long, Captain."),
        ("That is enough pepper to make the whole ship sneeze, and by the time you sell it there will be nothing left to sneeze at.",
         "That is enough pepper to set the ship sneezing, and it will fade before it sells."),
        ("Hot today, limp by monsoon. Buy only what you can satisfy a market with, darling.",
         "Strong today, stale by the monsoon. Buy only what you can sell."),
        ("Clumped, damp and faintly green. I have turned down dinner guests in better condition.",
         "Spices go clumped, damp and green if they sit, Captain."),
        ("A pinch goes a long way. That is not a pinch. That is a commitment.",
         "A little goes a long way, Captain. That is far too much to sell in time."),
    ],
    "": [
        ("Your eyes are bigger than your market, Captain. The rest will go soft.",
         "That is more than the market can take, Captain. The rest will spoil."),
        ("I can write that into the black log now: bought with enthusiasm, buried at sea.",
         "I can log it now, Captain: bought in a hurry, thrown overboard later."),
        ("Anything you cannot get off your hands in good time starts to smell, darling. {good} included.",
         "{good} that cannot be sold in good time starts to smell, Captain."),
        ("It is not the size of the cargo, Captain. It is whether you can move it before it wilts.",
         "A big cargo is no use unless you can sell it before it spoils."),
        ("Go on, fill the hold. I shall enjoy watching your face when we shovel it over the side.",
         "Fill the hold if you must. You will not enjoy shovelling it over the side."),
        ("Restraint, Captain. I am told it is very attractive. I would not know; try it and surprise me.",
         "A smaller order would be wiser, Captain."),
        ("Some of that {good} will not survive the wait. Be gentle with your purse and buy less.",
         "Some of that {good} will not survive the wait. Buy less."),
        ("We can carry it. We can admire it. We cannot sell it before it turns.",
         "We can carry it, but we cannot sell it all before it turns."),
    ],
}
for _good, _rows in WARNINGS.items():
    for _i, (_wink, _clean) in enumerate(_rows):
        _key = ".".join(x for x in ("m.rot_warn", _good, str(_i)) if x)
        EN[_key], FAMILY[_key] = _wink, _clean
