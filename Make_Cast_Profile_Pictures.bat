@echo off
rem Paints a new portrait for every Taipan Trader character on http://taipantrader.ledger and makes it that
rem character's profile picture on Admin > Cast & Voices, as soon as it is painted (fully dressed, family-friendly,
rem from the prompt on each Cast card, so the sixteen men are painted as men).
rem The window waits for the farm and shows each one as it is set. Closing it early is safe: the pictures still
rem arrive in the Media Library, and running this again with "missing" paints only who still has no picture.
rem Run on BIGBOX; the Taipan Trader Admin trusts it without a password.
rem Optional: Make_Cast_Profile_Pictures.bat [server] [count] [only] [--dry]
rem   only = one character key (e.g. bosun), or missing, men, women, core, officers, wardens, legends
rem   e.g.  Make_Cast_Profile_Pictures.bat http://taipantrader.ledger 1 missing
rem         Make_Cast_Profile_Pictures.bat --dry          (prints the prompts, paints nothing)
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_persona_portraits.py --profile %*
echo.
pause
