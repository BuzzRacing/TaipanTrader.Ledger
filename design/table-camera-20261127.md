# Table camera prototype — 27 November 2026

First local increment toward phases 0 and 1 of the spectator development plan.

- Added a pure shot descriptor and deterministic camera sampler in TableMotion.
- Voyages establish the route, approach and track the ship, then pull back to
  the route overview. All camera motion uses the same scene time as the ship.
- Expanded the landscape chart beneath the persona and white captions.
- Kept an aspect-correct chart above the persona in portrait layouts.
- Added cache versions for the three changed static assets.

Validated in the disposable browser theatre at 1600x900 and 768x1024. Fixed an
old persona stacking rule exposed by the enlarged chart and portrait letterboxing.
Camera tests cover endpoints, close tracking, finite frames and reduced-motion
overview. Existing motion, director and 90-route tests passed. JS syntax passed.
Browser pause held the camera transform. Preview sound remains disabled.

This is a local prototype, not a completed phase or a live deployment. The scene
contract currently describes camera shots only; full event anchoring, safe
composition around every destination, continuous arrival handoff and all story
types still need development. Fleet Bloom and port dioramas remain future work.

## Camera release 2

Deployed the next increment as `20261127camera2`: voyage camera now ends at the
destination's port framing, landfall retains the recorded origin route when
available, and arrival/trade scenes can layer their existing port artwork over
the chart. Portraits move to the opposite side for right-edge map targets.

Disposable browser theatre verified voyage tracking and Singapore arrival;
camera, director, motion and 90-route tests passed. All five deployed static
files matched local SHA-256. Live page loaded the new version with no console
warnings/errors. No backend restart or saved-game action was needed. Backups:
`/home/madlively/SeaTrader/backups/table-camera2-20261127/`.

This delivers the first camera release, not the full plan: Fleet Bloom, port
activity animation, expanded event anchoring and campaign history remain ahead.
Audio listening and every-port visual coverage were not performed in this pass.
