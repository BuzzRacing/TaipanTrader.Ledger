@echo off
rem Queues Mrs. Evelyn Marlowe's REGISTRATION clips on the live game (the Pi): three NSFW and three clean.
rem On Registration she is the gamemaster, so each is a new picture of her standing in command (opening the
rem register, summoning the next captain, declaring the voyage begun), painted first, then made into a
rem 10-second looping clip of that picture. Filed under Personas, tagged "registration" (clean ones also "clean").
rem Nothing is switched on: tick them in Admin > Media Library. Run on BIGBOX.
rem Leave the window open: it waits for the pictures before it can queue the clips.
rem A scene that already has its clip is skipped, so running this again only fills what is missing.
rem
rem Try it first:      Queue_Marlowe_Registration_Videos.bat --dry
rem One version only:  Queue_Marlowe_Registration_Videos.bat --only clean     (or nsfw)
rem One scene only:    Queue_Marlowe_Registration_Videos.bat --scene summon   (open, summon, declare)
rem Pictures only:     Queue_Marlowe_Registration_Videos.bat --no-clips
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_marlowe_registration_videos.py %*
echo.
pause
