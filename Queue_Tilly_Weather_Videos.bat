@echo off
rem Queues weather-report clips of Tilly Marsh (the Gazette Crier): NSFW + clean 10-second looping pairs made from
rem her own regional weather pictures, same movement and seeds, for Compare in the Media Library. Each weather has
rem its own movement written for the generator: calm (fanning herself in the heat), fair (breeze, rings her bell),
rem squalls (leaning into wind and rain, laughing), typhoon (braced against the storm, shouting a warning).
rem Default: every sea x every weather, 1 take each = 32 clips. Runs on the farm (Wan 2.2 in ComfyUI on BIGBOX).
rem Try one first:   Queue_Tilly_Weather_Videos.bat --kinds typhoon --regions china
rem   --dry                        show the pictures and movements, queue nothing
rem   --kinds calm,fair            some weathers only (calm, fair, squalls, typhoon)
rem   --regions north,bengal       some seas only (north, china, south, bengal)
rem   --count 2                    more takes per version (1 to 4)
rem   --only nsfw   or   --only clean
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_weather_videos.py %*
echo.
pause
