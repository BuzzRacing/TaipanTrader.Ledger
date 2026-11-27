# Fleet Bloom — 27 November 2026

Deployed `20261127fleet1`. The voyage marker opens into rows of the recorded
ships during the close tracking portion and collapses on approach. Uses existing
topdown artwork, with silhouettes while cutouts load. Ships below half recorded
hull strength are desaturated and carry a smoke trail. A single ship remains a
single marker. Reduced motion keeps the marker and omits the bloom.

The director explicitly carries only event fleet snapshots; missing historical
data never falls back to the current fleet. No engine or saved-game changes.

Added pure formation and bloom helpers and tests for counts, unique stable
slots, no input mutation, endpoints and reduced motion. Fleet, camera, motion,
director and 90-route tests passed; JS syntax and Python preview compilation
passed. Disposable browser preview displayed eight painted ships with no
warnings/errors and confirmed pause holds the traveller. Live page loaded the
new release without console errors; live game currently has one ship, so the
multi-ship visual was verified in the disposable preview only.

Preview: `/table?scene=fleet` on `tools/preview_table.py`.
Five deployed files matched local SHA-256. Previous version backed up on Pi at
`/home/madlively/SeaTrader/backups/table-fleet1-20261127/`.

This pass does not infer per-ship cargo loading or add launch/loss animations;
those require additional event presentation work. Living port activities remain
the next planned increment.
