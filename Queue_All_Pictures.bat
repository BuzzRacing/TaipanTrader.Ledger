@echo off
rem Paints every picture Taipan Trader shows that is still missing on http://taipantrader.ledger, clean only:
rem the cast's moods and wallpapers, the Port Authority desk and results, the weather, storms, jails, Legends,
rem the Voyage Certificate, the sea battles, the Table, every port, ship, scene, service and rank badge.
rem About 730 pictures the first time (roughly ten hours on the farm). Each picture is counted against the
rem library and the farm queue first, so running it again only paints what is still missing. Nothing is replaced.
rem Every prompt is checked first (no adult wording, nothing modern, the sixteen men painted as men); one
rem failure and nothing is queued. Run on BIGBOX; the Taipan Trader Admin trusts it without a password.
rem   Queue_All_Pictures.bat --list     what each set would paint, and what is already there
rem   Queue_All_Pictures.bat --dry      print every prompt, queue nothing
rem The sets one at a time: the Queue_*.bat files beside this one (see tools\taipan_pictures.py).
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py all %*
echo.
pause
