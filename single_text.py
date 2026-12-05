"""Banks for the lines that had only one wording (owner's request, 29 Nov 2026). The Dialogue Results showed the
same clip played dozens of times: cannons filled 47, repaired 28, commission taken 16, private lot 14, and
Madam Shek's protection lines. Each now has a bank of 25, drawn per house without repeats (engine._trade_say).
The plain line stays as the fallback.

One line each as "screen wink | family wink", in the house voice (house_voice.HOUSE_STYLE). The receipt is put
in front on screen; the voice uses a number-free opening instead (taken in turn). A line's key is permanent
(banks.py), so add only at the end of a block and never reorder one. strings.py lays EN and FAMILY on;
cast.py adds the spoken versions and gives each line the reader of its plain line.
"""
EN, FAMILY, SAY, SAY_FAMILY = {}, {}, {}, {}
STEMS = {}                 # new key -> its bank


def _rows(block):
    return [tuple(part.strip() for part in line.split(" | ")) for line in block.strip().splitlines()]


def _bank(stem, block, head, said):
    for i, (wink, clean) in enumerate(_rows(block)):
        key = "{}.{}".format(stem, i)
        STEMS[key] = stem
        EN[key], FAMILY[key] = head + wink, head + clean
        opening = said[i % len(said)]
        SAY[key], SAY_FAMILY[key] = opening + wink, opening + clean


# Tang Wai-lin, Master Shipwright: gruff, warm, teasing, in love with timber.
REPAIRED = """
Patched, planed and pampered. She'll ride smoother than she has any right to. | Patched, planed and polished. She'll ride smoother than she has any right to.
I had my hands all over her hull. Strictly professional. Mostly. | I went over every inch of her hull. Strictly professional.
New oakum in every seam. Tight as a drum, Captain. | New oakum in every seam. Snug as a drum, Captain.
She came in limping and leaves strutting. My work does that to a girl. | She came in limping and leaves strutting. Good work does that.
Gentle with her this time, Captain. She's not as young as she pretends. | Gentle with her this time, Captain. She's older than she looks.
Every plank sanded, every rib stroked. She purred, I swear it. | Every plank sanded, every rib checked. She creaked happily, I swear it.
Bring her back battered any time. I like a hull with a few stories. | Bring her back battered any time. I like a hull with a history.
I've caulked her so snug she'll never leak a secret. | I've caulked her so well she'll never leak a drop.
Mallet, chisel, a little sweet talk. Good as new. | Mallet, chisel, a kind word. Good as new.
You do knock them about, Captain. I'm starting to think you do it to see me. | You do knock them about, Captain. I'm starting to think you like visiting.
Fresh pitch on her bottom. Don't let anyone tell you it isn't flattering. | Fresh pitch below the waterline. Very smart on a hull.
Her timbers are firm again. Go on, knock. I'll wait. | Her timbers are sound again. Go on, knock. I'll wait.
I don't kiss and tell, Captain. I just plane and pitch. | I don't gossip, Captain. I just plane and pitch.
That's a hull a girl could lean on. I did, for a while. | That's a hull you could lean on. I did, for a while.
Scraped her clean, Captain. No barnacles, no blushes. | Scraped her clean, Captain. Not a barnacle left.
Ribs reset, knees braced. You'd never know she'd been in a scrap. | Ribs reset, braces fitted. You'd never know she'd been in a scrap.
I worked her over properly. She'll be stiff for a day, then she'll thank you. | I worked her over properly. She'll creak for a day, then she'll thank you.
Teak where you need it, oak where you'll want it. | Teak where she needs it, oak where she'll want it.
Another dent in the same spot? You've a type, Captain, and it's rocks. | Another dent in the same spot? You've a favourite, Captain, and it's rocks.
She's seaworthy, shapely and a little smug. Like her shipwright. | She's seaworthy, handsome and a little smug. Like her shipwright.
Mended. Bring her back in one piece next time. Or don't. I'm here all week. | Mended. Try to bring her back in one piece next time. I'm here all week.
I put my back into it. And my front. Shipwrighting is a full-body sport. | I put my back into it. Shipwrighting is hard work.
Every nail hammered home. I'm thorough, Captain. Ask anyone. | Every nail hammered home. I'm thorough, Captain. Ask any hull on the coast.
She smells of fresh cedar now. I could breathe her in all day. | She smells of fresh cedar now. I could breathe it in all day.
Patched her up and tucked her in. Treat her nicely and she'll go all night. | Patched her up and tucked her in. Treat her nicely and she'll sail all night.
"""

