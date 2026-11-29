# Persona look consolidation plan

28 Nov 2026. Nothing here is built yet. This is the plan and the findings behind it.

## The short version

Give every persona one **Persona Sheet**: a set of small named fields on her Cast card. One function, the
**composer**, turns sheet + look + shot + mood into a prompt. Everything that makes a picture of her
(the Cast button, the Media Gallery, recipes, every Queue tool) asks the composer and writes no look
text of its own. Everyone with a face in the game gets a card.

## What is wrong today (found by reading the code)

1. **Her look is written down in at least three places that disagree.**
   - `persona_prompts_v2.py` `LOOKS` (the costume ladder, light, pose, motion), plus separate `CLEAN`,
     `NUDE`, `MASTER` tables.
   - `tools/persona_looks.py` `LOOKS` (a second, shorter description used by rot, pick poses and recipes).
   - `cast.py` `CHARACTERS` (the original prompts, still there as a fallback).
   - Example, Fong Mei-lin: v2 says "oxblood brocade jacket", `persona_looks` says "a gold brocade jacket".
     The crier is tobacco-leather in one and scarlet in the other; the Silver Queen is dark silk vs plum.
2. **The Cast prompt box only half works.** `identity_from_prompt` (persona_prompts_v2.py:296) finds her
   identity by searching the box for the exact topless costume sentence that lives in code. Edit the costume
   wording in the box and the search fails silently: the other looks quietly go back to the code's
   identity. Costume, light, pose, clean and nude wording cannot be edited from Admin at all.
3. **About 20 Queue tools carry their own copy of a face.** Battle sets (Li Yue, Shek, Powder), Roxana's
   crier/storm/rot sets, Tilly's weather, Tang's shipyard, the manual moods, the admin headers, the table
   story art, the wardens' clean set. `tools/manual_mood_prompts.py` says outright that Cast edits do not
   reach it. Another 13 tools do use the shared builder.
4. **The browser builds prompts too.** `web/media-admin.js` has its own mood phrases, its own
   clean/nude rewriting, and `PORT_WOMEN` (lines 587-650): written-out looks for 40 port women.
5. **People with pictures and no card.**
   - 40 port women (keeper, ship master, mayor, tax lady per port) exist only in `media-admin.js` and are
     filed under the port, not under a person. `cast.py` calls the mayor/keeper/shipmaster ones RETIRED.
   - The per-port Mayors: 20 literal prompts in `tools/queue_mayor_pictures.py`, plus Nagasaki's own tool.
     Nine more tools slice those strings.
   - Guest captains (`captains.py`).
   - `mayor_cast.py` and `port_cast.py` are imported by nothing.
6. **A picture only knows "NSFW yes/no".** Sultry, boudoir, topless, nude and clean exist only in prompt
   wording. The flag is guessed from words in the prompt (`media.py` `nsfw_from_prompt`).
7. **Some pictures do not fit their slot.** Tax ruling pictures are made 16:9 but shown in a roughly 5:8
   column. Battle speaker columns are about 1:2 and get 3:4 pictures.

Not checked: the live library and settings on the Pi. I read the dev copies only (dev `settings.json`
holds 23 of the 44 cast; the rest are seeded at load).

## The Persona Sheet

One record per persona, edited on her Cast card. Fields, with Fong Mei-lin's current wording dropped in:

| Field | What it is for | Fong Mei-lin today |
|---|---|---|
| Heritage | Goes in every picture | Chinese |
| Age | Already on the card; the composer writes "(age 37)" itself | 37 |
| Face, hair and build | Goes in every picture. The part that must never drift | upswept black hair, commanding |
| Role | Home shots | the commanding Port Authority officer of Shanghai |
| Home setting | Home shots only; scenes replace it | standing on the Bund customs house steps, clerks and cargo behind her |
| Signature props | Home shots; scenes may keep or drop | gold-embroidered riding gloves and a customs baton |
| Expression | Default; a mood replaces it | imperious half-smile |
| Light | Her own light | crisp Bund morning light, bright and glossy, crisp rim light on her hair |
| Wears: clean | Family screens | fitted oxblood brocade jacket buttoned over a black silk blouse, high collar, gold-embroidered riding gloves |
| Wears: sultry | | brocade jacket open to the navel over a black corset, gold riding gloves, high boots with a bare thigh above them |
| Wears: boudoir | | brocade jacket open and off her shoulders, black corset unlaced, the baton tapped against a gloved palm |
| Wears: topless | | completely topless in an open brocade jacket and riding gloves, baton resting across her shoulders like she owns the staircase |
| Wears: nude | | completely naked except for riding gloves and tall boots, baton across her shoulders... |
| Outer garment | Short form for scenes that dress everyone alike (rot, pick, group shots) | an oxblood brocade jacket and riding gloves |
| Pose | Default pose | standing one step above the viewer with her hip cocked, tapping the baton against her glove |
| Wide scene | Wallpaper / master shot | alone on the Bund customs house steps at dawn, the whole skyline of ships and godowns behind her |
| Motion | Video clips | baton tapping, brocade shifting in the river wind, a slow lift of one eyebrow |

