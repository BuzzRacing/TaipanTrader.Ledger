# Taipan Trader

A turn-based trading game for 1 to 8 players, set in the Far East of the 1860s and inspired by the classic Taipan. One PC runs the game; everyone plays in a web browser on their own device, and a harbor board can run on a big screen.

Taipan Trader is a family-friendly fork of Crimson Ledger (D:\SeaTrader), forked 25 November 2026:

- **Clean only.** The content rating is locked to Family-friendly (config.py, media.py, server.py). Inherited pictures flagged during the prompt audit are disabled, adult picture prompts are refused, and persona prompts use the dressed look (persona_prompts_v2.py).
- **A mixed cast.** Sixteen characters are men (cast.MEN): the bosun, banker, comprador, shipwright, customs inspector, crier, five Port Authority officers and five wardens. Their old pictures were women and were dropped; their cards show initials until new portraits are made. taipan_text.py rewords lines about them and about "the officer" / "the warden".
- **Runs beside Crimson Ledger.** Port 8775 (Crimson Ledger uses 8765). Launch with Launch_TaipanTrader.bat. Raspberry Pi, deploy and picture-queue scripts were left out.
- The Inworld voice key is not copied; paste it in Admin > Voices to hear the cast.
- **Staying in step with Crimson Ledger.** GitHub: BuzzRacing/TaipanTrader (`origin`). Crimson Ledger is the `upstream` remote (BuzzRacing/SeaTrader). Push Crimson Ledger first, then double-click **Sync_From_Crimson_Ledger.bat**: it merges upstream `main`, keeps Taipan's own `config/settings.json` and `config/media.json`, runs `tests/taipan_clean_test.py` and pushes. If lines clash, it stops and lists the files.

In **Admin > Media Library**, new pictures use Qwen Image 2.1 with prompt enhancement. Open a reviewed persona portrait with **Edit and regenerate** and tick **Use this picture as the identity reference** to make another expression or scene with the same face. **Render a native 2K master** is available for 3:4 portraits and 16:9 scenes.

## Play

1. Double-click **Launch_TaipanTrader.bat**. It starts the game server (a minimised window) and opens the player screen full screen. Alt+F4 closes the full-screen window.
2. Other players open the address shown on the join screen (for example `http://192.168.1.20:8775`) on a phone, tablet or laptop on the same network. The first time, Windows may ask whether to allow Python through the firewall; choose Allow on private networks.
3. For a second monitor or TV, double-click **Launch_HarborBoard.bat**.
4. The first player to join is the host, who picks the game length and starts the game.
5. To change anything about the game, double-click **Launch_Admin.bat** (see Admin below).

The bottom-left Captain portrait opens **Options**: a brass-and-lacquer desk with equally sized Captain and mayor portraits on the left and right, with a random port mayor offering a warm local welcome and rotating to the next mayor every 12 seconds, a compact row of icon tabs, and one page at a time for the voyage, Captain portraits, House name/colour/seals, table settings, screen preferences and exit. The Voyage Clock reuses the player masthead’s month ribbon and moving ship, including free play. The phone layout keeps both identities above the pages. Arrow keys move between pages; Escape closes the desk. `web/options.js` and `web/options.css` own this popup. Run `python tools/preview_options.py` for an isolated browser preview at `http://localhost:18878`; its fixture edits stay in memory and it never loads a saved game.

