"""The second helping (27 Nov 2026; spice_text.py): Lau Siu-wah's new buy and sell lines.

One line each as "screen wink | family wink". The receipt and the spoken opening are added by spice_text.py.
"""

BOUGHT = """
That's a big order, darling. I mean odour. No. I mean order. Mostly. | That's a big order. I mean odour. No, order. Mostly.
Welcome to my stockroom, where the prices are firm and so is the handshake. | Welcome to my stockroom, where prices are firm and so is the handshake.
Take it all. Wait, that's my line. Take two: take it all, darling. | Take it all. Wait, let me try that again with more dignity. Take it all.
I'd wrap it for you, but you look like you enjoy unwrapping. | I'd wrap it for you, but unwrapping is half the fun.
A pleasure to stuff your hold. Strike that. To stock it. Strike nothing, I meant both. | A pleasure to stuff your hold. Stock it, I mean. Strike that from the ledger.
You came in browsing and left bulging. My favourite sort of captain. | You came in browsing and left loaded. My favourite sort of customer.
Stack it, strap it, and if it shifts in the night, go down and comfort it. | Stack it, strap it, and check on it in the night.
My abacus just got all hot and clicky. Look what you've done. | My abacus is clicking like a cricket. Look what you've done.
Buy me dinner next time. You've already bought everything else. | Buy me dinner next time. You've bought everything else.
Sold to the Captain with the wandering eye and the very steady purse. | Sold to the Captain with the sharp eye and the steady purse.
I said handle with care. You heard handle with flair. I'll allow it. | I said handle with care. You heard flair. I'll allow it.
Goodness, all that at once? Most captains need a little rest halfway through. | All that at once? Most captains need a sit down halfway.
It's a steal. No, you paid. Cut! It's a bargain. We'll go again. | It's a steal. No, you paid. Cut! It's a bargain.
Your cargo's so snug down there I'm thinking of renting the space beside it. | Your cargo's so snug I'm thinking of renting the space beside it.
I'll let you have it. The cargo, Captain. Eyes up. | I'll let you have it. The cargo, Captain. Pay attention.
Lift with your knees, darling. What you do with them afterwards is your own affair. | Lift with your knees, Captain. Your back will thank you.
That purse opened very quickly. Does everything open that quickly, or just for me? | That purse opened quickly. I'm flattered.
The porters are sweating, I'm fanning myself, and you haven't even taken your coat off. | The porters are puffing, I'm fanning myself, and you look perfectly fresh.
I'd give you a discount, but then you'd think I was easy. I'm merely available at market price. | I'd give you a discount, but then you'd think I was easy to haggle with.
Pack it tight. A little jiggle on the open sea is nobody's friend. Almost nobody's. | Pack it tight. Loose cargo is nobody's friend.
Congratulations, it's a cargo. Seven crates, no sleep, and it has your nose. | Congratulations, it's a cargo. No sleep for you now.
I've had shorter courtships than that purchase, and far cheaper ones. | I've had shorter friendships than that purchase.
Hold please. Hold, please. One of those is a request and one is where it goes. | Hold please. One of those is a request and the other is where it goes.
Oh, I dropped my stylus. No, don't get it. All right, get it. Slowly. | Oh, I dropped my stylus. Would you mind? Thank you.
Nothing says romance like a signed receipt and both of us pretending we didn't haggle. | Nothing says friendship like a signed receipt after a long haggle.
"""

