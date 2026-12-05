"""Mandarin for the Chinese cast (owner's request, 29 Nov 2026): Madam Fong, Admiral Li Yue, Lau Siu-wah and
Madam Shek drop the funnier insults into their banks. The screen shows pinyin and each line translates itself,
so a player learns as they go. The house rule still holds (house_voice.HOUSE_STYLE): nothing explicit, and a
clean all-English version for family-friendly screens.

Each block continues the numbering of the bank it joins. A line's key is permanent (banks.py), so add only at
the end of a block and never reorder one. strings.py lays EN and FAMILY on; cast.py adds the spoken versions and
readers; voice.py sends SAID_AS to the voice as Mandarin, so the tones come out right.
"""
EN, FAMILY, SAY, SAY_FAMILY = {}, {}, {}, {}
STEMS = {}                 # new key -> its bank

# Pinyin as written on screen -> the characters the voice reads. Add a row here before using a new word.
SAID_AS = {
    "bèndàn": "笨蛋",                # dumb egg: dummy
    "huàidàn": "坏蛋",               # bad egg: scoundrel
    "húndàn": "混蛋",                # mixed-up egg: jerk
    "gǔndàn": "滚蛋",                # roll away, egg: get lost
    "wángbādàn": "王八蛋",           # turtle's egg: bastard
    "èrbǎiwǔ": "二百五",             # two hundred and fifty: idiot
    "gǒutùzǎizi": "狗兔崽子",        # dog-and-rabbit whelp
    "pāi mǎpì": "拍马屁",            # pat the horse's rump: suck up
    "chī dòufu": "吃豆腐",           # eat tofu: take flirty liberties
    "nǐ kàn shénme kàn": "你看什么看",   # what are you staring at?
    "guān nǐ pì shì": "关你屁事",    # none of your damn business
    "mā de": "妈的",               # damn it
    "tā mā de": "他妈的",          # stronger expletive
    "hùnzhàng": "混账",            # scoundrel
    "chùsheng bùrú": "畜生不如",    # worse than a beast
}


def _bank(stem, start, block, head="", said=None):
    """One "wink | clean" row per line. `head` is the receipt before the wink on screen; `said` the openings
    the voice uses instead of it (taken in turn)."""
    for i, row in enumerate(block.strip().splitlines()):
        wink, clean = (part.strip() for part in row.split(" | "))
        key = "{}.{}".format(stem, start + i)
        STEMS[key] = stem
        EN[key], FAMILY[key] = head + wink, head + clean
        if said:
            opening = said[i % len(said)]
            SAY[key], SAY_FAMILY[key] = opening + wink, opening + clean


# ---- Madam Fong Mei-lin, Collector of the Bund: brisk, commanding, enjoys being obeyed ----------------------
_bank("l.customs_welcome.officer_shanghai", 21, """
Bèndàn, Captain. Dumb egg. I have counted your crates twice. Now you count them properly. | Careless, Captain. I have counted your crates twice. Now you count them properly.
Nǐ kàn shénme kàn? What are you staring at? Eyes on your manifest. You may admire me afterwards. | What are you staring at? Eyes on your manifest. You may admire the view afterwards.
Pāi mǎpì already? Patting the horse's rump will not lower my tax. Do keep patting while you declare. | Flattery already? It will not lower my tax. Do carry on while you declare.
Hide one crate from me and you are a wángbādàn, a turtle's egg. Show me all of it. Slowly. | Hide one crate from me and we shall quarrel. Show me all of it.
Chī dòufu with the Collector? Eating tofu means taking liberties. Declare first, then ask me nicely. | Taking liberties with the Collector? Declare first, then ask me nicely.
Waste my evening and you will hear gǔndàn: roll away, little egg. Declare well and you may linger. | Waste my evening and out you go. Declare well and you may stay for tea.
An èrbǎiwǔ is a captain who lies to me. It says two hundred and fifty. It means idiot. Don't be one. | Only a foolish captain lies to me. Don't be one.
Never tell me guān nǐ pì shì, none of your damn business. Your hold is entirely my business. Open it. | Never tell me it is none of my business. Your hold is entirely my business. Open it.
""")

