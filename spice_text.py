"""The second helping (owner's request, 27 Nov 2026): the spoken banks doubled, with more puns, wordplay,
fluffed lines and retakes. The house rule still holds (house_voice.HOUSE_STYLE): saucy, never explicit,
every character an adult and in her own voice, and a clean version for family-friendly screens.

The wording is in spice_trade.py, spice_people.py and spice_port.py. Each bank here continues the numbering
of the bank it joins, starting at the number given. A line's key is permanent (banks.py), so add only at the
end of a block and never reorder one. strings.py lays EN and FAMILY on; cast.py adds the spoken versions and
gives each new line the reader of its bank.
"""
import spice_people as people
import spice_port as port
import spice_trade as trade

EN, FAMILY, SAY, SAY_FAMILY = {}, {}, {}, {}
STEMS = {}                 # new key -> its bank


def _rows(block):
    return [tuple(part.strip() for part in line.split(" | ")) for line in block.strip().splitlines()]


def _bank(stem, start, block, head="", said=None):
    """`head` is the receipt before the wink on screen; `said` the openings the voice uses instead of it
    (taken in turn). With no openings the line is read as it is shown."""
    for i, (wink, clean) in enumerate(_rows(block)):
        key = "{}.{}".format(stem, start + i)
        STEMS[key] = stem
        EN[key], FAMILY[key] = head + wink, head + clean
        if said:
            opening = said[i % len(said)]
            SAY[key], SAY_FAMILY[key] = opening + wink, opening + clean


BUY = "Bought {qty} {good} for {cost}. "
SELL = "Sold {qty} {good} for {gain}. "
BUY_SAID = ["{good} bought. ", "Your {good}, Captain. ", "{good}, all yours. ", "That's the {good}. "]
SELL_SAID = ["{good} sold. ", "Sold the {good}. ", "{good}, gone. ", "There goes the {good}. "]

_bank("m.bought", 25, trade.BOUGHT, BUY, BUY_SAID)
_bank("m.sold", 24, trade.SOLD, SELL, SELL_SAID)
_bank("m.sold_loss", 10, trade.SOLD_LOSS, SELL, ["{good} sold, at a loss. ", "{good} sold under cost. "])
_bank("m.sold_store", 10, trade.SOLD_STORE, "Sold {qty} {good} from the hold and warehouse for {gain}. ",
      ["All the {good}, sold from hold and warehouse. ", "{good} sold, ship and storehouse both. "])
for _good, _block in trade.PRODUCT_BOUGHT.items():
    _bank("m.bought." + _good, 5 if _good in ("marijuana", "opium") else 4, _block, BUY, BUY_SAID)
for _good, _block in trade.PRODUCT_SOLD.items():
    _bank("m.sold." + _good, 5 if _good == "marijuana" else 4, _block, SELL, SELL_SAID)

_bank("l.acct_debt", 4, people.ACCT_DEBT)
_bank("l.acct_down", 6, people.ACCT_DOWN)
_bank("l.acct_even", 4, people.ACCT_EVEN)
_bank("l.acct_up", 6, people.ACCT_UP)

_BORROWED = "Borrowed {amount} at {rate}% a month. "
_bank("m.borrowed.careful", 3, people.BORROW_CAREFUL, _BORROWED, [""])
_bank("m.borrowed.danger", 3, people.BORROW_DANGER, _BORROWED, [""])
_bank("m.borrowed.easy", 3, people.BORROW_EASY, _BORROWED, [""])
for _tier, _block in (("clear", people.REPAID_CLEAR), ("part", people.REPAID_PART),
                      ("still", people.REPAID_STILL), ("under", people.REPAID_UNDER)):
    _bank("m.repaid." + _tier, 3, _block, "Repaid {amount}. ", [""])

# Her openings stand in for the receipt, so the voice records each line once, whatever the sum.
_bank("m.deposited", 0, people.DEPOSITED, "Deposited {amount}. ",
      ["Silver deposited. ", "That's banked, Captain. ", "Safely in. ", ""])
_bank("m.withdrew", 0, people.WITHDREW, "Withdrew {amount}. ",
      ["Silver withdrawn. ", "Here you are, Captain. ", "Out it comes. ", ""])