SOLD = """
Gone! And I barely got my fingers on it. Next time linger. | Gone already, and I barely had time to count it.
You unload beautifully. Has anyone told you? Anyone in writing? | You unload beautifully, Captain. Has anyone told you?
I'll show you the money. That's it. That's the whole show. Encore costs extra. | I'll show you the money. That's the whole show. Encore costs extra.
Cash on the counter. I'd put something else on it, but it's a very old counter. | Cash on the counter. Mind the wobbly leg.
I pay on the spot, darling. Ask me where the spot is some other time. | I pay on the spot, Captain. Every time.
Strike my last remark. I called it a lovely package. I stand by it, but strike it. | I called it a lovely package. A parcel. A crate. Let's say crate.
Your profit margin is showing. No, don't tuck it in. | Your profit margin is showing. No need to hide it.
That sale was so smooth I need to sit down, and I'm already sitting on you know whose ledger. Mine. Mine! | That sale was so smooth I need to sit down. Oh. I am sitting.
You came, you saw, you flogged it. | You came, you saw, you sold it.
I bit the coin to test it and now you're staring. It's purely professional. | I bit the coin to test it. Purely professional.
Take your silver and your smirk and come back with something bigger. | Take your silver and your grin and come back with something bigger.
Sold, bagged and gone. I don't even get to cuddle it goodbye. | Sold, bagged and gone. I didn't even get to say goodbye.
From your hold to my shelf. It's the most intimate thing two merchants can do before lunch. | From your hold to my shelf, all before lunch.
You squeezed me for every copper. I admire the grip. | You got every copper out of me. I admire the persistence.
Count along with me. One, two, oh, I've lost my place. Start again, and this time don't breathe on my neck. | Count along with me. One, two, oh, I've lost my place. Start again.
Such a tidy exit. You'd make a wonderful burglar, or a terrible houseguest who leaves early. | Such a tidy exit. You'd make a wonderful burglar.
My buyers are queuing, panting and waving banknotes. Same as every payday, really. | My buyers are queuing and waving banknotes. A lovely sight.
That's a handsome sum. Handsome. I'm talking about the sum. Quit posing. | That's a handsome sum. The sum, Captain. Quit posing.
Money in, goods out, and nobody got slapped. A good morning for both of us. | Money in, goods out, and no arguments. A good morning.
I paid top price. I like being on top. Of the market. Cut, cut, cut. | I paid top price. Top of the market. Cut! One more time.
You drained my cash box. I hope you're proud. You look proud. It suits you. | You drained my cash box. You look very proud of yourself.
A quick sale is nothing to be ashamed of, darling. It happens to the best of traders. | A quick sale is nothing to be ashamed of. It happens to the best traders.
Parting with it already? You hardly knew each other. One voyage and you're done. | Parting with it already? One voyage and you're done.
Ink's wet, silver's warm, and I've signed my own name wrong. You're a distraction. | Ink's wet and I've signed my own name wrong. You're a distraction.
"""

SOLD_LOSS = """
Ooh, a loss. Come here, let me kiss the ledger better. | Ooh, a loss. Let me pat the ledger better.
You took a bath on that one, and you didn't even invite me. | You took a bath on that one, Captain.
Bottoms up! No, prices down. I always get those two muddled. | Chin up! The price went down, but you needn't.
Selling it cheap? Nobody wants to be that easy, darling. Not even my goods. | Selling it cheap? Even my goods have more pride.
Your profit slipped out while you weren't looking. They do that when neglected. | Your profit slipped out while you weren't looking.
That went down faster than my first marriage. | That went down faster than a bad anchor.
It's not the size of the loss, darling, it's how you explain it to the bank. | It's not the size of the loss, it's how you explain it to the bank.
Let's call that a rehearsal. Next take, try buying low. | Let's call that a rehearsal. Next time, buy low.
Red ink on you again. I'd offer to help you out of it, but that's my day off. | Red ink on you again. Better luck on the next voyage.
You lost your shirt. Well, most of it. I'm not complaining. | You nearly lost your shirt. Button up and try again.
"""

SOLD_STORE = """
Hold and warehouse, both stripped to the boards. Somebody was eager. | Hold and warehouse, both cleared to the boards. Somebody was eager.
You emptied everything. Check your pockets while you're at it. May I? | You emptied everything. Do check your pockets too.
Two rooms cleared in one go. Most people only manage the front one. | Two rooms cleared in one go. Impressive.
Front hold, back room, nothing spared. You're thorough in all the right places. | Front hold, back room, nothing spared. Very thorough.
That echo is your warehouse. Say something saucy into it. | That echo is your warehouse. Shout hello.
Spring cleaning, is it? I do love a captain in an apron. Briefly. Only the apron. Cut! | Spring cleaning, is it? An apron would suit you.
All gone. Even the crate you were sitting on. Do stand up, darling. | All gone. Even the crate you were sitting on.
Ship bare, shelves bare. Keep your coat on, one of us should be decent. | Ship bare, shelves bare. The mice are filing a complaint.
The whole lot! I need a moment, a fan and a much larger purse. | The whole lot! I need a moment and a much larger purse.
You had a stash and you didn't hold back a thing. I like a captain with nothing left to hide. | You didn't hold back a thing. Nothing left to hide.
"""