# ---- Lau Siu-wah, comprador: brisk, shrewd, teasing --------------------------------------------------------
_SELL = "Sold {qty} {good} for {gain}. "
_bank("m.sold_loss", 20, """
Bèndàn, darling. My favourite dumb egg. Come sit close and I'll teach you to count. | Oh, darling. Come sit down and we'll go over your counting.
Èrbǎiwǔ! It says two hundred and fifty, it means lovable fool, and lovable is working very hard. | What a lovable muddle. Lovable is working very hard today.
Gǒutùzǎizi! Not you, darling, the buyer. That dog-and-rabbit whelp had their way with your price. | That rascal of a buyer! They had their way with your price.
I'd call you bèndàn, dumb egg, but you'd enjoy it. Bèndàn. There. You did. | I'd scold you, but you'd enjoy it. There. You did.
Wángbādàn! Turtle's egg of a market. Come here, sweetheart, I'll kiss your ledger better. | What a beast of a market. Come here, I'll cheer up your ledger.
Even a huàidàn, a bad egg, sells higher than that. And I have known some very good bad eggs. | Even a rogue sells higher than that. And I have known some very charming rogues.
""", _SELL, ["{good} sold, at a loss. ", "{good} sold under cost. "])
_bank("m.sold", 48, """
Not bad for a bèndàn. Dumb egg strikes silver. I may have to find you a sweeter name. | Not bad at all. You strike silver. I may have to start calling you clever.
Pāi mǎpì: you patted that horse's rump beautifully, and the buyer paid up. Smooth thing. | You flattered that buyer beautifully, and they paid up. Smooth work.
That buyer tried to chī dòufu, take liberties with your price. You slapped their hand. Lovely. | That buyer tried it on with your price. You said no. Lovely.
Your buyer is calling you húndàn, a proper jerk. That's how a girl knows you priced it right. | Your buyer is grumbling about you. That's how I know you priced it right.
Èrbǎiwǔ is what you are not today, darling. Fool yesterday, tycoon tonight. I do like a change. | Yesterday's muddle, today's tycoon. I do like a change.
""", _SELL, ["{good} sold. ", "Sold the {good}. ", "{good}, gone. ", "There goes the {good}. "])

# ---- Madam Shek Yu-lan, the pirate's agent: silky, polite as a contract -------------------------------------
_A = "battle.foe.agent."
_bank(_A + "sighting", 4, """
Nǐ kàn shénme kàn, Captain? Staring at my girls costs extra. | What are you staring at, Captain? Looking costs extra.
""")
_bank(_A + "price", 3, """
My price, Captain. Say guān nǐ pì shì, mind your own damn business, and it doubles. | My price, Captain. Tell me to mind my own business and it doubles.
""")
_bank(_A + "paid", 3, """
Paid, and no pāi mǎpì. No horse-patting, just silver. My favourite sort of flattery. | Paid, with no flattery, just silver. My favourite sort of compliment.
""")
_bank(_A + "reprice", 3, """
Hiding cargo? Oh, you huàidàn. You bad egg. The price has risen, and so has my interest. | Hiding cargo? Oh, you rogue. The price has risen, and so has my interest.
""")
_bank(_A + "noguns", 2, """
No guns? Bèndàn. Dumb egg. A sweet one, though, and so easy to crack. | No guns? Oh, Captain. So trusting, and so easy to rob.
""")
_bank(_A + "sank_ours", 4, """
Gǔndàn, little ship. Roll away, egg. All the way to the bottom. | Farewell, little ship. All the way to the bottom.
""")
_bank(_A + "defeated", 4, """
Húndàn. That means jerk, Captain, and from me it is very nearly a compliment. | Scoundrel. From me, Captain, that is very nearly a compliment.
""")
_bank(_A + "got_away", 3, """
Run, gǒutùzǎizi. Dog-and-rabbit whelp. You have the speed of both. | Run, you rascal. You are quicker than you look.
""")

# ---- Admiral Li Yue: cold, slow, never raises her voice -----------------------------------------------------
_P = "battle.foe.pirate."
_bank(_P + "sighting", 5, """
Nǐ kàn shénme kàn. What are you staring at, Captain? Look while you still can. | What are you staring at, Captain? Look while you still can.
""")
_bank(_P + "price", 3, """
Pay, bèndàn. Dumb egg. Even you can see how many guns I have. | Pay, Captain. Even you can see how many guns I have.
""")
_bank(_P + "paid", 3, """
Paid. No pāi mǎpì, no patting my horse. Silver flatters me well enough. | Paid. Spare me the flattery. Silver does it well enough.
""")
_bank(_P + "lost_junk", 4, """
That junk was mine, wángbādàn. Turtle's egg. You will apologise on your knees. | That junk was mine. You will apologise on your knees.
""")
_bank(_P + "sank_ours", 4, """
Gǔndàn. Roll away, little egg. The bottom is waiting for you. | Away she goes. The bottom was waiting for her.
""")
_bank(_P + "hit_us", 4, """
Chī dòufu, they call it, taking liberties. I take them with your hull. | Forgive the liberties, Captain. I take them with your hull.
""")
_bank(_P + "noguns", 2, """
No guns. Èrbǎiwǔ. It says two hundred and fifty. It means you, Captain. | No guns. How very foolish, Captain.
""")
_bank(_P + "defeated", 5, """
Enjoy it, húndàn. Jerk. I forgive nothing, and I remember a handsome face. | Enjoy it. I forgive nothing, and I remember a face.
""")
_bank(_P + "victory", 4, """
Guān nǐ pì shì, where your silver goes? None of your damn business now, darling. | Where your silver goes is none of your business now.
""")
