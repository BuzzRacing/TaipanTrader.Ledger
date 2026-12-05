"""The Signal Tower's count of devices showing each shared screen (server.Hub.screen_seen / screen_counts)."""
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import server       # noqa: E402


def hub():
    h = server.Hub.__new__(server.Hub)
    h.cond = threading.Condition(threading.RLock())
    h.screens = {}
    return h


def test_a_stream_counts_until_it_closes_and_goes_quiet():
    h = hub()
    h.screen_seen("/board", "10.0.0.2", 1)
    h.screen_seen("/board", "10.0.0.2", 1)       # two tabs on one device are one device
    h.screen_seen("/board", "10.0.0.3", 1)
    later = time.time() + 3600
    assert h.screen_counts(later) == {"/board": 2, "/table": 0, "/dashboard": 0}
    for address in ("10.0.0.2", "10.0.0.2", "10.0.0.3"):
        h.screen_seen("/board", address, -1)
    assert h.screen_counts()["/board"] == 2      # just closed: still counted for a moment
    assert h.screen_counts(later)["/board"] == 0


def test_a_polling_screen_lapses():
    h = hub()
    h.screen_seen("/table", "10.0.0.2")
    assert h.screen_counts()["/table"] == 1
    assert h.screen_counts(time.time() + server.SCREEN_QUIET_SECONDS + 1)["/table"] == 0


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
