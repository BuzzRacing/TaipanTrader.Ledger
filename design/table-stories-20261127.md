# Story sequence coverage — 27 November 2026

User clarified that Legends, storms, sea battles and robbery are the core story
animation sequences. Audit found existing legend/storm/battle sequences, but
robbery missing from the spectator feed. Added a robbery scene for Magpie with
recorded street silver or warehouse goods/value. Uses the existing verified
robbery voice line while available; a historical report without its line stays
silent rather than giving Magpie the journal's administrative summary.

Robbery settle now deep-copies the approved story into its journal event. The
Table exports that report at open level and live robbery state only in solo.
Director deduplicates live/event versions by pid/turn/id. Fast Captain dismissal
does not remove the recorded loss report. No changes to monthly story selection
rules or player acknowledgement. Legends still follow their existing live beat
feed; this pass does not add historical replay of dismissed Legend chapters.

Story backgrounds now layer over the map alongside the persona. Found and fixed
an older `.is-story .hv-board` z-index:10 rule which put the enlarged map above
portraits and captions. All Table story/duet boards now stay at layer 3 beneath
the speaker and text. This corrects composition across the existing sequences.

Browser previews verified warehouse robbery, storm and Legend compositions,
with no console warnings/errors. Robbery pytest suite: 14 passed. Table robbery,
director, story (including fast dismissal), harbor-view and campaign tests
passed, plus syntax/compile checks. No new spoken prose was authored. Audio
listening QA was not performed.

Deployed `20261127stories1`, six files verified by SHA-256 before backend restart.
Service returned active; live page showed correct version/layer without errors.
Backup: `/home/madlively/SeaTrader/backups/table-stories1-20261127/`.
Preview scenes added: robbery and robbery-house.
