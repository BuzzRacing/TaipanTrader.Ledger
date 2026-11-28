@echo off
rem Queues the VOYAGE CHRONICLE's persona pictures on the live game (the Pi). Run on BIGBOX.
rem The end-of-game story has 13 places for a woman: seven chapters and six moments beside the fortune line.
rem Each place gets its own scene, painted tall (3:4), tagged "chronicle" and its own chronicle-* tag, so the
rem Chronicle finds it by itself. The tags are shared: the pictures also take turns as her portrait elsewhere.
rem Default = 13 places x (1 sultry + 1 clean) = 26 pictures. The clean ones are the only ones a family-friendly
rem screen sees. Nothing is replaced or deleted.
rem
rem Try it first:      Queue_Chronicle_Pictures.bat --dry                   (prints every prompt, queues nothing)
rem Some places only:  Queue_Chronicle_Pictures.bat --places race,golden --count 3
rem Other looks:       Queue_Chronicle_Pictures.bat --tiers topless,nude,clean
rem Places: breath, race, golden, night, guns, crown, close, beat_start, beat_debt_free, beat_night, beat_sale,
rem         beat_peak, beat_end
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_chronicle_pictures.py %*
echo.
pause
