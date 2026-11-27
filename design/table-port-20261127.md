# Port activity — 27 November 2026

Deployed `20261127port1`: a small map-anchored dock/market stage for purchases
and sales, silver transfers for banking, and repair sparks at the shipyard.
Cargo moves toward the ship on purchases and toward the market on sales;
silver travels in the opposite direction. Four staggered props represent the
activity, not literal unit counts. Existing receipts carry the exact figures.

Only validated recorded trade receipts and nonzero finite bank balance pairs
activate transfers. Repair activity requires a recorded repair event. All motion
uses the scene clock and freezes on Pause. Reduced motion shows the labelled
static stage. One finite animation per event avoids repeated loading while a
viewer lingers. No game actions, engine changes or live save access were used.

Browser preview checked buy, sell, bank deposit and repair; sale Pause held
actor transforms. Preview initially hit an old cached details module, fixed by
versioning all changed assets before deployment. Preview restart produced an
expected connection warning. Bank withdrawal direction is covered by automated
tests, not a separate browser scene check. Audio listening was not performed.

Port activity, details and director tests passed, plus JS syntax and Python
preview compilation. Four deployed static files matched local SHA-256. Live
page loaded the new details version/activity layer with no warnings/errors.
Backup: `/home/madlively/SeaTrader/backups/table-port1-20261127/`.

Preview scenes: `buy`, `sell`, `bank-deposit`, `bank-withdraw`, `repair`.
Future port work: ship launches, customs inspection boats and Mayor commissions.
