# Harbor Activity review

This was the first design. The page for whoever runs the game replaced it on 8 December 2026; its mock-up is in [`../stats-operator-preview/`](../stats-operator-preview/index.html) and the live page is at `/stats`. This folder preserves the earlier review snapshot and its original cast artwork.

Open [the interactive mockup](index.html) directly in Chrome. It uses an aggregate of the December 8, 2026 Pi backup and runs without a game server. The date range applies to the compact totals and all five sections. Switch the timeline between time, actions and sessions, or select a date, hour or action category for its count.

The prototype uses the live Look & Style settings from December 8. Uncial Antiqua is the title face, Alegreya the heading face, Segoe UI the body face and Alegreya SC the accent face. The Deck and Ledger inform the lacquer shell, brass frame, linen panels and tabular figures. The chart palette uses the deck's jade, storm blue, oxblood and brass. [Look & Style](http://crimson.ledger/admin#theme) · [Art Bible](http://crimson.ledger/admin#artbible)

The layout follows the Voyage Chronicle’s alternating lacquer and linen scenes, side-blended cast portraits, and charts that animate when they enter view. Céleste’s opener autoplays muted using the game’s Media Library playback attributes. Reduced-motion preferences keep the opener still and the charts visible. [Voyage Chronicle styles](../../web/chronicle.css) · [Media Library playback](../../web/media.js)

The five chapter portraits use built-in ImageGen. The prompts depict fully dressed characters in 1860 Hong Kong with period tools, directional lamplight, and room for the fade beside the charts. Roxana moves jade pegs across a tally board, Evelyn Marlowe checks a brass watch, Anahit sorts colored counters, Isabel turns an hourglass, and Tilly rings her bell as she reads the Gazette.

## Previous playtests

The [archived Game 7 report](../playtest-reports/game-07.html) and the [Game 8 findings](../../tools/playtest/findings/game-08.json) focus on changes to the simulation. For usage, their most transferable measure is pace. Rebuilding the [report calculation](../../tools/playtest/playtest_report.py) from the three archived journals gives the following comparison.

| Playtest | Scored game months | Estimated minutes through the result | Minutes per game month |
| --- | ---: | ---: | ---: |
| Game 6 | 240 | 404 | 1.68 |
| Game 7 | 120 | 147 | 1.23 |
| Game 8 | 120 | 133 | 1.11 |

The report counts gaps under five minutes across journal events through the game result. Its session figure counts server runs. Game 7's archived HTML reports 13 server runs and the later backup records 28 for that game. Harbor Activity instead estimates sessions from accepted player actions, with a five-minute break and a fresh session for each seat and game. The two estimates serve different purposes.

## The Tally and The Ledger

The Tally supplies useful interaction patterns for voyage selection, exact chart readouts, and alternate tables. Its charts describe player and house outcomes such as fortune, routes, markets, and rivals. During play, the Tally API applies seat and fair-play restrictions. [The Tally interface](../../web/stats.js) · [The Tally API and routes](../../server.py)

The Ledger uses that same voyage API for its financial charts. Its strongest contribution here is the bookkeeper, Céleste Vautrin, and the warm lamplight and brass of the counting house. [The Ledger interface](../../web/ledger.js)

The Tally now opens at `/tally`, and keeps the `/api/stats` contract. Harbor Activity reads a separate aggregate feed at `/api/harbor-activity`. [Player Tally entry point](../../web/player.js)

## Data coverage

| Source reviewed | What it supports |
| --- | --- |
| Pi game journals | 27 journals from the December 8 snapshot, 25 with accepted player actions. The mockup uses their 20,369 accepted actions and 58 recorded rule refusals. Time-of-day, session lengths, and action pace use real-world timestamps in Pacific time. |
| Local journals and game saves | The local installation has six journals and a separate current save. Saves are state checkpoints. The mockup uses the Pi snapshot to avoid mixing installations or counting multiple copies of a game. |
| Captain profiles and connection events | Registered captains have connected-screen seconds per game. Three profile records have 23 game links with seconds saved in this backup. This could support a connected-time view. That counter includes time spent idle while connected and has no hourly buckets. Reconnect events can represent the same screen returning. |
| Technical server logs | Useful for uptime, reconnects and errors. Request latency, UI visits and clicks would need instrumentation. |
| Dialogue usage history | 65,683 recorded line deliveries and 3,284 audio starts from November 27 through December 7. The collector uses different rules for each event, so both counts appear independently. |

The mockup groups accepted actions by area. Market, Customs, Voyage, Fleet and Accounts are usage counts. The Other category includes actions such as promotions, settings and story acknowledgements. A single-action session adds zero estimated active minutes. Gaps of five minutes or longer contribute zero active time.

## Persona video

The [Windows batch file](../../Queue_Stats_Persona_Video.bat) files the clean masthead art and queues a 10-second loop through the existing Media Library. Pass `--dry` to read the motion and source path offline. The job uses `stats-masthead` and returns an existing clip or active job on repeat runs.

The masthead still was created with the built-in ImageGen tool using Céleste’s existing portrait as the face, hair and spectacles reference. The image prompt places her in a high-neck ivory blouse, oxblood waistcoat and black sleeves at a teak desk in 1860 Hong Kong. She checks a brass pocket watch and writes in the crimson harbor register. An oil lamp lights her from the right and junk sails sit beyond a fogged blue window to the left. The composition uses period cinematic realism with room around her hands and face, and excludes legible text, interface elements, watermarks and modern objects.

The [finished preview clip](celeste-motion-preview.mp4) uses the MiniMax H3 render in the Media Library under `stats-masthead`. Céleste makes an entry in the register and checks her watch in the lamplight. The masthead player loops the clip with a short dissolve back to the opening frame.

The wired page keeps Céleste, Marlowe, and Tilly, with three new ImageGen scenes in the approved historical style. Admiral Li Yue counts harbor traffic with miniature ships. Lau Siu-wah stacks trade counters in her godown. Tang Wai-lin checks a brass sandglass in her shipyard. [Game artwork](../../web/assets/harbor-activity)