| File | What it does |
|---|---|
| `Launch_TaipanTrader.bat` | Starts the server if needed and opens the player screen |
| `Launch_HarborBoard.bat` | Opens the big-screen harbor board |
| `Stop_TaipanTrader.bat` | Saves and stops the server |
| `New_Game.bat` | Archives the current game and starts a fresh one |
| `Launch_Admin.bat` | Opens the admin (the Harbour Master's Office) |

Needs Python 3.8 or newer. Nothing else to install: the server uses only the standard library.

The game saves after every turn to `saves/current.json` and resumes from it on the next launch. Players rejoin automatically on the device they joined with, or by entering the same name on another device.

The Harbor Board at `/board` is a read-only Chart Room. It shows who's ready to sail, public battle updates, house standings, forecasts and cargo restrictions. Scroll the news panel for earlier bulletins and the optional port gallery.

Promotions open a House commission with the Mayor on the right, a large House crest, a rank seal and a short ceremonial reveal (reduced-motion settings are respected). Net worth, fleet, date and rank progression are captured when awarded; voyages and the best profitable sale come from the captain's journal up to that promotion. The accept button acknowledges the award and opens the Fleet tab.

Certificate palettes live in `web/assets/promotion-styles.json`. In **Media Library > Ports**, each port has **Mayor Clerk**, **Mayor Trader**, **Mayor Merchant**, **Mayor Senior Merchant**, **Mayor Merchant Prince** and **Mayor Taipan** portrait roles, with generation prompts for each audience. Missing dedicated art uses that port's existing Mayor. Foochow's Taipan portrait is installed; the remaining audiences await their own paintings. When moving artwork between machines, retain the role directory, for example `web/media/port/foochow/mayor_taipan/`, so a Media Library scan identifies it correctly without replacing the destination's library.

## Captain, new-voyage and finish screens

The three screens share the approved brass-and-lacquer frame, inherit Admin colours and fonts, and use the Registrar, Anahit and Céleste as their hosts. Captain selection replaces the portrait grid with PIN and House details. Host setup places voyage length beside the connected Houses; guests wait for the host. The finish screen shows your final worth, journal-backed highlights and honours beside tied-aware standings, with compact certificate, ledger, Tally Book, free-play and confirmed new-game actions.

Public captain portraits and House crests are always clean, even at an adult table. These screens also use the clean-only persona/background catalog and initials when clean art is missing. The trading deck keeps its existing content setting.

Implementation: `web/thresholds.js`, `web/thresholds.css`, the screen delegates in `web/player.js`, and the public catalog in `captains.py`. Run `python tools/preview_threshold_screens.py` for an isolated preview at port 18886; `?screen=join`, `lobby`, `guest`, `end`, `solo`, `tie`, `negative`, `missing`, `empty` and `nohouse` use disposable fixtures and never open saves. The gallery defaults to the live server; override it with `--gallery URL`. Checks: `node tests/thresholds_test.cjs`, `python tests/public_art_test.py`, `python tests/captains_test.py` and `python tests/house_voice_test.py`.

Session continuity (21 November 2026): Study B approved and implemented locally. Browser QA covers captain selection/PIN detail, setup host/guest controls, new-game confirmation, phone layout, and tied/missing-record/no-House/empty states; focused checks cover clean imagery, host permissions, tied/negative standings, stale summaries and retry handling. Local implementation has not been deployed to the Pi.

## Admin

**Launch_Admin.bat** opens the admin, the Harbour Master's Office, at `http://localhost:8775/admin`. Rule and look changes wait for **Save & apply**; then every open player screen and harbor board updates at once, mid-game included. Pages that save as you go say so at the top right.

The top rail shows the game's state and has a button for each main screen (Captain, Board, Table, Dashboard). The side menu has seven rooms, **Find a setting** (press `/`) searches every page and rule, and **Dispatches** lists what is waiting on you.

| Room | Pages |
|---|---|
| The Quarterdeck | The Watch (end the month, post news, who is ready), Houses, Price Book, Weather Glass, Session (game length, finish, start again). Changes here are immediate. |
| The Signal Tower | Every screen the game shows: open it, copy its address or show a QR code, see how many devices have it open, and turn on silent live miniatures. |
| The Articles | The rules, by subject: The Voyage (including difficulty and ranks; the rating stays Family-friendly), Markets & Money, Cargo & Ports, Fleet & Shipyard, Sea & Storms, Pirates, The Law, Town & Fortune (including Legends), Balance Lab. |
| The Company | Cast (characters, who reads what, how often, the voice service), Leading Roles, Voice Library, Voice Clips, Script (wording and languages), Dialogue Banks, Scene Theatre, Dialogue Results. |
| The Chart Room | Name, Look & Style, Picture Slots, Media Library (with Most used), Art Bible (family-friendly, porcelain blue and jade), Content Coverage (with Art gaps). |
| The Log Room | Captains, Captain's Report, Certificates, Earlier Games. |
| The Shipwright | Backup & Access (presets, backups, export, import, reset, password), Server & Records. |

The floor plan is in `web/office.js`: rule groups from `config.py` are placed on pages by title, and a new group appears on the page that owns its section.

The Admin page needs no password on the computer running the game. Other devices cannot open it until you set a password under Backup & Access (or with `python server.py --admin-password WORD`); they then sign in at `http://<address>:8765/admin`.

Settings live in the `config` folder, uploaded images in `web/uploads`, games in `saves`, records in `journal`, spoken lines in `cache/voice`. Delete `config` to return to the defaults.

**Picture Slots > Main artwork** still lists the old **Command Center banner** slot, which the new admin no longer shows. Each room's keeper picture is `web/assets/branding/admin-persona-<room>-v01.webp` (Crimson Ledger's keepers; Taipan Trader can paint its own).

## Scene Theatre

