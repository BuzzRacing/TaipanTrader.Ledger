@echo off
rem Queues the VOYAGE CHRONICLE's group shot on the live game (the Pi). Run on BIGBOX, after Deploy_To_Pi.bat.
rem Your chosen women together on a wooden dock with a great 1860s ship unloading behind them: the story's last
rem picture. Each is painted from her own picture in the Media Library, so the faces stay hers.
rem Default = First Mate, Powder, the comprador and the banker; 1 sultry + 1 clean (the clean one is all a
rem family-friendly screen sees). Filed under Scenes > "Chronicle finale", tagged "chronicle-finale".
rem The same thing is in Admin > Media Library > Recipes ("Voyage Chronicle: the group shot"), where you can pick
rem the cast from a list.
rem
rem Try it first:     Queue_Group_Shot.bat --dry
rem Another cast:     Queue_Group_Shot.bat --who lender,bosun,pirate,taxlady --count 4     (2 to 6, left to right)
rem Extra wording:    Queue_Group_Shot.bat --mood "lanterns just lit, a little champagne"
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_group_shot.py %*
echo.
pause
