@echo off
rem Queues the NSFW halves of HARBOR ACTIVITY's closing company pictures (/stats) on the live game (the Pi).
rem Run on BIGBOX, after Deploy_To_Pi.bat.
rem Three versions, each with its own six women, painted from their own pictures in the Media Library:
rem   backstage  in the wings before the curtain
rem   dock       on the quay with the crew, ready to sail
rem   lunch      a candid lunch break, nobody posing
rem Each in both shapes (wide for screens, tall for phones), 3 of each = 18 pictures, filed NSFW under Scenes >
rem "Harbor Activity: ...". The page shows them when its switch is on Uncensored; Clean never does.
rem The same thing is in Admin > Media Library > Recipes ("Harbor Activity: ..."), where you can change the cast.
rem
rem Try it first:     Queue_Stats_Group_NSFW.bat --dry
rem Fewer:            Queue_Stats_Group_NSFW.bat --count 1
rem One shape:        Queue_Stats_Group_NSFW.bat --shape tall
rem Extra wording:    Queue_Stats_Group_NSFW.bat --mood "candlelight"
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
for %%S in (backstage dock lunch) do (
  echo.
  echo === %%S
  %PY% tools\queue_group_shot.py --scene %%S --only sultry --count 3 %*
)
echo.
pause