**Admin > The Company > Scene Theatre** checks a story without playing the game. Pick the scene, press **Set the stage**, then **Play scene**:

| Scene | Choices |
|---|---|
| Sea Battle | Pirate junks or the pirate lord's war fleet; class of ship; fleet size; the port sailed for. The fight is the real one, order by order, to the Reckoning. No round clock runs, so it waits for each order; what the port says on landing (the desk, a promotion) is left out. |
| Port Authority | Port and its officer; honest cargo or contraband aboard. All four Pay buttons, the bond seals, her ruling, Buy back, and the plea if the lie is caught. |
| Storm | Rough, heavy or savage; class of ship; fleet size; where it lands. |
| Jail | Port and warden; charge; the arrest, a month inside, walking out or the plea deal; sentence. |
| Promotion | New rank; home port and its Mayor. The voyage count on the commission card is a sample. |
| Legend | Tale, chapter, storyteller, earlier choice and port. **Next chapter** carries the choices forward. |
| Robbery | Robbed in the street or the warehouse broken into; port. |
| Mayor's Commission | Yearly goal or contract; home port and its Mayor. **Replay** rolls her another offer. |
| Standing | Port and its Mayor; the band it was in and the band it is in now; why it moved. It opens after a few quiet seconds, as in the game, and plays even while the band-change card is switched off for players (the stage says so). |
| Share earned | Li Yue's Flag, or a Legend's share with its tale and storyteller. |
| Opening | No choices: the eleven-second countdown every screen shows when the host presses Start. |
| Finale | A finished game. The winner's reveal with her portrait and epithet, then the final standings, as the harbor board shows it. Like the Chronicle it reads a recorded game. A seated Captain goes on to the Voyage Certificate and the Chronicle instead; those are not part of this scene. |

Each scene runs on a throwaway game: the live game, its journal, the dialogue counts and the picture counts are untouched. It uses the settings in force, so save admin changes first. Voices can be switched off; a line with no recording yet is recorded with Inworld as it plays, which uses credit (the stage says how many before it starts). The address bar keeps the picks, so a scene can be bookmarked.

**Lines in this scene**, below the stage, shows each line with its speaker, recording status and the pictures on screen with it. A wording key opens Language & Text; a picture opens it in the Media Library.

Implementation: `theatre.py` (scenes, built by `jail.py`, `legend.py`, `storm.py`, `robbery.py`, `mayor_commission.py`, `honour.py` and the engine's own promotion check, standing bands, month's voyage and customs desk), `web/theatre-stage.html` with the `web/theatre-*.js` files around the real story screens, and `web/theatre-admin.js`. Check: `python -m pytest tests/theatre_test.py`.

## Captain's Report

Everything that happens is written down, so any game can be reviewed afterwards and any problem traced. Open **Admin > The Log Room > Captain's Report**.

- **Live console.** The game in progress as it happens. Click a line for its full details.
- **Review a game.** Any recorded game, month by month, with filters by kind of event, player and text, and a "Problems only" switch.
- **Server log.** Start-ups, shutdowns, errors with full detail, sign-ins, voice requests and font downloads.
- **Records kept.** Every journal on disk, with Keep and Delete.

What is recorded for each game:

- Every player action, with the numbers behind it (a trade lists quantity, price each, dealer margin and the market price before and after), and every refused action with the reason.
- Every roll of the dice with its odds, for example "caught in a storm: chance 12%, rolled 71.6% - no", and every battle round by round.
- A snapshot at the start of every month: each house's silver, bank, debt, cargo, fleet, standing and net worth, and every price in every port.
- Every admin action with the value it replaced, and every Save & apply with each setting that changed.
- Players joining, connecting, dropping out and coming back, with the device and address.

Records are organised by game, with months inside. A game's journal is kept until you delete it; once there are more than 50, the oldest are removed, except the game in progress and any marked Keep. The server log is one file per day and is kept for 30 days. Both limits are under **Game Setup > Records**. Passwords, the Inworld key and seat tokens are never written.

**Replay check.** Each snapshot also holds the dice seed for the month, so a month can be played again exactly from the journal. "Replay check" on a month (or `python replay.py` in a terminal) does this and compares the result with what was recorded. After a change to the rules, a difference shows what the change would have done to that month.

The files are plain text in the `journal` folder: `journal/games/<game>/events.jsonl` (one event per line) and `journal/server/server-<date>.log`.

## Tally Book (player statistics)

