@echo off
rem Queues every port's SHIP MASTER on the live game (the Pi): an NSFW picture and a clean twin, then, once those
rem are painted, a 10-second looping clip of each (an NSFW clip and a clean clip). 4 per port x 10 ports = 40.
rem Prompts come from her Port faces card as it reads on the live game. Filed under Ports > (port), role "shipmaster",
rem tagged "shipmaster-set". Nothing is replaced or switched on: tick them in Admin > Media Library. Run on BIGBOX.
rem Leave the window open: it waits for the pictures before it can queue the clips.
rem
rem Try it first:      Queue_Shipmaster_Pairs.bat --dry
rem Some ports only:   Queue_Shipmaster_Pairs.bat --ports hongkong,manila
rem Clean only:        Queue_Shipmaster_Pairs.bat --only clean
rem Pictures only:     Queue_Shipmaster_Pairs.bat --no-clips
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_shipmaster_pairs.py %*
echo.
pause
