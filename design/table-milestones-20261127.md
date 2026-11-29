# Promotion and estate milestone stories — 27 November 2026

Deployed `20261127milestones1`. Promotion sequence: rank seal reveal, existing
Mayor congratulations, letter-of-commission card. Uses configured rank badges
and recorded title, previous rank, Captain/House, worth, fleet and date where
available. Cards sit above the map, opposite the Mayor. Estate upgrades receive
an estate reveal and cost/standing summary, with existing estate service artwork.

Exporter copies queued promotion records when still available; acknowledged
historical promotions fall back only to the event's rank/id/port, omitting
unavailable figures. Estate milestones require explicit recorded stages 1-3,
with their cost/rep and home port; metadata-free action receipts and estate sales
do not create upgrade celebrations. Live/event promotions deduplicate by pid/id.
Cargo-tier-only ceremonies remain outside this rank sequence.

No new dialogue or gameplay rules. Existing promotion clips remain on the
congratulations beat; introduction and summary cards are silent. Pause and
reduced motion use existing controls; the seal reveal respects reduced motion.

Browser previews checked rank seal, spoken-text beat, commission figures,
estate summary and 768x1024 layout (summary fit without scrolling). No console
warnings/errors. Milestone/director tests and story/export/privacy tests passed;
syntax and compilation checks passed. No live milestone was triggered for QA;
listening QA was not performed.

Five deployed files matched SHA-256 before service restart; service active.
Live page loaded the release and card layer without errors. Backup:
`/home/madlively/SeaTrader/backups/table-milestones1-20261127/`.
Preview scenes: promotion, estate.