The **Set Sail > Port intelligence** chart also brings your current game's port record onto the map. Switch between circular layers for arrivals, realised trading P/L, shares owned, standing and route pirate chance. Hot-tip ports stay marked in every layer. Select a destination to see exact figures, its route weather and the best known buy-here/sell-there trade with price age. Arrivals count completed landings, excluding your starting location; trading P/L excludes tax, harbour dues and voyage costs. History uses the existing authenticated `/api/stats` endpoint; **Refresh record** retries a failed history request. Small screens can scroll the map sideways, and reduced-motion preferences disable the ring animations.

Map implementation: `web/sail-intel.js`, `web/sail-intel.css`, shared SVG renderer `web/chart.js`, invoked by `chartTab()` in `web/player.js`. Run `node tools/check_sail_intel.cjs` for behavior checks, or `python tools/preview_sail_intel.py` for a local sample-data preview on port 18879. The preview never opens a saved game. Session continuity (2026-11-19): behavior and syntax checks pass; browser visual QA remains outstanding because browser connections to the preview timed out.

Every player has a Tally Book: their numbers as charts, heat maps and records. Open it with **Tally** at the foot of the tab rail (also in the Ledger tab, the lobby and the end-of-game screen), or go to `http://<server>:8765/tally`. It opens over the deck, so the deck never loses its place, and like the deck it never scrolls: only the panel area scrolls on a small screen.

- **This voyage / Career.** One game month by month, or every recorded game you sat in (matched by player name). Pick an earlier game from the Game list, or tap one in Career.
- **Fortune & Trade.** Net worth with each new rank starred and shipwrecks marked; silver, bank and debt; profit by cargo; where the silver went (cargo, guns, repairs, ships, protection, interest, booty, losses); best and worst sales.
- **Routes & Ports.** Every voyage traced on the sea chart (thicker for routes sailed more, marks for storms, battles, seizures and wrecks) with **Replay** to sail the whole run again; profit by port; a port-by-month heat map of profit or standing.
- **Markets.** A price map of every cargo in every port against the average; one cargo's price in every port over time with your buys and sales on it; the **trade score**: each trade scored 0 to 100 by where its price sat among every price of that cargo you saw (100 is the cheapest buy or the dearest sale), plus what you paid the dealers and what your big orders cost by moving the market.
- **Perils & Rivals.** The race between every house, a bar race you can play, storms, battles, gunnery, booty, seizures, robberies and wrecks with what each cost, the battle log, and head to head.
- **Fair play.** While a game is running you see your own numbers, only the prices you actually saw, and rivals' net worth (already public on the standings). When the game ends every book opens: every price in every port and every rival's full breakdown. Without a seat in the game in progress, a name shows only that player's past games.
- **Nothing new is recorded.** It is all worked out from the Captain's Report journal (`stats.py`), so every game recorded since records began has stats. Every chart has a hover read-out and a table view.

## Harbor Activity

Visit `/stats`. This is the page for whoever runs the game: whether it is being played, where voyages stop, and what goes unused. Nothing in the game links to it. The first screen is a health check (active play, sittings, actions and median sitting for the last 7 days, 14 days or all records, each against the period before). Eight full-screen chapters follow, each hosted by a cast member with a line in the house voice: activity over time, the harbor clock, voyages, what gets used, where it catches (refused moves), time at the table, voices, and the most viewed pictures and clips. Figures are totals for the whole harbor; nothing is counted by captain.

The read-only `/api/harbor-activity` feed (`harbor_activity.py`) uses retained journals, the dialogue history and the picture counter (`picture_use.py`). `?family=1` gives the clean host lines and leaves NSFW pictures out. Dates follow the server’s local clock. A gap of five minutes or more separates sittings and contributes zero active time; a sitting belongs to the day it began. A voyage is listed once it has 20 moves and 5 minutes of play (less is a brief trial); the voyage in progress is never listed, and a multiplayer voyage enters the daily figures after it closes. Lines are credited to today's cast. Picture counts are fetches from the server, so read them as a ranking; counts by day began on 8 December 2026, and the page's own pictures are not counted. Host lines are in `harbor_activity_text.py`. Checks: `tests/harbor_activity_test.py`, `tests/picture_use_test.py`. The Tally Book keeps its existing `/api/stats` feed.

## Cinematic Table / Harbor View

Open `/table` (or `Launch_HarborView.bat`) on the second monitor. The solo spectator view is a 1920×1080 stage that scales to fit: a brass-framed sea chart over a period harbor backdrop, large cast artwork, and Madame Anahit hosting between scenes. There is no title masthead. The director follows journalled business, travels between ports, and gives storms, battles, customs, jail, promotions and Legends their own character-led scenes. The chart remains as a locator during cinematic scenes. Character art comes from the Media Library. Dedicated images use `table-host`, `table-sly`, `table-happy`, `table-storm`, `table-angry` and `table-cabin` tags.

