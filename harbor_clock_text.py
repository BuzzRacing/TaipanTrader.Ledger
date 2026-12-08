"""Crimson Ledger: what Mrs. Marlowe says on the Harbor Clock (/stats) when a square, a day or an hour is chosen.

An hour (or a square) is read by the time of day it falls in; a whole weekday by whether it is the weekend.
EN is the house voice (house_voice.HOUSE_STYLE: a wink, never explicit). FAMILY is the clean wording.
The lines are shown and not read aloud, and carry no figures: the clock's own numbers sit beside them.
Merged into strings.EN and strings.FAMILY; harbor_clock.say() sends them to the page.
"""

PICKS = ("small", "dawn", "morning", "afternoon", "evening", "late", "weekday", "weekend")

EN = {
    "ha.say.clock.pick.small": "The small hours, my dear. Nobody at my table at this hour is there for the arithmetic.",
    "ha.say.clock.pick.dawn": "Up with the gulls, Captain, or never went to bed? I shan't ask which. I'll simply write it down.",
    "ha.say.clock.pick.morning": "Morning business. Brisk, upright, buttoned to the collar. I do find it adorable.",
    "ha.say.clock.pick.afternoon": "The long afternoon, Captain. Something about a warm room makes a merchant linger.",
    "ha.say.clock.pick.evening": "Supper hours. Half the harbor goes out to dine, and the other half stays in to play with me.",
    "ha.say.clock.pick.late": "Late, my dear, and the honest clerks have all gone home. That's when the books get interesting.",
    "ha.say.clock.pick.weekday": "A working day. They slip away from their desks to visit me, and they think I don't notice.",
    "ha.say.clock.pick.weekend": "The weekend, Captain. No office to hurry back to, so they stay as long as I let them.",
}

FAMILY = {
    "ha.say.clock.pick.small": "The small hours, my dear. A quiet time to keep the books.",
    "ha.say.clock.pick.dawn": "Up with the gulls, Captain. I note every early start.",
    "ha.say.clock.pick.morning": "Morning business. Brisk and orderly, just as I like it.",
    "ha.say.clock.pick.afternoon": "The long afternoon, Captain. A good time for a steady voyage.",
    "ha.say.clock.pick.evening": "Supper hours. Plenty of captains come to the table after dinner.",
    "ha.say.clock.pick.late": "Late, my dear, after the clerks have gone home. The harbor is calm at this hour.",
    "ha.say.clock.pick.weekday": "A working day. A few captains find time for the table between other things.",
    "ha.say.clock.pick.weekend": "The weekend, Captain. With no office to return to, the voyages run longer.",
}
