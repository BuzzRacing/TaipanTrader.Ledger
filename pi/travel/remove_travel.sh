#!/usr/bin/env bash
# Runs ON MEDIABOX from Remove_Travel_Copy.bat. Deletes the disposable travel copy and undoes the trip setup:
#   the two game services and folders, the travel Wi-Fi networks and backup hotspot, and puts the paused
#   downloaders back on their old restart policies. Refuses unless ~/travel/TRAVEL_COPY exists.
set -uo pipefail
T="$HOME/travel"
[ -f "$T/TRAVEL_COPY" ] || [ -f "$T/COPY_IN_PROGRESS" ] || { echo "REFUSED: no travel copy marker on this Pi; nothing deleted."; exit 1; }
# Removing the travel Wi-Fi would cut this very connection if the cable is out.
nmcli -t -f DEVICE,STATE dev | grep -q '^eth0:connected$' || { echo "REFUSED: plug mediabox's network cable in first; nothing deleted."; exit 1; }

echo "== Game services"
for svc in seatrader atomicledger; do
  sudo -n systemctl disable --now "$svc.service" 2>/dev/null && echo "$svc stopped"
  sudo -n rm -f "/etc/systemd/system/$svc.service"
done
sudo -n systemctl daemon-reload

echo "== Game folders"
for g in SeaTrader AtomicLedger; do
  if [ -d "/home/madlively/$g" ]; then rm -rf "/home/madlively/$g" && echo "deleted /home/madlively/$g"; fi
done

echo "== Downloaders"
if [ -f "$T/containers.txt" ]; then
  while read -r c policy; do
    [ -n "$c" ] || continue
    docker update --restart="$policy" "$c" >/dev/null && docker start "$c" >/dev/null && echo "$c: started (restart=$policy)"
  done < "$T/containers.txt"
else
  echo "none were paused"
fi

echo "== Travel Wi-Fi"
sudo -n systemctl disable travel-hotspot.service >/dev/null 2>&1
sudo -n rm -f /etc/systemd/system/travel-hotspot.service /usr/local/bin/travel-hotspot-check
sudo -n systemctl daemon-reload
nmcli -t -f NAME con show | grep -E '^(travel-|Mediabox-Setup$)' | while read -r con; do
  sudo -n nmcli con delete "$con" >/dev/null && echo "removed Wi-Fi network: $con"
done

rm -rf "$T"
echo "REMOVE_OK"