The discreet controls offer Pause/Resume (presentation only; gameplay continues), Skip, Sea chart, Linger, Sound and Quit. Space pauses, Right Arrow skips, and Escape returns to the chart. Sound uses the same mixer as the player screen. When the Table's audio is running, other windows on the same computer yield only the channels enabled at the Table; closing, muting or pausing the Table restores them. Reload existing player windows once after this update to load the audio coordination code.

Private live scenes are exported only for a single-seat game. Competitive multiplayer retains the public-information boundary. The director seeds its journal cursor on opening, discards old queued scenes, and resets when the game changes. It presents verified game wording; it does not invent results or provide strategic advice.

Implementation: `harbor_view.py`, `/api/table` in `server.py`, `web/table.html`, `web/table.css`, `web/table.js`, and the scene queue in `web/table-director.js`. Audio leadership uses `voicefloor.py`, `web/voice.js` and `web/audio.js`. Run `python tools/preview_table.py --gallery http://192.168.1.69:8765` for an isolated preview at port 18884 (`?scene=host`, `trade`, `voyage`, `customs`, `storm`, `battle`, or `legend`); it never opens a saved game. `python tools/queue_table_story_art.py --server http://192.168.1.69:8765` fills missing dedicated compositions through the existing farm queue. Completed art is filed in the gallery automatically. Queue receipts and review copies are in `design/table-concepts-v01/`.

Session continuity (21 November 2026): approved concept A, no title, solo first, cinematic hybrid, large personas throughout, measured pacing. Six dedicated compositions were generated on the AI farm. Feed privacy/cursors, scene interruption/pause/travel, audio lease recovery, house voice and audio catalog have focused checks in `tests/harbor_view_test.py`, `tests/table_director_test.cjs`, `tests/table_audio_test.py`, `tests/voicefloor_test.py`, `tests/house_voice_test.py` and `tests/audio_test.py`.

Table story continuity (21 November 2026): the director keeps complete sequences in journal order: Anahit departure, Roxana voyage on the moving chart, Anahit landfall, the port Mayor, the customs officer, a separate Reckoning, and Anahit's return. Arrival, storm, battle ending and customs verdict reports carry immutable scene snapshots so a quick acknowledgement cannot erase them. Battles alternate our speaker and the foe, with the inactive persona receding. Storms keep the player's existing single intro before their damage card. Backgrounds crossfade; scene timing waits for its own voice or reading time. Jail lines use their own speaker before the sentence card.

Preview theatre: `python tools/preview_table.py --gallery http://crimson.ledger:8765` then open `http://127.0.0.1:18884/preview`. The gallery argument must be the reachable game-server URL; use `--bind <development-computer-address>` when inspecting from another browser host. The theatre uses disposable fixtures and a real simulated voyage/battle ending, never a saved game. `tests/table_story_test.py` checks preserved reports and identical observed/unobserved game outcomes. Browser checks covered travel framing, arrival handoffs, officer dialogue, storm introduction/Reckoning, battle replies and battle ending. Existing HEAD failures were independently reproduced in the prize-cargo battle assertion and intermittent storm cost-ordering assertion.


Storm Story continuity (22 November 2026): the approved battered treatment is implemented locally in `web/storm.js` and `web/storm.css`: rain and cold sea light, unboxed dialogue, and a torn, water-stained damage report using the game fonts. Browser QA with disposable data confirms automatic opening-to-report progression, the scrollable phone report and Make port. Artwork was unavailable during the final implementation check because the artwork server was offline; the approved mockup was reviewed with actual artwork. Python storm tests are blocked at collection by the unrelated missing `banks.apply`. Not deployed to the Pi.

## Voices

The game's lines are read aloud by a cast of ten characters through [Inworld](https://inworld.ai) text-to-speech: the first mate reads the captain's log, the bosun calls the battles and storms, Elder Brother Wu answers about loans, the comprador about trades, the crier reads the news on the harbor board, and so on.

