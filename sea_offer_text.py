"""Crimson Ledger: outmatched pirates offering to buy their way out, and the cargo in their holds
(Game 9 review, 27 Nov 2026).

EN is the house voice (house_voice.HOUSE_STYLE: sexy, funny, innuendo, never explicit, each woman in her
own voice). FAMILY is the clean wording for family-friendly screens. The spoken lines carry no amounts, so
each is recorded once and replayed for free.
"""

EN = {
    # Buttons and the enemy's header (screen only)
    "battle.btn.accept": "Take their {silver}",
    "battle.btn.accept_sub": "and cargo worth {worth}; they sail",
    "battle.btn.accept_silver": "Silver only; they sail",
    "battle.btn.no_offer": "No offer on the table",
    "battle.hold.title": "In their holds, worth about {worth}",
    "battle.hold.room": "Room aboard for {room} of {units} units",
    "battle.hold.fits": "All of it fits our hold",
    "battle.ack.accept": "Deal. Hand it over.",
    "e.no_offer": "Nobody is offering anything, Captain. Not yet.",
    "w.no_cargo_offered": "no cargo",

    # The offer arrives (Powder, then Madam Shek)
    "battle.cap.offer": "They're waving an offer",
    "battle.say.offer.0": "White flag, Captain, and a very full purse behind it. They'd like to finish early.",
    "battle.say.offer.1": "They've had a good look at the size of us, Captain, and now they want to talk terms.",
    "battle.say.offer.2": "They're offering to empty their holds if we stop. I do love it when they beg nicely.",
    "battle.foe.agent.offer.0": "Name noted, Captain. Take my terms and we both keep what we have left.",
    "battle.foe.agent.offer.1": "I know when I'm outmatched. It happens rarely, so enjoy the offer while it's warm.",

    # Accepted
    "battle.cap.ransom": "They pay {silver} to slip away",
    "battle.say.ransom.0": "All aboard and counted, Captain. They paid up and left blushing.",
    "battle.say.ransom.1": "Silver in the chest, goods in the hold, and not another shot spent. Smooth, Captain.",
    "battle.say.ransom.2": "They handed over the lot and thanked us. I may have winked.",
    "battle.foe.agent.ransom.0": "Pleasure doing business. Mostly yours, this time.",
    "battle.foe.agent.ransom.1": "Paid in full. Don't spend it anywhere I can win it back.",
    "battle.res.ransomed": "Bought off",
    "battle.res.reason_ransomed": "Outmatched, they handed over silver and cargo to be let go.",
    "l.ransomed": "The last {n} paid to be let go: {silver} and {goods}. You're very persuasive, Captain.",
    "n.fight_ransomed": "{name} of {firm} had {n} {enemy} paying to get away off {port}. Imagine the size of that fleet!",
    "log.battle_verdict.ransomed": "they paid us to let them go",
    "st.b.ransomed": "Bought off",
}

FAMILY = dict(EN, **{
    "battle.say.offer.0": "White flag, Captain, and an offer to go with it. They want to finish early.",
    "battle.say.offer.1": "They've seen the size of our fleet, Captain, and now they want to talk terms.",
    "battle.say.offer.2": "They're offering their cargo if we stop firing. Your call, Captain.",
    "battle.say.ransom.0": "All aboard and counted, Captain. They paid up and left.",
    "battle.say.ransom.1": "Silver in the chest, goods in the hold, and not another shot spent. Well done, Captain.",
    "battle.say.ransom.2": "They handed it all over and sailed off. A good day's work.",
    "battle.foe.agent.ransom.0": "Business concluded. You came out ahead this time.",
    "l.ransomed": "The last {n} paid to be let go: {silver} and {goods}.",
    "n.fight_ransomed": "{name} of {firm} had {n} {enemy} paying to get away off {port}.",
})
