# Manual Market sailing transition — 27 November 2026

Deployed `20261127sailing1`. After the purse question is answered, a full-width
brass-bordered Set sail button makes the next destination explicit. It remains
available after partial sales. This lesson starts with purchased cargo aboard;
it does not add a buying step or change the practice rules.

Sailing replaces only the lower market/sales section for five seconds with the
gallery's chart artwork and a moving painted ship, lifted from its white
background using the Table's edge-connected white-removal approach. The upper
tutor requests speaking artwork at departure and happy artwork at arrival,
using the existing Tutor selection rules. Available media determines how closely
the selected expression matches. Arrival restores the market and focuses the bar.
Reduced motion uses a short static transition. Requests are guarded against
duplicate clicks; unsuccessful requests restore the original port with an error.

Browser verified a partial Singapore sale, map/ship crossing, changed persona
artwork, retained 1,800 silk in Calcutta, and a subsequent sale there. Live Manual
also completed the transition with 2,000 silk and no console warnings/errors.
No saved game was touched: all actions used the disposable Manual practice API.

Checks: lesson-page tests, practice tests, sailing-flow Node tests (duplicate
clicks, success, failure, cargo and reduced timing), JS syntax and preview Python
compilation passed. Three deployed hashes matched local. No backend restart.
Backup: `/home/madlively/SeaTrader/backups/lesson-sailing1-20261127/`.

`tools/preview_lesson.py --gallery http://192.168.1.69:8765` previews local lesson
JS/CSS against the existing LAN Manual. It permits only the practice API for POST.
