# Pirate presentation — 27 November 2026

Deployed `20261127pirates1`. Confirmed pirate reports add one silent 4.5-second
approach beat before existing battle dialogue, deduplicated per Captain/turn.
The encounter layer displays the snapshot fleet using existing topdown artwork
and dark pirate silhouettes. It illustrates run orders by drawing away, fight
orders by turning broadside, and leaves unknown orders neutral. Only a report's
orders or a same-turn recorded passage supplies the response.

Approach captions use original enemy count; battle captions use remaining
enemies. At most twelve pirate silhouettes render, with the actual count still
shown in text. Approach also works for a completed encounter caught in the
journal. No extra outcomes, random rolls, gameplay actions or new spoken lines.

Tests cover confirmed pirate scenes only, fight/run metadata, counts and later
round approach deduplication. Pirate, director and details tests passed, JS
syntax and preview compilation passed. Browser previews verified fight and run
responses and pause holding transforms without warnings/errors. Live loaded
the version and encounter layer without errors. No live attack was triggered.
Five deployed static files matched SHA-256. No backend restart.

Backup: `/home/madlively/SeaTrader/backups/table-pirates1-20261127/`.
Preview: `battle` and `pirates-run`. No listening QA; existing dialogue owns its
original clips. The spatial encounter is illustrative near the port, not an
invented precise geographic attack coordinate. Detailed damage aftermath and
war-fleet variants remain future work.
