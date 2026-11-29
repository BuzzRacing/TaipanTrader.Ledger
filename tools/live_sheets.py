"""Puts the live game's Persona Sheets in force for a picture tool run on this computer.

A tool composes prompts with persona_sheet.py. Left alone that uses the sheets shipped in this folder; the cast
cards edited in Admin are saved on the game server. use(server) reads them and puts them in force, so the tool
paints her as her card says. If the game cannot be read, this folder's sheets stay in force and the tool says so.
"""
import json
import os
import sys
import urllib.request

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.append(_ROOT)
import persona_sheet  # noqa: E402


def apply(settings):
    """Put these settings' cast sheets in force; returns the settings checked and filled in. A game that has not
    been updated yet has no sheets saved: checking gives each card the shipped one (and carries over an identity
    edited in its old prompt box)."""
    import cast
    import config
    cfg, problems = config.validate(settings)
    if problems:
        raise ValueError("the game's settings did not pass their checks: " + "; ".join(problems[:3]))
    persona_sheet.apply(cast.sheets(cfg))
    return cfg


def use(server):
    """Read the live game's settings and put its sheets in force. Returns the settings, or None if it could not."""
    try:
        req = urllib.request.Request(server.rstrip("/") + "/api/admin/all", headers={"X-SeaTrader": "admin"})
        with urllib.request.urlopen(req, timeout=20) as r:
            cfg = apply(json.loads(r.read().decode("utf-8"))["config"])
        print("Cast cards from the live game at", server)
        return cfg
    except Exception as e:
        print("Could not read the live game's cast cards ({}); using the sheets in this folder.".format(e))
        return None
