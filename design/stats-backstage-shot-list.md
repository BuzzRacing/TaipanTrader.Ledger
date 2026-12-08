# Harbor Activity: backstage shot list

For approval. Nothing is queued or rendered until this list is approved.

## The idea

Harbor Activity is the page behind the curtain, so its hosts are caught behind the curtain too: the same nine
women, in the same costumes, half-ready or off duty. Every host gets two moments:

- **A. Getting ready** to go on: dressing, lacing, pinning, checking her lines.
- **B. Off set**: between scenes, feet up, doing something that has nothing to do with her job.

## Rules for every shot

- **Setting:** backstage at an 1860s playhouse on the Hong Kong waterfront. Gaslit dressing mirrors, costume
  rails, sea chests used as seats, rope rigging and sandbags, painted harbor flats leaning against the wall,
  playbills pinned up. No modern objects: no cameras, clapper slates, electric bulbs or folding plastic.
- **Look:** the game's painted style. Each woman's face and garment come from her Persona Sheet, as the other
  picture tools read them.
- **Framing:** upright portrait, three-quarter length, the same shape as the chapter pictures on the page now.
  She sits on the side the chapter needs, with calm space toward the page text.
- **Matched pairs:** every still is rendered twice from the same seed, pose, framing and light.
  - **Clean:** the garment or a dressing robe is closed. Filed not NSFW. Shown when Family Friendly is on.
  - **NSFW:** the same garment or robe is open. Filed NSFW. Shown when Family Friendly is off.
  - A pair is only accepted when both halves read as the same moment. A half that drifts is re-rendered,
    not paired with something close.
- **Clips:** one short silent loop per host (about four seconds), made from her "A" still, in both versions.
  Small movements only, so the loop does not jump.
- **Filing:** kind `persona`, tags `backstage` and `stats`, so only Harbor Activity picks them up and the game's
  other screens do not.
- **On the page:** a chapter shows a backstage clip first, then a backstage still, then falls back to the
  pictures it uses today. A Clean / Uncensored switch in the masthead flips every chapter at once, so both
  halves of a pair can be compared.

## The shots

Each line is one matched pair. "Clip" is the motion for that host's loop.

### Health check: Céleste Vautrin, bookkeeper
- **A.** At a dressing mirror ringed with gas lamps, pinning up her hair with a pen held in her teeth, the ledger
  propped against the glass. *Clip:* she slides the last pin in and glances at the viewer in the mirror.
- **B.** Curled in a wing chair with her spectacles pushed up, reading a French novel tucked inside the ledger's
  cover.

### Activity over time: Admiral Li Yue, pirate queen
- **A.** Standing while she buckles her sword belt, one boot on a sea chest, coat hanging from one shoulder.
  *Clip:* she pulls the buckle tight and lifts her chin.
- **B.** Stretched out in a canvas chair, boots up on a sandbag, fanning herself with the folded playbill.

### Harbor clock: Mrs. Evelyn Marlowe, registrar
- **A.** At the stage door with her brass watch open in one hand and a teacup in the other, plainly waiting on
  everyone else. *Clip:* she snaps the watch shut and raises one eyebrow.
- **B.** Seated at a prop desk, gloves off, quietly correcting the playbill's spelling with a pencil.

### Voyages: Roxana Cama, first mate
- **A.** Being laced into her corset by unseen hands, holding a rigging rope for balance, her hat waiting on a
  wig stand. *Clip:* the laces draw in, she catches her breath and laughs.
- **B.** Sitting on a coil of rope sharing a bottle with nobody in particular, hat tipped over one eye.

### What gets used: Lau Siu-wah, comprador
- **A.** Fastening the frog buttons at her collar in a hand mirror, trade counters stacked on the vanity where
  the powder should be. *Clip:* she fastens the last button and flicks a counter into the air.
- **B.** Kneeling on a cushion playing mahjong against herself across a costume trunk, and winning.

### Where it catches: Anahit, gamemaster
- **A.** Touching up her lipstick in a small mirror, customs stamps and ink pads scattered across the vanity.
  *Clip:* she presses her lips together, then stamps the mirror's corner.
- **B.** Lying back on a chaise with her shoes off, shuffling a deck of cards one-handed.

### Time at the table: Tang Wai-lin, shipwright
- **A.** Tying her work apron at the back, a mallet tucked under her arm, wood shavings still in her hair.
  *Clip:* she pulls the knot tight and shakes the shavings loose.
- **B.** Asleep sitting up against a painted harbor flat, sandglass run out beside her, a ship model in her lap.

### Voices: Tilly, town crier
- **A.** Warming up her voice with one hand on her ribs and her bell stuffed with a stocking so it stays quiet.
  *Clip:* she takes a breath, opens her mouth to shout, and thinks better of it.
- **B.** Perched on a stack of the Gazette eating a bun, reading her own notices and enjoying them.

### Most viewed: Fan-Tan Bella, bookmaker
- **A.** Seated at her mirror looking at the viewer through it, choosing between two pairs of earrings.
  *Clip:* she holds one earring to her ear and winks.
- **B.** Cross-legged on a costume trunk sorting a fan of her own portrait cards, favourites set to one side.

## Counts

| | Clean | NSFW | Total |
|---|---|---|---|
| Stills (9 hosts, 2 moments) | 18 | 18 | 36 |
| Clips (9 hosts, 1 each) | 9 | 9 | 18 |

## Order of work, once approved

1. Queue the 18 still pairs with a new tool built on the existing pair tools, with `--dry` to print prompts first.
2. Anthony reviews the pairs in the Media Library and rejects any half that does not match.
3. Queue the clips from the approved "A" stills.
4. Add the backstage preference and the Clean / Uncensored switch to the page; deploy when told to.

## Open choices

- **Playhouse or film set.** This list uses an 1860s playhouse so nothing modern appears in a painted period
  world. A film-set version (canvas chairs with names, clapper slate) is a wording change to the setting line.
- **How bare the NSFW half is.** This list opens the garment and stops there, as the existing persona pairs do.
