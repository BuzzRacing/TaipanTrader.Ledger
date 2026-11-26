@echo off
rem Queues a fresh set of portraits for the whole Taipan Trader cast on http://taipantrader.ledger: fully dressed,
rem family-friendly, each painted from the prompt on that character's Cast & Voices card (so the sixteen men are
rem painted as men). 3 per character, filed to Media Library > Personas with the "portrait" role, tagged
rem "fresh-portrait". They join the pictures already there; nothing is replaced or deleted.
rem Run on BIGBOX; the Taipan Trader Admin trusts it without a password.
rem Optional: Queue_Persona_Portraits.bat [server] [count] [only] [--dry]
rem   only = one character key (e.g. bosun), or men, women, core, officers, wardens, legends
rem   e.g.  Queue_Persona_Portraits.bat http://taipantrader.ledger 2 men
rem         Queue_Persona_Portraits.bat --dry          (prints the prompts, queues nothing)
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_persona_portraits.py %*
echo.
pause
