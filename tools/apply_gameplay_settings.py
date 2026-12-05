"""Lays a set of gameplay settings (ranks, rules, goods, regions, ports, ships, difficulty) over this game's own
settings. Push_Gameplay_To_Pi.bat uses it to give the Pi the PC's gameplay numbers, which the PC took from Crimson
Ledger with Sync_Gameplay_Settings.bat. Everything else (look, cast, voice, picture library, family-friendly lock)
stays as this game has it. config.save() keeps a dated backup of the settings it replaces.

    python3 tools/apply_gameplay_settings.py gameplay.json          (--dry only reports)
    python3 tools/apply_gameplay_settings.py --export gameplay.json  (writes this game's gameplay settings)
"""
import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import config  # noqa: E402

GAMEPLAY_KEYS = ("ranks", "rules", "goods", "regions", "ports", "ships", "difficulty")


def main(argv):
    if len(argv) >= 2 and argv[0] == "--export":
        cfg = config.load()
        with open(argv[1], "w", encoding="utf-8") as f:
            json.dump({k: cfg[k] for k in GAMEPLAY_KEYS}, f)
        print("Wrote this game's gameplay settings to", argv[1])
        return 0
    dry = "--dry" in argv
    files = [a for a in argv if not a.startswith("--")]
    if not files:
        print(__doc__)
        return 2
    with open(files[0], encoding="utf-8") as f:
        incoming = json.load(f)
    current = config.load()
    merged = copy.deepcopy(current)
    changed = []
    for key in GAMEPLAY_KEYS:
        if key in incoming and incoming[key] != current.get(key):
            merged[key] = copy.deepcopy(incoming[key])
            changed.append(key)
    if not changed:
        print("Gameplay settings already match. Nothing to do.")
        return 0
    cfg, errors = config.validate(merged)
    if errors:
        print("These settings don't pass this game's checks; nothing was changed:")
        for e in errors[:10]:
            print("  -", e)
        return 1
    print("Changing:", ", ".join(changed))
    if dry:
        print("Dry run only: nothing written.")
        return 0
    config.save(cfg)
    print("Saved (the previous settings are kept in config/backups).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