- **The key.** The server uses the Base64 API key from the Inworld dashboard. If the `INWORLD_API_KEY` environment variable is set on this computer (as it is for GrumpyRobot and Sector Says What), nothing more is needed. Otherwise paste the key under Admin > Cast > Voice service; it is saved in `config/voice_key.json`, which is never uploaded to GitHub. Player screens never see the key.
- **Cost.** A line is sent to Inworld only the first time a screen plays it, then kept in `cache/voice/` for good and replayed from there for free; nothing is pruned. `cache/voice/index.jsonl` lists what every clip says and who says it. Lines with amounts in them ("Bought 60 Rice for $951.") are spoken as a short version without the numbers ("Bought Rice."), so they sound the same every time and are paid for once; the screen still shows the full line. The spoken versions are in `cast.py` (`SAY`) and can be edited per line under Cast > Who reads what. Changing a voice or speed simply makes fresh lines; "Clear saved clips" under Cast > Voice service moves them to `cache/voice_cleared/` rather than deleting them.
- **Each character** has a portrait, an Inworld voice (any system voice, or your own cloned and designed voices), speaking speed, a delivery note (followed by the full TTS-2 model only), and a made-up profile: story, catchphrase, quirk, weakness, secret and four stats. Each card also has a portrait prompt for your image generator, written to the Art Bible.
- **Who reads what.** Every line of the captain's log, news, confirmations and rule messages can be given to any character or kept silent.
- **The house voice.** Every character talks the way Madam Shek Yu-lan does at sea: sexy, funny and full of innuendo, each in her own voice. The rule and the rewritten lines are in `house_voice.py` (`HOUSE_STYLE`); write every new spoken line to it. The wording each line replaced is now its family-friendly wording, so the family switch still gives clean lines (and their old clips). New wording is recorded fresh the first time each line is heard. Only the full TTS-2 model follows delivery notes; on TTS-2 Flash the words carry the style.
- **On each device** a speaker button mutes the voices on that screen only. The full-screen launchers let the board and the host's screen play sound without a tap; other phones and tablets start speaking after the first tap.

## Moving to a Raspberry Pi

The server is plain Python with nothing to install, so the same folder runs on a Pi unchanged.

1. Copy the whole `SeaTrader` folder to the Pi, for example to `~/SeaTrader`. To carry on a game in progress, include the `saves` folder; leave it out to start fresh. Include `journal` to keep the records of earlier games. Your Admin settings (`config`) images (`web/uploads`) and fonts (`web/fonts`) come along with the folder.
2. On the Pi, run `bash pi/install.sh` from that folder. This installs a service that starts the game at boot and restarts it if it stops. It prints the Pi's address when it finishes.
3. On the Windows PC, create `server_address.txt` next to the launchers containing that address on one line, for example `192.168.1.50:8765`. The launchers then open the Pi's game instead of starting a local server. Delete the file to go back to running on the PC.

Players' devices join at the Pi's address. Anyone already in the game types the same name on the join screen to pick up their firm where they left it.

| On the Pi | Command |
|---|---|
| Run once in a terminal, no service | `./run.sh` |
| Follow the log | `journalctl -u seatrader -f` |
| Stop / start | `sudo systemctl stop seatrader` / `start` |
| Remove the service | `bash pi/uninstall.sh` |

With the game on a Pi, open the Admin page from any device at `http://<the Pi's address>:8765/admin` after setting a password on the Pi with `python3 server.py --admin-password WORD`. The host can also manage a game from the player screen: the Ledger tab has **End the month now** and **Host: start a new game**. `Stop_TaipanTrader.bat` and `New_Game.bat` only act on a server running on the PC.

### Known limits

- Seats are claimed by name with no password: anyone can take over the firm of a player who is not connected. That suits a living-room game and makes switching devices easy, but it is not secure.
- The game is meant for a home network. Do not expose the port to the internet.

## How a turn works

One turn is one month. Everyone does their port business at the same time: trade, bank, repair, buy ships. Then each player picks a destination, or stays. When every connected player has given orders, the month passes: voyages resolve, interest accrues, markets move and the weather changes. The host can end a turn early; anyone who has not given orders, or has dropped off, stays at anchor.

## Rules in brief

