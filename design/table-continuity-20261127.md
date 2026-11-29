# Table composition continuity — 27 November 2026

Deployed `20261127continuity1`. Sailing compositions now select the persona,
caption and weather-card side from the midpoint of the shot. The moving ship
previously controlled that side every frame, allowing the overlays to jump
across the screen within one voyage. Port shots retain their existing placement.
The camera still follows the ship and eases into the destination.

Checked the disposable journey in the in-app browser at 1600x900: departure,
sailing, pause/resume, landfall, mayor welcome and customs activity. Persona side
was unchanged between the beginning and end of sailing. Portrait preview also
initialized. No browser warnings/errors. Camera, motion, all 90 directed routes,
fleet tests and JavaScript syntax passed. Live page loaded the new versions;
all three deployed SHA256 hashes matched local files. No saved-game actions or
backend restart.

Chrome native input was unreliable: the preview URL was inadvertently submitted
to its Claude sidebar. Review continued in the isolated in-app browser; this
does not constitute a Chrome compatibility verification.

Backup: `/home/madlively/SeaTrader/backups/table-continuity1-20261127/`.
