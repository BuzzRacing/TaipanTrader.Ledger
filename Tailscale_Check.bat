@echo off
rem Checks that Taipan Trader can be played away from home over Tailscale, and prints the address to use.
rem Tailscale is already on the Pi (mad-pihole); Crimson Ledger and Atomic Ledger are reached the same way.
rem Read-only: changes nothing on the Pi. Nothing is exposed to the public internet (no Funnel, no router ports);
rem only devices signed in to your own Tailscale account can reach it. Report: pi\tailscale_report.txt
setlocal
cd /d "%~dp0"
set "PI=madlively@192.168.1.69"
set "LOG=%~dp0pi\tailscale_report.txt"
if not exist "%~dp0pi" mkdir "%~dp0pi"
echo Taipan Trader - Tailscale check  %DATE% %TIME%> "%LOG%"

set "TSIP="
ssh -o BatchMode=yes -o ConnectTimeout=10 %PI% "tailscale ip -4 2>/dev/null | head -n 1" > "%TEMP%\tt_ts_ip.txt" 2>> "%LOG%"
set /p TSIP=<"%TEMP%\tt_ts_ip.txt"
if not defined TSIP (
  echo The Pi could not be reached, or it is not signed in to Tailscale. See pi\tailscale_report.txt
  goto end
)
set "OVERTS="
ssh -o BatchMode=yes %PI% "curl -s -m 5 -o /dev/null -w '%%{http_code}' http://%TSIP%:8775/api/info" > "%TEMP%\tt_ts_over.txt" 2>> "%LOG%"
set /p OVERTS=<"%TEMP%\tt_ts_over.txt"
set "PW="
ssh -o BatchMode=yes %PI% "cd /home/madlively/TaipanTrader && python3 -c 'import config; print(config.has_password())'" > "%TEMP%\tt_ts_pw.txt" 2>> "%LOG%"
set /p PW=<"%TEMP%\tt_ts_pw.txt"
ssh -o BatchMode=yes %PI% "tailscale status 2>&1" >> "%LOG%" 2>&1
echo Tailscale address: %TSIP%  game: %OVERTS%  admin password: %PW%>> "%LOG%"

echo.
if "%OVERTS%"=="200" (echo Taipan Trader over Tailscale: answering.) else (echo Taipan Trader over Tailscale: NOT answering, it said "%OVERTS%".)
if /i "%PW%"=="True" (echo Admin password: set.) else (echo Admin password: NOT set, so Admin only opens on BIGBOX. Run Pi_Admin_Password.bat to use it away from home.)
echo.
echo Away from home, on a phone or laptop with the Tailscale app signed in to your account, play at:
echo     http://%TSIP%:8775
echo     http://mad-pihole:8775     (the same, if MagicDNS is on in your Tailscale admin console)
echo taipantrader.ledger only works inside the house.

:end
echo.
echo Report: %LOG%
echo.
pause
endlocal
