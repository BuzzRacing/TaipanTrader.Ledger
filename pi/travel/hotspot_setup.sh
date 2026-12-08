#!/usr/bin/env bash
# Runs ON MEDIABOX (interactive, over ssh -t). Sets the Wi-Fi country to NZ (the trip is to New Zealand) and installs the backup hotspot:
# two minutes after boot, if neither the cable nor any Wi-Fi is connected, mediabox starts its own network
# "Mediabox-Setup". Join it and the games are at http://10.42.0.1:8765 and :8766 (no internet), and you can
# add a Wi-Fi network over SSH: ssh madlively@10.42.0.1 then bash ~/travel/wifi_add.sh
set -uo pipefail
HOTSPOT="Mediabox-Setup"

echo "Setting the Wi-Fi country to NZ (New Zealand)..."
sudo -n raspi-config nonint do_wifi_country NZ && echo "Wi-Fi country: NZ"

if nmcli -t -f NAME con show | grep -Fxq "$HOTSPOT"; then
  read -r -p "The backup hotspot already exists. Change its password? [y/N] " A
  [[ "$A" =~ ^[Yy] ]] || SKIP_PW=1
fi
if [ -z "${SKIP_PW:-}" ]; then
  while :; do
    read -r -s -p "Choose a password for the \"$HOTSPOT\" hotspot (8+ characters): " P1; echo
    read -r -s -p "Type it again: " P2; echo
    [ "$P1" = "$P2" ] && [ ${#P1} -ge 8 ] && break
    echo "They did not match, or it was shorter than 8 characters. Try again."
  done
  sudo -n nmcli con delete "$HOTSPOT" >/dev/null 2>&1
  sudo -n nmcli con add type wifi ifname wlan0 con-name "$HOTSPOT" ssid "$HOTSPOT" autoconnect no \
    802-11-wireless.mode ap 802-11-wireless.band bg ipv4.method shared \
    wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$P1" >/dev/null || { echo "FAILED to create the hotspot."; exit 1; }
  unset P1 P2
  echo "Hotspot \"$HOTSPOT\" saved (off until needed)."
fi

sudo -n tee /usr/local/bin/travel-hotspot-check >/dev/null <<'EOF'
#!/usr/bin/env bash
# Starts the Mediabox-Setup hotspot if, two minutes after boot, no cable or Wi-Fi network is connected.
sleep 120
if nmcli -t -f TYPE,STATE dev | grep -Eq '^(ethernet|wifi):connected$'; then
  echo "travel-hotspot: a network is connected; hotspot not needed"
  exit 0
fi
echo "travel-hotspot: no network after 2 minutes; starting Mediabox-Setup"
nmcli con up Mediabox-Setup
EOF
sudo -n chmod 755 /usr/local/bin/travel-hotspot-check

sudo -n tee /etc/systemd/system/travel-hotspot.service >/dev/null <<'EOF'
[Unit]
Description=Backup Wi-Fi hotspot when no network is connected (travel)
After=NetworkManager.service
Wants=NetworkManager.service

[Service]
Type=oneshot
ExecStart=/usr/local/bin/travel-hotspot-check

[Install]
WantedBy=multi-user.target
EOF
sudo -n systemctl daemon-reload && sudo -n systemctl enable travel-hotspot.service >/dev/null 2>&1 \
  && echo "Backup hotspot armed: it starts 2 minutes after boot if nothing else is connected." \
  && echo "HOTSPOT_OK"
