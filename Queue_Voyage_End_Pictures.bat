@echo off
rem Queues the VOYAGE'S END pictures for the Voyage Chronicle on the live game (the Pi). Run on BIGBOX.
rem One shared look for all 13 places: the last evening of the voyage, one warm lamp, oxblood and brass, something
rem from the voyage in her hands. Every woman is turned towards the words and reading the page, not looking at you.
rem Default = 13 places x (1 sultry + 1 clean) = 26 pictures, tagged "chronicle", "voyage-end" and the place's tag.
rem Where a place has voyage-end pictures the Chronicle shows only those. Nothing is replaced or deleted.
rem The same set is in Admin > Media Library > Recipes ("Voyage Chronicle: voyage's end") once the Pi is updated.
rem
rem Try it first:      Queue_Voyage_End_Pictures.bat --dry                   (prints every prompt, queues nothing)
rem Some places only:  Queue_Voyage_End_Pictures.bat --places race,golden --count 3
rem Other looks:       Queue_Voyage_End_Pictures.bat --tiers topless,nude,clean
rem Places: breath, race, golden, night, guns, crown, close, beat_start, beat_debt_free, beat_night, beat_sale,
rem         beat_peak, beat_end
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_voyage_end_pictures.py %*
echo.
pause
