@echo off
rem Pulls Crimson Ledger's (D:\SeaTrader) gameplay balance into Taipan Trader: cargo, ranks, ports,
rem ships, weather regions and every rule in rules.* (economy, bank, events, fleet, customs, tiers...).
rem Taipan Trader's own brand, theme, graphics, cast, voice, port pictures and family-rating lock are
rem never touched -- see tools\sync_gameplay_from_crimson_ledger.py for exactly what moves and what doesn't.
setlocal
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
echo Checking what would change...
%PY% tools\sync_gameplay_from_crimson_ledger.py
echo.
set /p GO="Apply this? (y/N) "
if /i not "%GO%"=="y" (
  echo Not applied.
  pause
  exit /b 0
)
%PY% tools\sync_gameplay_from_crimson_ledger.py --apply
if errorlevel 1 (
  echo.
  echo The sync did not apply -- see the error above.
  pause
  exit /b 1
)
%PY% tests\taipan_clean_test.py
if errorlevel 1 (
  echo.
  echo The synced settings broke Taipan Trader's own rules. Ask Claude to look into it.
  pause
  exit /b 1
)
echo.
echo Synced and checked. Restart the server for it to take effect.
pause
endlocal
