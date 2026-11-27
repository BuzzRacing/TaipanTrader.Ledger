# Table visual polish — 27 November 2026

Deployed `20261127polish6`. The chart and all SVG actors now share an explicitly
fitted 5:3 world rectangle, centered in the stage. Surroundings use a blurred,
darkened copy of existing chart art instead of flat teal gutters. The overview
keeps full geography; a cover/crop prototype was rejected in browser because
it cut northern and southern ports. Ships and overlays remain undistorted.
Stage dimensions are cached until resize. App becomes measurable before the
first geometry calculation. Story/duet chart padding is normalized.

Fleet Bloom vessels gain individual wakes (hidden under reduced motion).
Scene header now names departures, arrivals, storms, battles, robbery,
aftermath, homeward and milestone beats rather than always following the
underlying live game's port phase.

Browser checked wide overview, eight-ship voyage with wakes, and 768x1024
storm layout. No console warnings/errors. Viewport tests cover aspect, full
geography and center alignment; camera, motion, 90-route and fleet tests passed,
along with JS syntax. Four deployed hashes matched local. Live page initialized
the fitted world and loaded the new version without errors. No backend restart,
game actions or audio changes.

Backup: `/home/madlively/SeaTrader/backups/table-polish6-20261127/`.