CANNONS_FILLED = """
Not a gun port left gaping. My work is never half done. | Not a gun port left empty. My work is never half done.
Armed to the gunwales, Captain. Try not to look so pleased with yourself. | Armed to the gunwales, Captain. Try not to look so pleased.
Big iron, well seated. I do like a firm mounting. | Big iron, well seated. Solid work, that.
That's a lot of barrel for one captain. You'll manage. | That's a lot of guns for one captain. You'll manage.
Bolted down, greased up, ready to bang. | Bolted down, greased up, ready to fire.
Every carriage seated. If you hear a groan, that's the deck admiring itself. | Every carriage seated. If you hear a groan, that's the deck settling.
Your broadside's grown, Captain. Don't let it go to your head. | Your broadside's bigger, Captain. Don't let it go to your head.
I mounted them all myself. My arms will remember you tomorrow. | I mounted them all myself. My arms will remember it tomorrow.
A full set. Pirates will take one look and lose their nerve. Or find it. | A full set. Pirates will take one look and think twice.
Every port stuffed with something hard and heavy. I'm proud of you. | Every port filled with something solid and heavy. I'm proud of you.
Bristling, Captain. She looks like she wants a fight and a cuddle after. | Bristling, Captain. She looks like she wants a fight.
Every hole plugged. Don't make that face, I mean the gun ports. | Every gun port plugged. Not a gap anywhere.
More guns than manners. My favourite kind of fleet. | More guns than manners. My favourite kind of fleet.
The decks are heavier and so is my heart. I'll miss handling them. | The decks are heavier and so is my heart. I'll miss those guns.
Mounted, braced and pointing the right way. Mostly. | Mounted, braced and pointing the right way. Mostly.
I've never seen a merchant so eager to fill her ports. | I've never seen a merchant so eager to fill her gun ports.
Lock, stock and broadside. You won't be lonely at sea now. | Lock, stock and broadside. You won't feel alone at sea now.
Iron in every slot, Captain. Fire them gently the first time. | Iron in every slot, Captain. Fire them carefully the first time.
The most packed decks on the coast. People will talk. Let them. | The best-armed decks on the coast. People will talk. Let them.
All mounted. If anyone asks, yes, size matters at sea. | All mounted. If anyone asks, yes, weight of shot matters at sea.
Every gun port satisfied. I'd say the same of you, but I'd blush. | Every gun port satisfied. That's a job well done.
She's carrying more metal than a duchess at a ball. | She's carrying more metal than a duchess at a ball.
Pack it, ram it, point it at someone you don't like. | Load it, ram it, point it at a pirate.
A full broadside. Don't wink at strangers now, darling, they'll think you mean it. | A full broadside. Pirates had better mind their manners.
Mounted the lot. Now go and make a big noise somewhere far from my yard. | Mounted the lot. Now go and make a big noise somewhere far from my yard.
"""

