@echo off
rem Queues the VOYAGE CHRONICLE's persona CLIPS on the live game (the Pi). Run on BIGBOX.
rem Each of the 12 places for a woman (six chapters, six fortune moments) gets a 10-second looping clip of her doing
rem her chapter's job: writing the journal, reading her notes, checking the figures, counting on the abacus...
rem A clip is made from the place's own tagged picture (the voyage-end ones first), so the pictures must exist
rem already: run Queue_Voyage_End_Pictures.bat and let those finish first. Wan 2.2 renders them on BIGBOX's ComfyUI,
rem one after another, so give it time. Clips get the same chronicle-* tag, so the Chronicle shows them by itself.
rem Default = every place with a picture, a sultry clip and a clean clip each. Nothing is replaced or deleted.
rem
rem Try it first:      Queue_Chronicle_Videos.bat --dry                    (shows pictures and movements, queues nothing)
rem Some places only:  Queue_Chronicle_Videos.bat --places beat_sale,breath --count 2
rem Clean clips only:  Queue_Chronicle_Videos.bat --only clean
rem Places: breath, race, golden, night, guns, crown, beat_start, beat_debt_free, beat_night, beat_sale,
rem         beat_peak, beat_end
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_chronicle_videos.py %*
echo.
pause
