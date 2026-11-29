@echo off
rem Paints the pictures the screens from the Crimson Ledger merge of 29 Nov 2026 look for, clean, only what is missing:
rem   finale      the Voyage Chronicle's poster, wide and tall (Roxana, Powder, Lau and Malcolm)        4 pictures
rem   chronicle   the Chronicle's twelve places, each facing into the page                              24 pictures
rem   commission  each port's Mayor asking for help (the Mayor's commission notice)                    10 pictures
rem   rot         Roxana with spoiled cargo (the rotten-cargo warning before a buy)                       8 pictures
rem   pick        Powder pointing / thumbs up on the sea-battle pick button                               6 pictures
rem   sad         each Port Authority officer's sad face (Pay Less at the desk, the Manual's desk lesson) 22 pictures
rem   hungry      each warden's hungry face (the jail screens; no jailer is happy)                        20 pictures
rem Run on BIGBOX with the Pi switched on. Safe to run again: it only paints what is still missing.
rem Extra options pass through, e.g.  --list  (what is there and what would be painted, queue nothing)  or  --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py finale chronicle commission rot pick sad hungry %*
echo.
pause
