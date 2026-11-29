@echo off
rem Queues the VOYAGE CHRONICLE's poster paintings on the live game (the Pi). Run on BIGBOX, after Deploy_To_Pi.bat.
rem Your chosen women on a quay with a port-to-ship gun battle behind them: the story's last page, which the game
rem prints as one of four posters. Each is painted from her own picture in the Media Library.
rem Two shapes: wide for screens, tall for phones. Default = First Mate, Powder, the comprador and the banker,
rem both shapes, 1 sultry + 1 clean of each = 4 pictures (the clean ones are all a family-friendly screen sees).
rem Filed under Scenes > "Chronicle finale", tagged "chronicle-finale".
rem The same thing is in Admin > Media Library > Recipes ("Voyage Chronicle: the poster paintings"), where you can
rem pick the cast from a list.
rem
rem Try it first:     Queue_Group_Shot.bat --dry
rem Another cast:     Queue_Group_Shot.bat --who lender,bosun,pirate,taxlady --count 4     (2 to 6, left to right)
rem One shape:        Queue_Group_Shot.bat --shape tall
rem Extra wording:    Queue_Group_Shot.bat --mood "heavy rain and lightning"
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_group_shot.py %*
echo.
pause
