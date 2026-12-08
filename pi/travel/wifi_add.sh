#!/usr/bin/env bash
# Runs ON MEDIABOX (interactive, over ssh -t). Saves a Wi-Fi network so mediabox joins it by itself at boot.
# The password is typed here, on the Pi's prompt; it is not echoed or written to any report.
# If the network is in range now it connects straight away; if the backup hotspot is up, it is taken down
# first and brought back if the new network does not connect.
set -uo pipefail
HOTSPOT="Mediabox-Setup"

read -r -p "Wi-Fi network name (exactly as it appears on a phone): " SSID
[ -n "$SSID" ] || { echo "No name given; nothing saved."; exit 1; }
read -r -s -p "Wi-Fi password (leave empty for an open network): " PW; echo
if [ -n "$PW" ] && [ ${#PW} -lt 8 ]; then echo "A WPA password is at least 8 characters; nothing saved."; exit 1; fi

CON="travel-$SSID"
sudo -n nmcli con delete "$CON" >/dev/null 2>&1
if [ -n "$PW" ]; then
  sudo -n nmcli con add type wifi ifname wlan0 con-name "$CON" ssid "$SSID" \
    wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$PW" \
    connection.autoconnect yes connection.autoconnect-priority 10 >/dev/null
else
  sudo -n nmcli con add type wifi ifname wlan0 con-name "$CON" ssid "$SSID" \
    connection.autoconnect yes connection.autoconnect-priority 10 >/dev/null
fi
[ $? -eq 0 ] || { echo "FAILED to save \"$SSID\"."; exit 1; }
unset PW
echo "Saved \"$SSID\". mediabox joins it by itself whenever it is in range."

sudo -n nmcli dev wifi rescan >/dev/null 2>&1; sleep 4
if ! nmcli -t -f SSID dev wifi list 2>/dev/null | grep -Fxq "$SSID"; then
  echo "\"$SSID\" is not in range right now; that is fine if you are not there yet."
  echo "WIFI_SAVED"; exit 0
fi

HOT_WAS_UP=0
nmcli -t -f NAME con show --active | grep -Fxq "$HOTSPOT" && HOT_WAS_UP=1
[ $HOT_WAS_UP -eq 1 ] && { echo "Taking the backup hotspot down to join \"$SSID\"..."; sudo -n nmcli con down "$HOTSPOT" >/dev/null 2>&1; sleep 3; }
if sudo -n nmcli --wait 40 con up "$CON" >/dev/null 2>&1; then
  IP="$(nmcli -g IP4.ADDRESS dev show wlan0 | head -1)"
  echo "Connected to \"$SSID\" (mediabox is ${IP%/*} there). Play at http://mediabox.local:8765 and :8766"
  echo "WIFI_CONNECTED"
else
  echo "Could NOT connect to \"$SSID\". Check the password and run this again."
  [ $HOT_WAS_UP -eq 1 ] && { sudo -n nmcli con up "$HOTSPOT" >/dev/null 2>&1; echo "The backup hotspot is back up."; }
  exit 1
fi
