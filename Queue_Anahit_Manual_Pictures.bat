@echo off
rem Queues the Captain's Manual's pictures of Madame Anahit Sarkissian (key "gamemaster"), who presents the How to win chapter.
rem The chapter shows her twice at once (large on the left page, and beside the four stages), never the same picture, so she
rem needs several 3:4 profile pictures:
rem   1. Teaching at the table: house + clean pair x3 = 6 pictures (roles portrait, speaking, help).
rem   2. Sweeping in her winnings: house + clean pair x2 = 4 pictures (roles portrait, idle).
rem All are tagged "manual". Clean ones are not NSFW and are the only ones a Family-friendly screen shows.
rem 10 pictures on the live game (the Pi). Run on BIGBOX. Check them in Admin ^> Media Library before keeping them:
rem her profile pictures rotate through every screen that shows her, so kept ones appear on the Dashboard and Table too.
rem Run Deploy_To_Pi.bat FIRST so the Pi knows her. Extra options go to both steps, e.g.  --dry   or   --only clean   or
rem   --server http://127.0.0.1:8765   (this PC's test game)
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
echo.
echo === 1 of 2: teaching at the table ===
%PY% tools\queue_persona_pairs.py --who gamemaster --tag manual --roles portrait,speaking,help --count 3 --mood "leaning forward over the gilded table to explain the game, one gloved finger raised, the jewelled bell just rung, a knowing smile, looking straight at the viewer" %*
echo.
echo === 2 of 2: sweeping in her winnings ===
%PY% tools\queue_persona_pairs.py --who gamemaster --tag manual --roles portrait,idle --count 2 --mood "sweeping a heap of silver coins across the gilded table toward herself with one gloved hand, chin lifted, a triumphant smile, looking straight at the viewer" %*
echo.
echo Watch them arrive in Admin ^> Media Library (jobs). The Manual picks them up on its next reload.
pause
