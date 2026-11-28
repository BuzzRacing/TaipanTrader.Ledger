# The Captain's Manual: house style

**Marker: 27 November 2026.** Anthony approved the Market chapter and its purse lesson as the model for the rest of
the Manual ("This is our model going forward"). Read this before building or changing any chapter. The lesson's
own rules are in `manual-spec.md`; where an older line about looks disagrees with this note, this note wins.

Reference code: `web/manual.js`, `web/manual.css`, `web/lesson.js`, `web/lesson-orders.js`, `web/lesson-desk.js`,
`web/lesson.css`.

## The book

- Two pages. **Left** (cream paper, about 2/5): who teaches it, what to know. **Right** (the game's dark deck,
  about 3/5): the practice.
- Narrow screens stack the pages; phones put the persona above the words.

## Colour and type

- Take them from Admin > Look & Style: `--deck-*` colours and `--serif`, `--sans`, `--special` fonts. No colours of
  our own for things the deck already names.
- Jade = good, oxblood = bad and the red buttons, brass = headings, trim and "better", ivory = text.
- Meters and health bars run brass, orange, oxblood: never teal.
- The right answer to a lesson's question is not always in the same place.
- A choice of two to four actions is drawn as the sea battle's buttons (`.sf-scope` > `.sf-btns` > `.sf-btn`):
  a short serif title over one small line, never a row of plain buttons. Retreat's green is brass here.
- **No pale aqua** (`--jade-hi`) in lesson panels. Good figures use jade mixed into ivory.
- Text is a step larger than the game's: left page body about 1.18rem, nothing important under about .9rem.
- Headings are the game's: serif, with a brass rule fading out to the right. Captions in `--special`.

## Persona

| Where | Treatment |
|---|---|
| Left page | Large, flush to the top and left edges, faded right and down into the paper. Words take the right half, so the face has the left half |
| Practice panel | Large, flush right, faded left, name and title in white at the bottom right |
| Result | No frame: full page height, flush right, faded left |
| While something plays (a voyage) | Panel slides short so the action is visible, then slides back |

- A practice panel keeps its height from the question to the control below it: never shrink it to fit the control
  on screen (only a voyage does that).
- Use `Tutor.panel(cast, step, mood, words)`. One picture per scene (here: per port, and one for the result). A
  picture never changes or blinks while the player is still in that scene; a tap brings another.
- No two pictures of a persona on one page are the same: the practice panel leaves out what the left page shows
  (so with a single clip, the left page has the clip and the panel her stills).
- A persona's profile pictures (no emotion asked: portrait, speaking, idle) rotate at random through all her
  stills and clips, everywhere in the game, and a chapter opened again deals new ones. A request for an emotion or
  a moment still takes her clip for it first (`media.js`, `tests/media_rotate_test.cjs`).
- Pictures and clips come from the Media Library; Family-friendly screens get clean ones only.

## Game objects: use the game's own

| Object | Use |
|---|---|
| Card, headings | `.deck .card`, its `h2` |
| Market header and row | `.mk-head`, `.mk-table`, `.mk-ico`, `.mk-name`, `.mk-price`, `.mk-have` |
| Slider | `.mk-range` with `barStyle()` |
| Buy / Sell button, profit tag | `.mk-act`, `.mk-go`, `.mk-pl` |
| Trade all, Cancel | `.mk-all`, `.mk-allcargo`, `.mk-cancel` |
| Confirm box | `.veil` + `.modal.purse-ask` |
| Main action | `button.primary`; Set Sail with its ship icon, in serif |
| Trade sums | `web/market-trade.js` (never a second copy) |
| Art | `Media.choose` / `Media.html` for cargo, port and ship pictures |

Agreed differences from the game: **silver in K, M, B** from $10,000 (`shortMoney()`; quantities stay in full), and
**no Max buttons** (advanced). A control opens as it does in the game: the slider at the cargo aboard, nothing
lined up. A new control copies the game's markup first and is restyled only if Anthony asks.

## Layout and art

- Compact: a result fits one view on a desktop. Related figures share a row (three stats; port → port).
- Product and place art is large, unframed, flush right and faded left. **No round thumbnails.**
- Cargo cards (`cardHtml()`): 1860 trading cards in cream stock with a double rule, a contraband stamp; tap to
  enlarge.

## Lesson pattern

A chapter with several lessons lists them, in teaching order (`LESSONS` in `manual.js`), under its open chapter tab
and as folder tabs above the right-hand page, never in a row on the page (approved 28 November 2026; How to win's
stages are shown the same way). Folder tabs need room in the title bar: two show from 1024 wide, three or four from
1200; the list under the chapter is always there. A result's last button reads **Next Lesson** until the chapter's
last one. Each lesson is its own file on the shared `LessonKit` (`lesson.js`): `lesson-orders.js` is the model for a new
one.

1. Short goal and one question that unlocks the control.
2. Practise with the game's controls on a throwaway game; **Start again** always there.
3. Result: lesson name and grade on one row. A pass is celebrated (gold, confetti, a large grade) and says what was
   learned; anything else says "Not quite yet".
4. Well / badly / better move washed in jade / oxblood / brass.
5. **Start again** (red, left) and **Next Chapter** (jade, tick, right) on one row.

- A persona's face may change within a scene only where the game's own screen does it, and then it must match what
  is happening: pass `Tutor.panel` a list of picture roles in order of preference.
- **Next Chapter / Next Lesson stays grey** until the attempt is "Lesson complete".
- Her line on the left page is a captain's note (lacquer, double brass rule, rivets, a great quote mark); buttons
  turn solid brass on hover and focus.
- A cargo inside a control is drawn as the Market's row draws it (`.mk-table`, `.mk-ico`, `.mk-name`): the square
  picture flush left with its brass ring, the name beside it. Never a stretched block or a backdrop.
- Never write "dice" in the Manual: say luck.

A desk or panel from another screen (the Port Authority's is the first) reuses that screen's own markup and
stylesheet, with the same differences as the Market: K, M and B, large unframed art in place of round thumbnails,
no pale aqua. A chapter with one lesson shows no lesson tabs.

Respect reduced motion. Page wording goes in `manual_text.py`; spoken lines follow the house voice, with a family
version and no numbers.

## Before calling a chapter done

- Check 1680 and 1280 wide and a phone width.
- Try it with every item it can pick, on the Pi's settings as well as this PC's (the luxury cargo was missed once).
- Run `tests/manual_test.py`, `manual_family_test.py`, `practice_test.py`, `lesson_page_test.py`,
  `house_voice_test.py`.
