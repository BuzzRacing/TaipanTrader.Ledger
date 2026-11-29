# Weather presentation — 27 November 2026

Deployed `20261127weather1`. Voyages now briefly show Tilly Marsh's existing
weather artwork in a separate recorded-weather inset, preserving Roxana's
existing narration/voice ownership. Selection uses role weather, severity and
destination-region tags; missing regional art falls back only to unregional
art of the same severity. Missing art keeps the text report. Existing Media
visibility filtering applies; no new images were generated.

Regional rough-weather graphics drift during scenes, and recorded squalls or
typhoons add bounded swells around the traveller. Motion uses the scene clock,
pauses with playback and remains static under reduced motion. The inset fades
after the first half of a voyage and moves opposite the main persona. Labels
use frozen regional weather where present, otherwise passage conditions.

Weather-art severity/region/type/fallback tests, details, motion and director
tests passed, plus syntax checks. Disposable rough-voyage browser showed Tilly's
squalls art and swells, with paused fronts holding their transforms and no
console warnings/errors. Live page loaded the release without warnings/errors.
Four deployed files matched SHA-256. No backend restart or live game action.
Backup: `/home/madlively/SeaTrader/backups/table-weather1-20261127/`.

This is the weather portion of the danger phase. Pirate approach staging and
battle formation changes remain future work. Other weather severities and
reduced motion are covered in logic tests, not a full browser matrix; no new
audio listening QA was needed or performed.
