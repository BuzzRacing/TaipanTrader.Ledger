# Port event additions — 27 November 2026

Deployed `20261127port2`: ship purchases animate the recorded ship class from
the shipyard to its berth; customs declarations bring in a lantern inspection
boat; accepted/completed Mayor commissions draw a green objective line to the
recorded destination. Commission framing includes both ports. These objective
lines are illustrative links, not navigable sailing courses.

The read-only exporter now includes purchased ship class and an allowlisted
commission snapshot (kind, port, good, qty, fee, due), and recognizes
contract_taken/contract_done events. Public-game exports remain empty. New
tests check copies do not change with journal mutation and extra fields do not
leak. No engine changes or live game actions.

Browser previews checked launch, customs and commission, including destination
framing. Focused activity, details, director, story and harbor-view tests passed,
along with JS syntax and Python compile checks. All five deployed files matched
local SHA-256 before service restart; service returned active. Live page loaded
the new version with no warnings/errors. Listening QA was not performed.

Backup: `/home/madlively/SeaTrader/backups/table-port2-20261127/`.
Disposable preview scenes: launch, customs, commission.