# Roxana Cama, First Mate: low, poised, intimate; every entry a verdict with a wink.
CONTRACT_TAKEN = """
A promise to the Mayor, darling. Do keep it. She remembers the ones who don't. | A promise to the Mayor, Captain. Do keep it. She remembers the ones who don't.
Signed, sealed, and now you're spoken for. | Signed, sealed, and now you're spoken for.
Commitment suits you, Captain. Let's see if you can follow through. | Commitment suits you, Captain. Let's see you follow through.
I've written it in the log in my best hand. Don't make me cross it out. | It's in the log in my best hand. Don't make me cross it out.
Deadlines make you so much more interesting. | Deadlines make you so much more interesting to watch.
Her Worship likes a captain who delivers. On time, darling, and with a bow. | Her Worship likes a captain who delivers. On time, and with a bow.
You said yes very quickly. I'm noting that for later. | You said yes very quickly. I'm noting that.
A fee and a due date. My two favourite kinds of pressure. | A fee and a due date. My two favourite kinds of incentive.
Taken. Now you owe her, and I get to watch. | Taken. Now you owe her, and I get to keep score.
Don't keep a lady waiting, Captain. Especially one with a seal. | Don't keep a lady waiting, Captain. Especially one with a seal of office.
Too late to shake on it, you've signed. I do love a binding arrangement. | Too late to shake on it, you've signed. I do love a firm arrangement.
Another obligation. You collect them the way other captains collect lovers. | Another obligation. You collect them the way other captains collect souvenirs.
Mark the date, darling. Missing it would be terribly unflattering. | Mark the date, Captain. Missing it would be terribly embarrassing.
The Mayor smiled when you signed. I'd be nervous. | The Mayor smiled when you signed. I'd be a little nervous.
Off you go then. Deliver, and come back flushed with success. | Off you go then. Deliver, and come back glowing with success.
You've taken it on. Now let's see how well you handle it. | You've taken it on. Now let's see how you manage it.
Inked in the log. Breach it and I'll ink you into the other log. | Inked in the log. Fail it and the Mayor will write you up herself.
Finish it properly, Captain. Nobody likes a job left half done. | Finish it properly, Captain. Nobody likes a job left half finished.
I've seen you rush things before. Not this one. Take your time. Within reason. | I've seen you rush things before. Not this one. Plan it. Within reason.
Paid on delivery. Like most of the best things in life. | Paid on delivery. Like most of the good things in life.
She'll be watching the horizon for you. So will I, for very different reasons. | She'll be watching the horizon for you. So will I.
You're under contract now. Try to look less pleased about being tied down. | You're under contract now. Try to look less pleased about being committed.
Accepted. I'll keep the page warm for when you come back to sign it off. | Accepted. I'll keep the page ready for when you sign it off.
Promises, promises. This one comes with a fee, so do keep it. | Promises, promises. This one pays a fee, so do keep it.
Duty and silver in one neat bundle. You do spoil yourself. | Duty and silver in one tidy bundle. You do spoil yourself.
"""

BOUGHT_LOT = """
Off the books and into your hold. Our little secret. | Off the market and into your hold. Our little secret.
A private lot, a private sale, a private smile. | A private lot, a private sale, a quiet smile.
Nobody saw a thing, darling. I made sure of it. | Nobody saw a thing, Captain. I made sure of it.
Behind closed doors is where the best deals happen. | Behind closed doors is where the best bargains happen.
Discreet, quick and very satisfying. Just how you like it. | Discreet, quick and very satisfying.
I'll keep this one out of the gossip. Mostly. | I'll keep this one out of the gossip columns. Mostly.
The back-room deal, Captain. You do have a taste for the exclusive. | The back-room deal, Captain. You do have a taste for exclusivity.
Lights low, price agreed, cargo delivered. Lovely evening. | Price agreed, cargo delivered. A lovely piece of business.
Hush now. Some purchases are better whispered. | Hush now. Some purchases are best kept quiet.
A lot nobody else got to touch. How very possessive of you. | A lot nobody else got to bid on. How very possessive of you.
I won't tell the market if you won't. | I won't tell the market if you won't.
Private lots are like private lessons, darling. Expensive, and worth every coin. | Private lots are like private lessons. Expensive, and worth every coin.
Quietly done. Your rivals will find out when it's far too late. | Quietly done. Your rivals will only hear of it when it's too late.
You slipped in, and slipped out with the goods. Smooth. | In and out with the goods. Smooth.
A side door, a handshake and a full hold. My kind of transaction. | A side door, a handshake and a full hold. My kind of business.
Snapped up before anyone else could get their hands on it. Greedy, aren't we. | Snapped up before anyone else could. Quick, aren't we.
Exclusive, Captain. It suits you. | Exclusive, Captain. It suits you.
That lot was waiting just for you. I may have dropped a hint. | That lot was waiting just for you. I may have dropped a hint.
Not in the ledger the market reads. Only in mine, under your name, underlined. | Not in the ledger the market reads. Only in mine.
Bought on the quiet. You're so much louder in other places. | Bought on the quiet. You're usually much louder.
The private lot for the private Captain. I do enjoy your discretion. | The private lot for the private Captain. I do admire your discretion.
I'll pretend I didn't see that. I saw everything. | I'll pretend I didn't see that. I saw everything.
A cosy little arrangement. We should have more of them, you and I. | A cosy little arrangement. We should have more of them.
Sold under the table, darling, and no, you can't come under it too. | Sold under the table, so to speak.
Very hush-hush. I've already forgotten. Ask me again tonight. | Very hush-hush. I've already forgotten all about it.
"""

