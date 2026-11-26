@echo off
rem Regional, EXTREME weather pictures for the Newspaper's weather glass on the live game (the Pi):
rem Tilly Marsh (the Gazette Crier) on each sea's own shore - Nagasaki (Yellow Sea & Japan), Hong Kong (South China
rem Sea), Singapore (Straits & Java Sea), Calcutta (Bay of Bengal) - in weather turned all the way up:
rem blazing sun in a dead calm, a hard bright breeze, a gale blowing sideways, a full typhoon.
rem Per sea and weather: 3 NSFW (nude) + 1 clean = 64 pictures. Filed under Personas > Tilly Marsh, role "weather",
rem tagged "weather, weather-<kind>, region-<sea>" (", clean" on the clean ones). Run on BIGBOX.
rem DEPLOY FIRST (Deploy_To_Pi.bat): the tool stops if the Pi's weather glass does not know region tags yet.
rem   Queue_Weather_Regions.bat --dry                      print the prompts, queue nothing
rem   Queue_Weather_Regions.bat --regions bengal           one sea only (north, china, south, bengal)
rem   Queue_Weather_Regions.bat --kinds squalls,typhoon    some weathers only (calm, fair, squalls, typhoon)
rem   Queue_Weather_Regions.bat --nsfw 4 --clean 2         more poses per sea and weather (0 to 4 each)
rem   Queue_Weather_Regions.bat --only nsfw --from 4       add pose 4 of each later without repeating 1 to 3
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_weather_regions.py %*
echo.
pause