- **Ports and cargo.** Nine ports and eight cargoes. Each port makes some things cheaply and pays well for others.
- **Shared market.** Buying pushes a price up and selling pushes it down, for everyone. You see live prices only where you are; your price book remembers what you last saw elsewhere.
- **Standing.** Trading in a port raises your standing there, which narrows the dealers' margin and lowers repair costs. Being caught with opium wrecks it.
- **Weather.** Each sea has a monthly forecast, right about four times in five. Typhoon season in the north runs June to October. Storms damage ships and can blow you off course.
- **Fleet.** Up to five ships that sail together and share one hold. Lose a ship and you lose whatever the rest cannot carry.
- **Pirates.** Give standing orders to fight or run before you sail. Guns win fights and booty; fast ships run better.
- **Li Yuen.** Pay his agent in Hong Kong and his fleets leave you alone, and sometimes drive off other pirates.
- **Money.** The bank in Hong Kong pays 0.5% a month and is safe from thieves. Elder Brother Wu lends at 3% a month, compounding.
- **Opium.** The most profitable cargo and the riskiest. Ports ban it from time to time: prices jump there, and so do seizures.
- **Gold.** Legal bullion: high value, steady prices, cheap in Nagasaki and dear in Calcutta. But when a port declares a ban it sometimes covers gold too (50% by default, *Cargo → Sometimes contraband* in Admin). While it does, gold sells for more there and customs will seize it. The market and price board flag gold as banned in those ports.
- **The Port Authority.** Arriving in any port but Hong Kong (a free port), you first meet that port's tax officer. Declare what each line of cargo is worth with its slider (0 to 150% of its true worth there). She takes her rate (1% in Singapore up to 4.5% in Calcutta, drifting a little each month) on what you declare, or buys the line at your declared price, or goes through the hold and finds the lie: full tax, a fine and lost standing. Small lies are a fair gamble where the rate is high; big lies rarely pay. You can slip her a sweetener (she may refuse), buy back what she bought for her price plus 25%, or over-declare to raise your standing. How much of her odds you see depends on the difficulty. Each port's officer, base rate and mood are in *Admin → Ports*; her odds under *Economy*; her pictures are the port's `taxlady_bored`, `taxlady_curious`, `taxlady_hungry`, `taxlady_tax`, `taxlady_buyout` and `taxlady_caught` roles in the Media Library (several in a role = a different one each time).
- **Winning.** When the game length runs out, the house with the highest net worth is Taipan.

### The late game (19 Nov 2026)

- **Ranks above Taipan.** Tai-Pan of the China Seas ($25M), Merchant Lord ($50M) and Hong Master ($100M), for a 10-year game; they scale with the game's length (a 5-year game halves them). Title and the Mayor's ceremony only, with her own grander lines (`m.promote_top.*`). Badges in `web/assets/rank-badges/`; the base length is *Game Setup → Ranks are set for*, and the *Grows with game length* tick is on each rank row.
- **Port shares.** Ten shares in every port, shared by all houses, on *Port → Services* in any port. Each share held cuts that house's Port Authority tax there by 10%; the biggest holder is Patron of the port (news when it changes). They count in net worth at what was paid and can be sold back for it. *Economy → Port shares*.
- **The great house.** At home only: Townhouse ($500k), Mansion ($2M), Palace ($6M), built in turn. Each raises home standing once (bought standing, like a gift: no extra borrowing) and cuts the chance of being robbed ashore at home. Counts in net worth at what was paid. Pictures: Media Library → Home Port Services → Great House.
- **The flagship.** Ship type *Flagship* (class Flagship): one per house, outside the 5/5/5 limits, named when bought. Big hold and heavy guns, pirates (and the pirate queen) find the fleet 40% less often, and she always sinks last. Lost, a new one costs full price. Pictures: Ships → Flagship, and Scenes → *Sea battle: the flagship* for her fights.
- **The Mayor's commissions.** The home Mayor offers one yearly goal and one short contract at a time (*Port → Services* at home): sell a cargo in a port, a supply run to a port short of a cargo, or reach a standing in a port. A short job asks for at most 35% of the hold and a yearly goal 60%; cargo bought in the job's own port does not count. The card sits above the bank while an offer or job is live, and an excellent offer raises the Mayor's Commission Notification on its own screen. Done in time: silver, home standing and usually a perk. Missed: nothing lost. *Economy → The Mayor's commissions*.

### After the $110 million game (Game 3 review, 19 Nov 2026)

- **Booms don't stack.** When a shortage, a crash or boom, a hot-tip boom and a ban meet on one cargo in one port, only the strongest counts, and a boom's price never runs past its own size. *Pirates & Customs → Crashes and booms → Booms stack* turns the old multiplying back on.
- **Selling into a boom uses it up.** A sale of 3 x the cargo's depth ends a boom (or a shortage); a smaller sale shrinks it in proportion, and that part of the sale's price drop stays instead of springing back. *Selling this many depths ends a boom*.
- **The dealers' purse.** Each port's dealers have only so much silver a month for each cargo (0.75 x its depth at its usual price, times the port's *Dealers' purse size* in *Ports*). A sale past it pays 35% for the rest, so a huge hold is sold across several ports. The trade bar shows what is left; the Dealer's margin card shows what a short purse costs. *Economy → The dealers' purse*.
- **Calmer wild cargoes, fewer tips.** Saved monthly swings for porcelain, tea and silk were lowered once to at most 0.2, 0.3 and 0.2, and the saved hot-tip chances halved once (25% at home, 10% elsewhere by default). Anything set by hand afterwards stays.
- **Running costs.** Every month each ship costs 2% of her price plus $15 a gun or cannon, a quarter more for each rank above Merchant. Each December the great house costs 6% of what was paid for it and each patronage 5% of its shares. Taken from silver, then the bank, then the debt; shown in the accounts and the Tally Book. *Economy → Crew wages and upkeep* and *Prices and upkeep that grow with the house*.
- **Prices that grow with the house.** Shares, the great house and the Mayor's delivery fees are multiplied by the square root of (net worth / $1M), at least 1 and at most 10.
- **Pirates follow the money.** A rich house is attacked a little more often, meets fleets with more guns that last longer, and finds the pirate queen up to twice as often. *Pirates & Customs → Matched fights* (the "rich house" lines).

