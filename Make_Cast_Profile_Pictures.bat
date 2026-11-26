@echo off
rem Gives every Taipan Trader character on http://taipantrader.ledger a painted portrait as their profile picture on Admin > Cast & Voices, each set as soon as it is painted (fully dressed, family-friendly,
rem from the prompt on each Cast card, so the sixteen men are painted as men).
rem Double-clicked, it does only the characters with no profile picture yet ("missing"): anyone who already has a
rem fresh portrait from an earlier run gets that one, and only the rest are painted.
rem The window waits for the farm and shows each one as it is set. Closing it early is safe: the pictures still
rem arrive in the Media Library, and double-clicking it again picks up where it stopped.
rem Run on BIGBOX; the Taipan Trader Admin trusts it without a password.
rem Optional: Make_Cast_Profile_Pictures.bat [server] [count] [only] [--dry]
rem   only = one character key (e.g. bosun), or missing, men, women, core, officers, wardens, legends
rem   e.g.  Make_Cast_Profile_Pictures.bat http://taipantrader.ledger 1 all    (a new picture for everyone)
rem   e.g.  Make_Cast_Profile_Pictures.bat http://taipantrader.ledger 1 missing
rem         Make_Cast_Profile_Pictures.bat --dry          (prints the prompts, paints nothing)
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
if "%~1"=="" (%PY% tools\queue_persona_portraits.py --profile http://taipantrader.ledger 1 missing) else (%PY% tools\queue_persona_portraits.py --profile %*)
echo.
pause
