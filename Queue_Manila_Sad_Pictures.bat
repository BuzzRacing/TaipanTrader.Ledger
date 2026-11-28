@echo off
rem Queues an NSFW + clean PAIR of "sad" pictures of Manila's tax lady, Dona Ines Villaraza (her face for Pay Less
rem at the Port Authority desk, in the game and in the Captain's Manual): 2 pictures on the live game (the Pi).
rem From her own cast prompt, filed under Personas > her name, role Idle, tagged "sad" (NSFW) and "sad, clean"
rem (not NSFW). Run on BIGBOX.
rem Extra options go straight through, e.g.  Queue_Manila_Sad_Pictures.bat --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_persona_pairs.py --who officer_manila --mood sad %*
echo.
pause
