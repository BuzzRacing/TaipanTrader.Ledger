#!/usr/bin/env bash
# Runs ON MEDIABOX. Stops the downloaders for the trip and keeps them stopped across reboots.
# Their restart policies are saved to ~/travel/containers.txt; Remove_Travel_Copy.bat puts them back.
# Jellyfin, PiKaraoke and the rest are left alone.
set -uo pipefail
mkdir -p "$HOME/travel"
SAVED="$HOME/travel/containers.txt"
for c in qbittorrent sonarr radarr prowlarr lazylibrarian; do
  policy="$(docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' "$c" 2>/dev/null)" || { echo "$c: not found, skipped"; continue; }
  grep -q "^$c " "$SAVED" 2>/dev/null || echo "$c $policy" >> "$SAVED"
  docker update --restart=no "$c" >/dev/null && docker stop "$c" >/dev/null && echo "$c: stopped (was restart=$policy)"
done
echo "PAUSE_OK"