_GIFT = "{amount} for the coffers of {port}; standing +{gain}. "
_bank("m.gift.delighted", 10, people.GIFT_DELIGHTED, _GIFT, [""])
_bank("m.gift.warm", 10, people.GIFT_WARM, _GIFT, [""])
_bank("m.promote", 30, people.PROMOTE)
_bank("m.promote_top", 8, people.PROMOTE_TOP)
_bank("m.ship_joined", 14, people.SHIP_JOINED, "The {ship} '{name}' joins your fleet. ")
_bank("l.robbed", 8, people.ROBBED)
# Magpie's amounts sit inside the joke, so the voice has its own wording for each (no figures).
_bank("l.wh_robbed", 8, people.WH_ROBBED)

_bank("l.customs_welcome", 30, port.WELCOME)
_bank("l.registrar_home", 15, port.REGISTRAR_HOME)
_bank("l.registrar_hot", 10, port.REGISTRAR_HOT)
_bank("l.registrar_tip", 10, port.REGISTRAR_TIP, port.REGISTRAR_TIP_HEAD, [port.REGISTRAR_TIP_SAY])
_bank("l.counter_hello", 6, port.COUNTER_HELLO)
_bank("l.counter_hold", 6, port.COUNTER_HOLD)
_bank("l.counter_none", 4, port.COUNTER_NONE)
_bank("l.counter_run", 6, port.COUNTER_RUN)
_bank("m.customs_clean", 15, port.CUSTOMS_CLEAN, "{tax} on {declared} declared. ", [""])
_bank("l.officer_hot", 10, port.OFFICER_HOT)
for _port, _block in port.OFFICERS.items():
    _bank("l.customs_welcome.officer_" + _port, 15, _block)

_ROBBED_SAID = [
    "Your purse and I have eloped, Captain, and your silver came along as the dowry.",
    "I only meant to steal a kiss. Ended up with your silver. Wrong pocket. Happens constantly.",
    "Frisked, flattered and thoroughly fleeced. In my defence, you leaned into it.",
    "I rummaged about in your coat for the longest time and came out with your silver. And a boiled sweet.",
    "Silver, lifted! My hand slipped. It slipped in, it slipped out, and it brought company.",
    "Take two: I creep up, I sneeze, you turn round. Take three went perfectly. I have your silver.",
    "You should wear tighter trousers, Captain. For safety. And for me. Your silver fell right out.",
    "I've relieved you of your silver. You're welcome. You looked so terribly weighed down.",
]
_ROBBED_SAID_FAMILY = [
    "Your purse has run away with me, Captain, and your silver went with it.",
    "I only meant to steal a glance. Ended up with your silver. Happens constantly.",
    "Flattered and fleeced. In my defence, you weren't looking.",
    "I rummaged in your coat and came out with your silver. And a boiled sweet.",
    "Silver, lifted! My hand slipped and came back with company.",
    "Take two: I sneeze and you turn round. Take three went perfectly. I have your silver.",
    "You should button your pockets, Captain. Your silver fell right out.",
    "I've relieved you of your silver. You looked so weighed down.",
]
_WH_SAID = [
    "I broke into your godown and tried on your stock. Some of it looked better on me, so it stayed on.",
    "Your back door was wide open. Never leave it like that, darling.",
    "I came for a peek and left with an armful. I'm all hands and no self-control.",
    "Your watchman was distracted by a very good story and my ankle.",
    "Heist, take one: I tripped on a crate. Take two: flawless.",
    "I squeezed through a tiny window, with some difficulty about the hips, and out went your goods.",
    "Thank you for the lovely night in your warehouse. I took a few things, and I never wrote.",
]
_WH_SAID_FAMILY = [
    "I visited your godown, and some of your stock came home with me.",
    "Your back door was wide open, and now your shelves are lighter.",
    "I came for a peek and left with an armful. No self-control.",
    "Your watchman was enjoying a very good story while your goods walked out.",
    "Heist, take one: I tripped on a crate. Take two: flawless.",
    "I squeezed through a tiny window, and out went your goods.",
    "Thank you for the lovely evening in your warehouse. I took a few things.",
]
for _stem, _said, _clean in (("l.robbed", _ROBBED_SAID, _ROBBED_SAID_FAMILY), ("l.wh_robbed", _WH_SAID, _WH_SAID_FAMILY)):
    for _i, (_a, _b) in enumerate(zip(_said, _clean)):
        SAY["{}.{}".format(_stem, 8 + _i)], SAY_FAMILY["{}.{}".format(_stem, 8 + _i)] = _a, _b
