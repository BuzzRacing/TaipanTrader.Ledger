@echo off
rem Puts Taipan Trader on the public internet over Tailscale Funnel, the same way Mad Radio is,
rem but from the mad-pihole node itself (so it does not depend on mediabox being on).
rem   Pi_Public_Link.bat        turns the public link on
rem   Pi_Public_Link.bat off    turns it off again
rem Refuses to turn it on until the Admin password is set (run Pi_Admin_Password.bat first).
rem Does not touch Mad Radio's Funnel, Caddy, Pi-hole or the game. Report: pi\public_link_report.txt
setlocal
cd /d "%~dp0"
set "PI=madlively@192.168.1.69"
set "LOG=%~dp0pi\public_link_report.txt"
if not exist "%~dp0pi" mkdir "%~dp0pi"
echo Taipan Trader public link  %DATE% %TIME%> "%LOG%"

if /i "%~1"=="off" (
  ssh -o BatchMode=yes %PI% "sudo -n tailscale funnel --https=443 off; tailscale funnel status 2>&1" >> "%LOG%" 2>&1
  echo Public link turned off. Taipan Trader still works over Tailscale at http://mad-pihole:8775
  goto end
)

set "PW="
ssh -o BatchMode=yes -o ConnectTimeout=10 %PI% "cd /home/madlively/TaipanTrader && python3 -c 'import config; print(config.has_password())'" > "%TEMP%\tt_pub_pw.txt" 2>> "%LOG%"
set /p PW=<"%TEMP%\tt_pub_pw.txt"
if /i not "%PW%"=="True" (
  echo Not turned on: the Admin password is not set, and this link is open to the whole internet.
  echo Run Pi_Admin_Password.bat first, then run this again.
  goto end
)

echo Turning on the public link...
ssh -o BatchMode=yes %PI% "sudo -n tailscale funnel --bg http://127.0.0.1:8775" >> "%LOG%" 2>&1
set "DNS="
ssh -o BatchMode=yes %PI% "tailscale status --json | python3 -c \"import sys,json; print(json.load(sys.stdin)['Self']['DNSName'].rstrip('.'))\"" > "%TEMP%\tt_pub_dns.txt" 2>> "%LOG%"
set /p DNS=<"%TEMP%\tt_pub_dns.txt"
ssh -o BatchMode=yes %PI% "tailscale funnel status 2>&1" >> "%LOG%" 2>&1
if not defined DNS (echo Could not read the Pi's Tailscale name. See %LOG% & goto end)
set "CODE="
ssh -o BatchMode=yes %PI% "curl -s -m 10 -o /dev/null -w '%%{http_code}' https://%DNS%/api/info" > "%TEMP%\tt_pub_code.txt" 2>> "%LOG%"
set /p CODE=<"%TEMP%\tt_pub_code.txt"
echo Public check said: %CODE%>> "%LOG%"
echo.
if "%CODE%"=="200" (echo Taipan Trader is public at:) else (echo Link set, but the check said "%CODE%". It can take a minute for the certificate. Try again, or see %LOG%. Address:)
echo     https://%DNS%
echo Turn it off any time with:  Pi_Public_Link.bat off

:end
echo.
echo Report: %LOG%
echo.
pause
endlocal
