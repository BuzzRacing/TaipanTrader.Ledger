# Campaign map — 27 November 2026

Deployed `20261127campaign1`. Idle map shows up to twelve recorded passage
trails using existing offshore route geometry. Repeated passages thicken the
faint trails. Visit rings show journal-derived visit counts. Home-port estate
emblem grows from townhouse to mansion to palace using the configured stage
and title. A footer caption identifies year, ports visited and visual meaning.

History is reused from stats.voyage's journal cache; no new history ledger or
game-state writes. Solo-only campaign export allowlists route counts, visits,
home and estate stage/title. Missing journal history is explicitly marked and
produces no claimed visits/routes. Multiplayer gets no campaign export/read.
All campaign decoration clears during cinematic scenes so latest history is
not projected onto older queued events.

Campaign privacy/copy/no-mutation/missing-history tests, harbor-view and story
tests passed, plus JS syntax and Python compilation. Browser late-game fixture
verified trails, five visit rings and palace emblem. Live page showed Year 2
and seven visited ports with no console warnings/errors. Feed returned HTTP200
in 0.049 seconds in the post-deploy check. Four deployed hashes matched local;
service restarted active. No live game actions. Audio unchanged.

Backup: `/home/madlively/SeaTrader/backups/table-campaign1-20261127/`.
Preview: `campaign`. This is the first world-transformation increment; chapter
cards, milestone transitions and deeper standing/influence presentation remain
future work. Responsive late-game coverage was limited to the default browser
layout in this pass.