Why split identity into "every picture" and "home shots": that split is the reason `persona_looks.py`
exists. A storm or battle picture needs her face and build without the Bund steps. Today that means a
second hand-written description. With the split it is the same sheet.

**Shared pieces, edited once for the whole cast** (the Art Bible page becomes their editor):
- The style line for each look (today `TAIL` and `MASTER_TAIL`).
- The mood library (today in three places: `SPICE_MOODS`, `queue_persona_pairs`, `media-admin.js`).
- The shot list, below.
- The adult anchor. Shown, never editable. The composer always writes "unmistakably adult ... (age N)"
  from the Age field, which is already clamped to 18+.

## Shots: what the screens need

Nearly every slot crops with the focus 8-22% from the top. So every shot says: face in the top fifth,
head and shoulders centred.

| Shot | Shape | Used by |
|---|---|---|
| Portrait | 3:4 | Cast card, speaking card, ledger card, deck stage (cropped square), chronicle, table |
| Tall column | about 9:16 | Battle speaker columns, promotion, jail, legend, robbery, commission |
| Wide master | 16:9 | Ledger wallpaper (text over it), certificate (her on one side), dashboard spotlight |
| Banner | 16:5 | Dashboard masthead |
| Button | 3:2, woman right, dark left | Powder's pick |
| Poster | 30:17 and 13:28 | Group shot |

A shot is: shape, framing words, and which sheet fields it uses. Adding a new slot becomes adding one
row, not writing a new tool.

## The composer

`compose(persona, look, shot, mood=None, scene=None)` returns the prompt, the shape, the NSFW flag
(from the look, not guessed), and the roles/tags to file it under.

- Home picture: heritage + age + face + role + setting + props + wears[look] + light + mood + style[look, shot].
- Scene picture: heritage + age + face + scene wording + (wears[look] or outer garment) + scene light + style.
- Scenes (storm, rot, battle, weather, shipyard, mayor ranks...) move out of the Queue tools into one
  scenes file: wording with slots for her identity and clothes. The good hand-written scene wording is
  kept; only the copied faces go.

## Plan, in order

**Phase 0. Safety net.** Snapshot every prompt the current code produces (44 personas x 5 looks,
portrait and master). The composer must reproduce them word for word before anything is reworded.

**Phase 1. Sheet and composer, no visible change.** New module; sheets seeded from
`persona_prompts_v2`. `cast.tier_prompt` and `pp.build` call the composer. Phase 0 test stays green.

**Phase 2. Cast card.** The single prompt box becomes the fields above, with a live assembled prompt
underneath and look / mood pickers beside the Generate button. *Built 28 Nov.* Saved sheets go live
when settings load (`engine.configure`), so every prompt the server composes follows the card.
`identity_from_prompt` stays until Phase 4: the Queue tools run on the dev box and only see her
composed prompt from the live game, so they still read her identity out of it (costume edits do not
reach those tools yet).

*Phase 3 built 28 Nov:* the Cast list is grouped with a filter; the 40 port women turned out to be in
use (stage, tab rail, promotion certificates), so all 40 are picture-only cards ("Port faces") written
in `port_faces.py` and saved as `port_faces` in settings; `mayor_cast.py` and `port_cast.py` are
deleted. Not done: guest captains (they have their own Admin > Captains page), and a clean dress field
for port faces (their clean twin is still reworded in the browser).

**Phase 3. Everyone on the list.** Cast list grouped and filterable: Crew, Port Authority, Wardens,
Storytellers and Legends, House, Port faces, Guests. A "picture only" card type for people who never
speak. Decide the port women (see Decisions). Delete `mayor_cast.py` and `port_cast.py`.

**Phase 4. Rewire everything that paints her.** Media Gallery asks the server for prompts
(`media-admin.js` loses its mood, clean/nude and `PORT_WOMEN` text). `persona_looks.py`,
`persona_pairs.py`, `recipe_scenes.py`, `group_shot.py` read the sheet. Queue tools become scene
entries plus one generic queue screen; most of the 60 `Queue_*.bat` files can go.

**Phase 5. The library knows what it holds.** Each new picture records its look, shot and a
fingerprint of the sheet it came from. That gives: filter by look, a gap chart, and a "made before her
current look" badge.

**Phase 6. The fun parts** (below).

Phases 1-2 fix the complaint in the screenshot. 3-4 are the bulk of the work. Each phase leaves the
game working.

## Issues to expect

- **Old pictures do not change.** Editing her sheet changes future pictures only. Without the Phase 5
  badge you cannot tell which of her pictures are out of date.
