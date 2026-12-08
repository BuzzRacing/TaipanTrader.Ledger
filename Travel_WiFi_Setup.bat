@echo off
rem Gets mediabox (192.168.1.68) ready to join Wi-Fi away from home. Run it at home, with mediabox on its cable.
rem   Travel_WiFi_Setup.bat          Wi-Fi country to NZ (New Zealand), backup hotspot, then add Wi-Fi networks (your mother's)
rem   Travel_WiFi_Setup.bat add      just add another Wi-Fi network
rem   Travel_WiFi_Setup.bat status   look only: saved networks, what is connected, the hotspot
rem Passwords are typed on the Pi's own prompt in this window: never shown, never written to the report.
rem The backup hotspot "Mediabox-Setup" starts by itself 2 minutes after boot when no cable or Wi-Fi is connected.
rem Report (no passwords): pi\travel\wifi_report.txt
setlocal
cd /d "%~dp0"
set "DST=madlively@192.168.1.68"
set "SSHO=-o ConnectTimeout=10"
set "LOG=%~dp0pi\travel\wifi_report.txt"
set "MODE=%~1"
echo Travel Wi-Fi setup  %DATE% %TIME%  (%MODE%)> "%LOG%"

ssh -n -o BatchMode=yes %SSHO% %DST% "echo READY" > "%TEMP%\tr_w.txt" 2>> "%LOG%"
set "S=" & set /p S=<"%TEMP%\tr_w.txt"
if not "%S%"=="READY" (echo mediabox could not be reached. Nothing was changed. & echo NOT REACHED>> "%LOG%" & goto end)

if /i "%MODE%"=="status" goto status

echo Sending the Wi-Fi helpers to mediabox...
ssh -o BatchMode=yes %SSHO% %DST% "mkdir -p ~/travel && tr -d '\r' > ~/travel/wifi_add.sh" < "%~dp0pi\travel\wifi_add.sh" 2>> "%LOG%"
ssh -o BatchMode=yes %SSHO% %DST% "tr -d '\r' > ~/travel/hotspot_setup.sh" < "%~dp0pi\travel\hotspot_setup.sh" 2>> "%LOG%"

if /i "%MODE%"=="add" goto add

echo.
echo === Wi-Fi country and the backup hotspot ===
ssh -t %SSHO% %DST% "bash ~/travel/hotspot_setup.sh"
if errorlevel 1 (echo hotspot setup reported a problem>> "%LOG%") else (echo hotspot setup ran>> "%LOG%")

:add
echo.
echo === Add a Wi-Fi network ===
ssh -t %SSHO% %DST% "bash ~/travel/wifi_add.sh"
if errorlevel 1 (echo a network was NOT saved>> "%LOG%") else (echo a network was saved>> "%LOG%")
choice /c YN /m "Add another Wi-Fi network"
if not errorlevel 2 goto add

:status
echo.>> "%LOG%"
ssh -n -o BatchMode=yes %SSHO% %DST% "echo '== Wi-Fi country'; sudo -n raspi-config nonint get_wifi_country; echo '== Saved travel networks'; nmcli -t -f NAME,AUTOCONNECT con show | grep -E '^(travel-|Mediabox-Setup)' || echo none; echo '== Connected now'; nmcli -t -f DEVICE,STATE,CONNECTION dev | grep -E '^(eth0|wlan0):'; echo '== Backup hotspot at boot'; systemctl is-enabled travel-hotspot.service 2>/dev/null | sed 's/not-found/not installed/'" >> "%LOG%" 2>&1
type "%LOG%"
echo.
echo At your mother's: plug mediabox in, wait two minutes, then on her Wi-Fi play at
echo     http://mediabox.local:8765   (Crimson Ledger)
echo     http://mediabox.local:8766   (Atomic Ledger)
echo If it does not appear: join the "Mediabox-Setup" Wi-Fi and play at http://10.42.0.1:8765 and :8766,
echo or from a laptop run  ssh madlively@10.42.0.1  then  bash ~/travel/wifi_add.sh  to fix her network.
echo An Ethernet cable into her router also works with no setup at all.

:end
echo.
echo Report: %LOG%
echo.
pause
endlocal
