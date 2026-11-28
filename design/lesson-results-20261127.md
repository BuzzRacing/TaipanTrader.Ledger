# Market lesson visual revision — 27 November 2026

Published `20261127results1` in response to screenshots 1579–1582.

- Set Sail is centered in a three-column row between reset and the optional
  Show me control. Reuses the Captain screen's outlined SVG sail icon.
- Reset is oxblood red. Results have a green Next chapter button opposite it.
  Navigation follows the actual Manual chapter order; Storms is next and remains
  marked Being written. No Storms lesson was added.
- Results use a tall, sticky persona beside a report on wide pages, stacked on
  narrow pages. Existing persona reactions and Media visibility rules apply.
  Port photograph cards include cargo pictures, quantities, paid amounts and
  animated full/reduced/lost payment segments. Proceeds and profit count up to
  the actual values. Reduced motion presents final figures and static bars.
- Completion celebrates this successful attempt, rather than inheriting a
  previous stored pass when the current attempt failed. Feedback and the
  practical takeaway remain readable and no certificate is issued.
- Voyage now fits the complete official chart artwork inside an SVG. A larger
  painted ship follows a configured illustrative sea course from Singapore to
  Calcutta with port markers, labels and wake, over seven seconds. Its route is
  calibrated to this named illustration, not a straight screen crossing. Chart,
  dimensions, timing, route and four new display labels live in
  `web/assets/manual/lesson.json`. Changing the chart requires recalibration.

Verified in the disposable lesson preview at 1280x720, 1600x900, 1920x1080
(DOM geometry; screenshot surface clipped the wide viewport), and 768x1024.
Observed the ship moving around the peninsula, arrival, sale, successful report,
exact final totals, loaded port photos, buttons and Next Chapter navigation.
Live Manual also completed Singapore sale -> voyage -> Calcutta sale -> Lesson
complete -> Storms. No warnings/errors in the live browser. All practice actions
use disposable games; saved gameplay was untouched.

Lesson-page/practice-process checks and Node sailing/result checks passed.
Node checks include travel duplication, failure, retained cargo, reduced timing,
negative profit, port pictures and preventing false completion after a prior
pass. JS syntax passed. Five deployed SHA256 hashes match local. Static-only
deployment; no backend restart or dialogue changes.

Backup: `/home/madlively/SeaTrader/backups/lesson-results1-20261127/`.