PRODUCT_BOUGHT = {
    "ambergris": """
It's whale. Don't ask which end. I asked once and was told in detail. | It's from a whale. Don't ask which end.
Smells dreadful now and divine later, like several people I've kissed. | Smells dreadful now and lovely later, like some people at breakfast.
I tried to weigh it and it stuck to me. We're a couple now. Congratulate us. | I tried to weigh it and it stuck to me. We're very close now.
A dab behind the ear and the whole harbour follows you home. Choose your dab wisely. | A dab behind the ear and the whole harbour follows you home.
""",
    "camphor": """
One sniff and my sinuses stood to attention. First thing all day. | One sniff and my sinuses stood to attention.
Packs your drawers beautifully. The furniture kind, darling. | Keeps your drawers fresh, Captain. The furniture kind.
It's cooling. You may need it after the price. Or after me. | It's cooling. You may need it after that price.
Crystals so sharp they could talk you out of your clothes and into mothballs. | Crystals so sharp they could clear a ballroom.
""",
    "ginseng": """
That one's shaped like a little fellow with big plans. Don't stare, you'll encourage it. | That one's shaped like a little man with big plans.
Chew a sliver and you'll be up all night. Doing accounts. Heroically. | Chew a sliver and you'll be up all night doing accounts.
Forked, hairy and expensive. I've courted worse. | Forked, hairy and expensive. I've done business with worse.
It restores vigour. I gave some to my porter and now the porter won't leave the loading dock. Or stop singing. | It restores vigour. My porter had some and hasn't stopped singing.
""",
    "jade": """
Cold when you first touch it. Give it a minute in your hands. We all improve that way. | Cold when you first touch it. Give it a minute.
I polished it on my own sleeve. And then somewhat past my sleeve. | I polished it on my own sleeve until it shone.
A jade dragon with its tongue out. I didn't carve it, I merely approve. | A jade dragon with its tongue out. I merely approve.
Hard, smooth and never complains. Take notes, Captain. | Hard, smooth and never complains. A model passenger.
""",
    "marijuana": """
I only sampled a leaf, darling, and now your trousers are fascinating. As in the stitching. | I only sniffed a leaf and now your buttons are fascinating.
It's rope fibre. That's what we're telling customs. Very relaxing rope. | It's rope fibre. Very fine, very relaxing rope.
I lost count of the bales, then the money, then my slippers. Take two. What were we doing? | I lost count of the bales, then the money, then my slippers. What were we doing?
One whiff and the crew will want biscuits, a lie down and each other's company. | One whiff and the crew will want biscuits and a nap.
Roll it, stack it, and whatever you do, don't let the ship's cook near it. | Stack it neatly, and don't let the ship's cook near it.
""",
    "opium": """
Keep it sealed. I sampled the aroma and proposed to a barrel. The barrel's thinking. | Keep it sealed. One whiff and I was chatting to a barrel.
It makes people horizontal, darling. I have other methods, but they take longer. | It makes people very sleepy. Handle it with respect.
Dark little cakes, and not the sort you serve with tea. I learned that the hard way. | Dark little cakes, and not the sort you serve with tea.
Mind you don't nod off on the job. That's my job to prevent, and I use a hatpin. | Don't nod off on the job. I keep a hatpin for that.
It's sticky, it's pricey and it clings all night. We've all had one of those. | It's sticky, pricey and it clings. Wash your hands.
""",
    "pearls": """
I counted them against my throat to be sure. Then counted again, for fun. | I counted them twice, purely to be sure.
Pearl necklace, pearl earrings, pearl everything else. Don't ask about everything else. | Pearl necklaces, pearl earrings, pearl buttons. Very smart.
One rolled down my collar. You may look for it. No. Yes. No. Ask again later. | One rolled down my sleeve. I'll fetch it myself, thank you.
An oyster worked very hard for these. I hope somebody thanked it properly. | An oyster worked very hard for these. Do thank it.
""",
    "sandalwood": """
Fine, hard wood with a lovely scent. I'm talking about the cargo, put your eyebrows down. | Fine, hard wood with a lovely scent. Do sniff politely.
Carve it into a fan and cool yourself off. You're looking warm. | Carve it into a fan and cool yourself off.
I got a splinter. Suck it out? No, a needle. Cut! A needle, please. | I got a splinter. A needle, please. Gently.
Burns long and smells wonderful. My standards for company in a nutshell. | Burns long and smells wonderful. Everything I ask of a candle.
""",
}