# Madam Shek Yu-lan, the Pirate Queen's agent: silky and amused.
PROTECTED = """
She counted it twice, darling. Slowly. She likes the feel of your silver. | She counted it twice, Captain. Slowly. She likes the sound of your silver.
You're under her wing now. Mind the claws. | You're under her wing now. Mind the claws.
Her junks will smile at you now instead of biting. Mostly smile. | Her junks will wave at you now instead of firing. Mostly wave.
Such a generous gift. She'll think of you fondly, out on the open sea. | Such a generous gift. She'll think of you fondly.
Safe passage, darling. Paid for, and very much enjoyed. | Safe passage, Captain. Paid for, and very much appreciated.
My mistress adores a merchant who pays promptly. Almost as much as one who begs. | My mistress adores a merchant who pays promptly.
A wise purchase. Her guns are the only thing on this coast that can't be charmed. | A wise purchase. Her guns are the only thing on this coast that can't be charmed.
Tribute received. I'll tell her you were sweet about it. | Tribute received. I'll tell her you were gracious about it.
You belong to her waters now, darling. Swim nicely. | You sail in her good graces now, Captain. Sail nicely.
She'll keep her hands off your cargo. I can't promise the same for me. | She'll keep her hands off your cargo. Lucky you.
Money well spent. Fear is so expensive, and so unflattering. | Money well spent. Fear is so expensive.
Your flag is under her protection. Wave it proudly. And a little suggestively. | Your flag is under her protection. Wave it proudly.
Such a lovely arrangement. I do so enjoy an arrangement. | Such a lovely arrangement. I do so enjoy an arrangement.
She was going to sink you. Now she's merely going to watch you. Closely. | She was going to sink you. Now she's merely going to watch you. Closely.
Paid. I'll light a lantern for you in her window. | Paid. I'll light a lantern for you in her window.
Tied up neatly with a red ribbon, darling. Hers, around you. | Tied up neatly with a red ribbon. Her colours, on your flag.
You may sail without trembling now. Unless you'd like to tremble. I'd allow it. | You may sail without trembling now.
Every junk captain will have your name by morning, and orders to behave. | Every junk captain will have your name by morning, and orders to behave.
She accepts. She always accepts what she's given, in the end. | She accepts. She always accepts tribute graciously.
A kiss of silver, and her fleets look the other way. Romantic, isn't it. | A gift of silver, and her fleets look the other way. Romantic, isn't it.
Protected. Do try not to look so relieved, darling. It's terribly attractive. | Protected. Do try not to look so relieved.
Paid in full. She hates to be left short, and you never disappoint. | Paid in full. She hates to be shortchanged, and you never disappoint.
Safe for now. Come back when it runs out. I'll be here, pouring tea and thinking of you. | Safe for now. Come back when it runs out. I'll be here, pouring tea.
Her favour is warm, darling, and it lasts exactly as long as you pay for it. | Her favour is warm, and it lasts exactly as long as you pay for it.
Clever captain. All this silver makes me sentimental, darling. | Clever captain. All this silver makes me sentimental.
"""

