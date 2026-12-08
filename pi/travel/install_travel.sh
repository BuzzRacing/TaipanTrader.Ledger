#!/usr/bin/env bash
# Runs ON MEDIABOX after Copy_To_Travel_Pi.bat has copied both games there.
# For each game: checks the save reads, pauses its picture/video queue (the PC farm is at home),
# then installs its service with a join address of http://mediabox.local:PORT.
# Writes ~/travel/TRAVEL_COPY so Remove_Travel_Copy.bat knows these folders are the disposable copy.
set -uo pipefail
SOURCE="${1:-unknown}"
mkdir -p "$HOME/travel"
status=0

for spec in SeaTrader:8765 AtomicLedger:8766; do
  game="${spec%%:*}"; port="${spec##*:}"; dir="$HOME/$game"
  echo; echo "===== $game (port $port) ====="
  if [ ! -f "$dir/server.py" ]; then echo "FAILED: $dir/server.py missing"; status=1; continue; fi

  if ! python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$dir/saves/current.json"; then
    echo "FAILED: $dir/saves/current.json does not read as JSON"; status=1; continue
  fi
  echo "save reads OK"

  python3 - "$dir/config/media_jobs.json" <<'PY'
import json, os, sys
path = sys.argv[1]
if not os.path.exists(path):
    print("no media queue file; nothing to pause"); sys.exit(0)
with open(path, encoding="utf-8") as f:
    jobs = json.load(f)
jobs["paused"] = {"picture": True, "video": True}
tmp = path + ".tmp"
with open(tmp, "w", encoding="utf-8") as f:
    json.dump(jobs, f)
os.replace(tmp, path)
print("picture and video queue paused")
PY

  sed -i 's/\r$//' "$dir/run.sh" "$dir"/pi/*.sh
  if ! (cd "$dir" && bash pi/install.sh "$port" "http://mediabox.local:$port"); then
    echo "FAILED: service install for $game"; status=1; continue
  fi
done

{
  echo "Disposable travel copy of Crimson Ledger and Atomic Ledger."
  echo "Made $(date '+%Y-%m-%d %H:%M') from $SOURCE by Copy_To_Travel_Pi.bat."
  echo "Remove_Travel_Copy.bat deletes ~/SeaTrader and ~/AtomicLedger only while this file exists."
} > "$HOME/travel/TRAVEL_COPY"

[ $status -eq 0 ] && rm -f "$HOME/travel/COPY_IN_PROGRESS" "$HOME"/travel/copied_* && echo "INSTALL_OK"
exit $status
