"""Pulls Crimson Ledger's (D:\\SeaTrader) gameplay balance into Taipan Trader: cargo (goods), ranks,
ports, ships, regions (weather) and every rule in rules.* (economy, bank, events, fleet, customs,
tiers, jail, pirates...), plus the difficulty presets. Added 29 Nov 2026 because Taipan Trader's own
numbers had drifted a long way from Crimson Ledger's (its top rank was $5B against Crimson Ledger's
freshly-calibrated $700M) and needed a repeatable way to catch back up, not a one-off hand edit.

What this leaves alone, on purpose -- Taipan Trader's own identity, never Crimson Ledger's:
brand, theme, graphics, characters, voice, port_faces, content (the family-rating lock), language,
journal, and the ship/escort/cargo name pools (including the nsfw ones Taipan Trader never uses).

Crimson Ledger's settings are read by running ITS OWN config.py in a separate process (not imported
here), so this never risks the two same-named config.py modules colliding with each other's sibling
imports (cast.py, port_faces.py, ...).

Run from the Taipan Trader folder:  python tools/sync_gameplay_from_crimson_ledger.py [--apply]
Without --apply it only reports what would change; --apply writes it (config.save() keeps a dated
backup of what was there before, same as every other settings change in this game).
"""
import copy
import json
import os
import subprocess
import sys

TAIPAN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRIMSON_ROOT = os.path.join(os.path.dirname(TAIPAN_ROOT), "SeaTrader")
sys.path.insert(0, TAIPAN_ROOT)
import config  # noqa: E402 -- Taipan Trader's own config.py; never Crimson Ledger's

GAMEPLAY_KEYS = ("ranks", "rules", "goods", "regions", "ports", "ships", "difficulty")


def crimson_settings():
    """Crimson Ledger's fully-resolved settings (defaults layered with its own saved overrides),
    read by running its own config.py as a separate Python process."""
    if not os.path.isdir(CRIMSON_ROOT):
        raise SystemExit("Crimson Ledger not found at {}".format(CRIMSON_ROOT))
    code = "import config, json, sys; json.dump(config.load(), sys.stdout)"
    out = subprocess.run([sys.executable, "-c", code], cwd=CRIMSON_ROOT,
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise SystemExit("Could not read Crimson Ledger's settings:\n" + out.stderr)
    return json.loads(out.stdout)


def diff_summary(source, target, key):
    if source.get(key) == target.get(key):
        return None
    if isinstance(source.get(key), dict) and isinstance(target.get(key), dict):
        s, t = source[key], target[key]
        added = sorted(set(s) - set(t))
        removed = sorted(set(t) - set(s))
        changed = sorted(k for k in s if k in t and s[k] != t[k])
        bits = []
        if added:
            bits.append("+{}".format(len(added)))
        if removed:
            bits.append("-{}".format(len(removed)))
        if changed:
            bits.append("~{}".format(len(changed)))
        return ", ".join(bits) if bits else "changed"
    return "changed"


def main():
    apply = "--apply" in sys.argv
    source = crimson_settings()
    target = config.load()

    merged = copy.deepcopy(target)
    print("{} Crimson Ledger -> Taipan Trader gameplay sync {}".format("[APPLY]" if apply else "[DRY RUN]", "=" * 20))
    any_change = False
    for key in GAMEPLAY_KEYS:
        summary = diff_summary(source, target, key)
        if summary:
            any_change = True
            print("  {:10s} {}".format(key, summary))
        merged[key] = copy.deepcopy(source[key])
    if not any_change:
        print("  (already in sync)")
        return

    cfg, errors = config.validate(merged)
    if errors:
        print("\nCrimson Ledger's settings don't validate against Taipan Trader's own rules:")
        for e in errors[:10]:
            print("  -", e)
        raise SystemExit(1)

    if not apply:
        print("\nDry run only -- nothing written. Re-run with --apply to save this.")
        return

    config.save(cfg)
    print("\nSaved. Taipan Trader's brand/theme/graphics/characters/voice/port_faces and family-rating "
          "lock were left untouched.")
    print("A running server needs a restart to pick this up (it only reads settings at startup).")


if __name__ == "__main__":
    main()