- **Someone has to pick a winner** where the descriptions disagree (item 1). I would default to v2 and
  show the differences on a one-time review screen.
- **Words are not a face.** Even one perfect description gives a different woman each render. Real
  consistency needs a reference picture per persona; `group_shot.py` already feeds reference pictures
  to the renderer. Worth a "canonical face" slot on the sheet.
- **Free fields can break a prompt.** Word order matters to the renderer, and "completely topless"
  works where "bare" does not (noted in v2). The composer fixes the order; a field-level hint and word
  count keep entries in shape.
- **Clean must stay clean.** Today the clean look softens body wording with a one-off text replace.
  The sheet needs either a clean-safe build line or a rule that the build field stays neutral.
- **Flattening the scenes.** Hand-written battle and storm prompts are good because they are specific.
  Templates must keep per-scene costume and pose overrides.
- **Dev box vs Pi.** If sheets live in `settings.json`, the Pi's copy and the code defaults drift apart
  again. See Decisions.
- **Brand roles.** The lender and pirate can be played by another cast member. The composer must use
  the look of whoever is cast.
- **Shared files.** This touches `cast.py`, `config.py`, `server.py`. Keep each phase a short checkout.
- **Render load.** Re-shooting a cast of 44 across five looks is hundreds of renders on .213, which is
  also the sim rig. Queue stale re-shoots for overnight.

## What else is missing

- Voice and look are the same character but edited as if unrelated. The sheet is the place to see
  both, plus her house-voice notes.
- No history. A look edit should be undoable, with the previous sheet kept.
- No test that every persona has every look filled in and an adult anchor in every composed prompt
  (a dry run exists in v2; make it a test).
- The tall-column and tax-ruling shape mismatches (item 7) want new shots, not more 3:4s.
- The Taipan Trader fork has a mixed cast. The composer hard-codes "woman" nowhere if heritage and
  build carry it; worth doing now so the sheet format ports over.
- `picture_use.py` already counts how often each picture is fetched. Joined to the sheet, it tells you
  which looks players never see.

## What would make it cooler

- **Colour-coded prompt preview.** Each phrase tinted by the field it came from; click a phrase to
  jump to its field.
- **The wardrobe as five frames.** Clean to nude across the card, each showing her newest picture in
  that look with its own Generate button and an empty frame where she has none.
- **Screen test.** Pick any of her pictures and see it in the real crops: battle column, deck square,
  ledger wallpaper with text over it. Shows a cut-off head before it reaches a player.
- **Lock and roll.** Lock face and setting, roll a new pose or mood, compare two renders side by side
  and keep the winner.
- **Lineup.** The whole cast in one row at the same look, to catch two women sharing a palette or a
  lamp (the sameness the v2 audit was written to fix).
- **Gap chart.** Persona by shot by look, green where a picture exists; click a hole to queue it.
- **Stale sweep.** "14 pictures predate her current look. Re-shoot tonight."
- **New persona from a bio.** Fill name, origin and bio; get a drafted sheet to edit.

## Decisions needed

1. **Where sheets live.** Settled by how the deploy works: `Deploy_To_Pi.bat` never copies `config/`,
   so a `config/personas.json` would not reach the Pi. The default sheets live in code
   (`persona_sheet.py`, built in phases 0-1). Admin edits will be saved with the rest of the cast in
   `settings.json`, the same way every other Cast field works. To stop drift, Phase 2 adds a "copy my
   edits back into the defaults" export.
2. **The 40 port women.** `cast.py` retired them on 23 Nov; the Media Gallery still paints them.
   Recommend: the per-port Mayors become picture-only cards (their rank pictures are in active use),
   and keepers, ship masters and per-port tax ladies are removed unless their pictures still show.
3. **How fine the identity fields are.** Recommend the split in the table. Fewer fields is easier to
   fill in but brings back the second description for scene pictures.

## Phase 4 status (28 Nov)

Built: `tools/live_sheets.py` puts the live game's cast cards in force for any picture tool run on the dev
box; the saved-prompt plumbing and `identity_from_prompt` are gone (the old-prompt reading survives only in
`cast.py`, for cards saved before sheets). The battle, crier, storm, shipyard, battle-seat and warden-clean
tools read her face from her sheet. The Mayor tools follow each port Mayor's card (`follow_cards`).

Leftovers finished 28 Nov: the Nagasaki Mayor, admin header and Table story-art tools read the cards; the
group poster's battle dress is two sheet fields (Wears: battle, and its clean twin); the fill, flip and jail
tools compose from the sheet; port faces have a "Dress: clean" field (empty until written).

Still written in the tools, on purpose: each scene's own costume, pose and short role phrase ("the Harbour
Gazette's crier"). Port-face role prompts (keeper, ship master, mayor, tax lady) are still templates inside
`web/media-admin.js`, filled from her card. No `Queue_*.bat` file was removed.