PROTECT_LOW = """
She hates to be kept waiting, darling. So do I. | She hates to be kept waiting, Captain.
Her patience is long, but it isn't endless. Unlike some of my evenings. | Her patience is long, but it isn't endless.
Don't let it lapse, darling. Lapses are so hard to forgive. | Don't let it lapse, Captain. Lapses are so hard to forgive.
Her war junks are already polishing their manners. And their guns. | Her war junks are already polishing their guns.
Come and see me before it runs dry. I'll make renewing a pleasure. | Come and see me before it runs out. I'll make renewing easy.
The ribbon is fraying, darling. She'll want it tied again, tighter. | The ribbon is fraying, Captain. She'll want it tied again.
Every month you wait, she grows a little more curious about your cargo. | Every month you wait, she grows a little more curious about your cargo.
I've kept your seat warm at my table. Don't make me give it away. | I've kept your seat at my table. Don't make me give it away.
She remembers who stopped calling. She remembers in great detail. | She remembers who stopped calling. In great detail.
A gentle reminder, darling. The next one won't be gentle. | A gentle reminder, Captain. The next one won't be gentle.
Renew, and she keeps looking the other way. Forget, and she looks right at you. | Renew, and she keeps looking the other way. Forget, and she looks right at you.
Your protection is wearing thin. Like my silk. Pay attention. | Your protection is wearing thin. Pay attention.
Time to visit me again, darling. I'll pretend I haven't been counting the days. | Time to visit me again. I'll pretend I haven't been counting the days.
Tick, tock. The tea's going cold, and so is her affection. | Tick, tock. The tea's going cold, and so is her goodwill.
She gave you safe waters. She'd love a little something back. | She gave you safe waters. She'd like a little something back.
Don't make her come looking for you. She's terribly thorough when she searches. | Don't make her come looking for you. She's terribly thorough.
The arrangement is almost spent, darling. Shall we arrange something more? | The arrangement is almost spent. Shall we arrange another?
Her junks have your name on a list. For now it's the nice list. | Her junks have your name on a list. For now it's the nice list.
I'd hate to see your pretty fleet scratched. Renew, darling. | I'd hate to see your fleet scratched. Renew, Captain.
Silver keeps her sweet. Without it she's merely interesting. | Silver keeps her sweet. Without it she's merely interesting.
A merchant who renews early sleeps well. And not alone, I hear. | A merchant who renews early sleeps well.
The sea is very wide, darling, and her memory is very long. | The sea is very wide, and her memory is very long.
I'll have the brush and ink ready. And something stronger, if you're nervous. | I'll have the brush and ink ready. And tea, if you're nervous.
Loyalty is cheaper than repairs, darling. Ask Tang Wai-lin. | Loyalty is cheaper than repairs, Captain. Ask Tang Wai-lin.
Don't run out on her. It's her least favourite thing a captain does. | Don't let it run out. It's her least favourite thing a captain does.
"""

_bank("m.repaired", REPAIRED, "Repairs done for {cost}. ",
      ["Repairs done. ", "She's mended, Captain. ", "All fixed. ", ""])
_bank("m.cannons_filled", CANNONS_FILLED, "Mounted {n} cannons across {ships} ship(s) for {cost}. ",
      ["Guns mounted, Captain. ", "Every mount filled. ", "All guns aboard. ", ""])
_bank("m.contract_taken", CONTRACT_TAKEN, "Taken: {what}, by the end of {due}. It pays {fee}. ",
      ["Commission taken. ", "It's yours, Captain. ", "Agreed. ", ""])
_bank("m.bought_lot", BOUGHT_LOT, "Bought {qty} {good} from the private lot for {cost}. ",
      ["The private lot's yours. ", "{good} from the private lot. ", "Quietly bought. ", ""])
_bank("m.protected", PROTECTED, "Paid {cost} to {pirate}. Her fleets will leave you be for {months} months. ",
      ["Tribute paid to {pirate}. ", "{pirate} has her silver. ", "Paid, Captain. ", ""])
_bank("l.protect_low", PROTECT_LOW, "Your arrangement with {pirate} runs out in {months} month{s}. Renew it in {home}. ",
      ["Your arrangement with {pirate} is running out. Renew it in {home}. "])