PRODUCT_SOLD = {
    "ambergris": """
The perfumer kissed it, then me, then asked which of us was for sale. | The perfumer kissed the crate. I didn't know where to look.
Sold! Whatever the whale did to produce it, send the whale my compliments. | Sold! Do send the whale my compliments.
Soon half the ladies in town will smell irresistible. I'm raising my kissing rates. | Soon half the town will smell wonderful.
A lump of grey nothing for a mountain of silver. I've had dates like that, in reverse. | A grey lump for a mountain of silver. What a world.
""",
    "camphor": """
All sold. Every moth in the East has gone into mourning. | All sold. Every moth in the East is in mourning.
The buyer rubbed some on his chest right at my counter. Nobody asked him to. | The buyer rubbed some on his chest at my counter. Nobody asked him to.
Clear head, full purse. Now what shall we do to cloud it again? | Clear head, full purse. A fine way to end the day.
Gone in a whiff. I'd say the deal was nothing to sneeze at, but I just did. Retake! | Gone in a whiff. Nothing to sneeze at. Ah. Excuse me.
""",
    "ginseng": """
Three mandarins fought over the last root. The winner was walking very tall. | Three mandarins fought over the last root.
The old gentleman who bought it left at a gallop. His wife sends a thank you. | The old gentleman who bought it left at a gallop.
Root sold, rooted in profit. I'll stop. I won't stop. | Root sold, and you're rooted in profit. I'll stop now.
Every apothecary in town is smiling and none of them will say why. | Every apothecary in town is smiling.
""",
    "jade": """
The buyer stroked it for a full minute before paying. I charged for the minute. | The buyer admired it for a full minute. I charged for the minute.
Green goes out, silver comes in, and I'm only slightly green with envy. | Green goes out, silver comes in. I'm slightly green with envy.
Sold to a widow with excellent taste and a much younger gardener. | Sold to a widow with excellent taste and a very good gardener.
You're jaded now. Get it? I'll see myself out of my own shop. | You're jaded now. Get it? I'll see myself out.
""",
    "marijuana": """
The buyer paid, then paid again, then thanked a lamp. Keep it all. | The buyer paid, then thanked a lamp. Odd fellow.
Sold! The whole warehouse next door is humming and craving dumplings. | Sold! The warehouse next door is humming and craving dumplings.
High price. Very high. Higher than my hemline on payday. | A high price. Very high. Practically in the clouds.
I wrote the receipt in rhyming couplets. I don't know why. It's your fumes. | I wrote the receipt in rhyme. I don't know why.
Gone to a gentleman who says he's buying it for rope. He's never been near a boat. | Gone to a gentleman who says it's for rope. He has never seen a boat.
""",
    "pearls": """
She wore them out of the shop, and from what I saw, very little needs adding. | She wore them out of the shop, looking splendid.
Clutch your pearls, darling. Oh, you can't. You sold them. | Clutch your pearls, Captain. Oh, you can't. You sold them.
The buyer dropped one down her bodice and asked for volunteers. I went on my break. | The buyer dropped one and the whole shop joined the hunt.
Cast pearls before swine and the swine pay handsomely. Lovely swine. | The pig farmer next door paid handsomely for your pearls. Don't ask.
""",
    "sandalwood": """
Sold to a monk who blushed at the price. Only at the price, he assures me. | Sold to a monk who blushed at the price.
All that good wood gone to good homes. I shall miss handling it. | All that good wood gone to good homes.
The carver says it's perfect to work with. Warm, firm and doesn't talk back. | The carver says it's perfect to work with.
Wood you look at that profit. Wood you. I'm so sorry. Take two. Splendid profit. | Wood you look at that profit. I'm so sorry. Splendid profit.
""",
}
