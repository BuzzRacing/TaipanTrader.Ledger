@echo off
rem Queues "happy" victory clips of Powder (the bosun) for the end of a won sea battle, on the live game (the Pi).
rem A clip is filed under the roles of the picture it is made from, so this takes two runs. Run on BIGBOX.
rem   Run 1  she has no "happy" pictures yet: queues 2 NSFW + 2 clean happy stills of her.
rem   Run 2  once those are in the Media Library: queues 2 NSFW + 2 clean 10-second looping clips from them
rem          (Wan 2.2 in ComfyUI on BIGBOX), filed "happy", so a victory always shows one.
rem Extra options pass through, e.g.  Queue_Powder_Victory_Clips.bat --dry   or   --only clean   or   --count 1
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_video_pairs.py --who bosun --role happy --motion victory --tag "happy, victory, motion-victory" --count 2 %*
if not errorlevel 3 goto done
if errorlevel 4 goto done
echo.
echo Queuing her happy pictures first. Run this again when they have finished.
%PY% tools\queue_persona_pairs.py --who bosun --mood "a broad triumphant grin, one fist raised in victory, flushed and delighted after a won sea fight, powder smoke drifting behind her" --tag happy --roles happy --count 2 %*
:done
echo.
pause
