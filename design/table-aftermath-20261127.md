# Battle aftermath — 27 November 2026

Deployed `20261127aftermath1`. Recorded battle results now play reckoning,
aftermath, then survivor movement toward port. Each report ship keeps its slot
while its hull bar drops from hull0 to hull1/max. Lost vessels fade away and
leave a cross/gap; summary lists their names. Surviving artwork is desaturated
when damaged. The homeward beat regroups only survivors, retaining their final
hull percentages. Wrecked fleets receive no homeward beat. The ordinary fleet
marker is hidden for these close-ups to avoid duplicate vessels.

All damage/loss display comes from report.ships, never current or replacement
ships. Invalid/incomplete snapshots are omitted. The near-port movement is
illustrative, not a claimed precise battle position or a new navigation action.
Existing arrival events continue after the added sequence. No engine changes,
new spoken lines, save manipulation or backend restart.

Automated aftermath tests cover recorded hulls, explicit losses, invalid data,
chronology and no homeward for total loss. Pirate, director and details tests,
JS syntax and Python preview compilation passed. Browser fixture showed 35%
and 75% survivors plus one lost ship, then exactly two survivors; Pause held
their transform. No browser warnings/errors. Total-loss gating was tested in
logic, not separately watched in-browser. Preview scenes: aftermath and
aftermath-wrecked. No audio listening QA.

Five deployed files matched SHA-256; live page loaded the new director version
without console errors. Backup:
`/home/madlively/SeaTrader/backups/table-aftermath1-20261127/`.