## Project layout

| Path | Contents |
|---|---|
| `engine.py` | All game rules. No networking or file access, so it is easy to test. It holds no numbers of its own: everything comes from the settings. |
| `config.py` | Every setting and its default, the description the Admin page is drawn from, and the checks applied before anything is saved. Add a setting here and it appears in Admin. |
| `strings.py` | Every line of wording, in English. |
| `cast.py` | The default cast: profile cards, voices and who reads which line. |
| `voice.py` | Inworld voices: works out who reads a line, makes the audio on request, keeps it in `cache/voice/`. |
| `house_voice.py` | The house voice: the style every spoken line is written in, and the rewritten lines laid over `strings.py` (old wording becomes the family wording). |
| `server.py` | Web server, live updates to every screen, saves, and the admin interface. |
| `journal.py` | The records: writes the game journal and the server log, reads them back for the Captain's Report, and prunes old ones. |
| `stats.py` | The Tally Book's numbers: works out a player's voyage and career from the journal, with the fair-play rules. Never writes anything. |
| `replay.py` | Plays a recorded month again from the journal and checks it comes out the same. `python replay.py --list` shows the recorded games. |
| `journal/` | Created on first run: one folder per game under `games/`, one server log per day under `server/`. Not uploaded to GitHub. |
| `web/` | Player screen (`index.html`, `player.js`, the Port Authority desk in `customs.js` and `customs.css`), Tally Book (`stats.html`, `stats.js`, `stats.css`), harbor board (`board.html`, `board.js`), admin (`admin.html`, `admin.js`, its floor plan in `office.js` and `office.css`, `company.css` and `workshops.css` for particular pages), chart and styles. |
| `fonts.py` | Downloads the Google Fonts named under Look & Style into `web/fonts/` once, in the background, so every screen gets them from the game with no internet. Run `python fonts.py` to fetch them by hand. |
| `web/fonts/` | The downloaded fonts. Copy it with the folder so a Pi without internet has them. |
| `config/` | Created on first save: `settings.json`, `lang/`, `presets/`, `backups/`. |
| `pi/`, `run.sh` | Raspberry Pi / Linux service installer and runner. |
| `tests/sim_test.py` | Plays 40 full games with bots and checks the rules never break. Run `python tests/sim_test.py`. |
| `tests/config_test.py` | Checks the settings, the wording, and that a game survives its ports, cargoes and ships being changed mid-game. |
| `tests/journal_test.py` | Plays recorded bot games through a restart, admin corrections and a settings change, then replays every month from the journal and checks each comes out exactly as recorded. |
| `tests/stats_test.py` | Plays recorded bot games and checks the Tally Book: the books balance, fair play holds while a game runs, everything opens when it ends, and the career adds up. |
| `tests/lender_test.py` | Checks Madam Wu's advice when a house borrows or repays: the tier follows the collectors' line, the lines take turns, the voice drops the amounts, and family wording. |
| `tests/customs_test.py` | Checks the Port Authority: the desk on arrival, over-declaring, buyouts and buy-backs, the honest filing at month end, drifting rates and who reads her lines. |
| `tests/voice_test.py` | Checks the cast and the voice layer against a pretend Inworld, so it runs offline. |
| `tests/house_voice_test.py` | Checks the house voice: every rewritten line keeps its names, the voice reads the new lines without amounts, and family wording still gives the old ones. |

Legend Story continuity (22 November 2026): the approved Epic Tale treatment is implemented in `web/legend.js` and `web/legend.css`. Chapter art and branded titles frame the spoken story, choices read as story paths, and the ending uses the last story line, a featured actual reward, full gains/costs and quiet silver/cargo/standing totals. Separate honour/share screens retain their behavior. Preview it in Command Center > Scene Theatre. Local browser QA covers choices, an ending with no immediate reward, a reward ending, the next chapter and phone scrolling. The 33 Legend and honour tests pass. Not deployed to the Pi.
