"""The game server's keeper of the Manual's practice process (practice.py): start it, restart it if it stops,
and stop it with the game. A lesson that cannot reach it says practice is unavailable; the game carries on.

Port: SEATRADER_PRACTICE_PORT if set, else a free one asked of the system at each start. Never a fixed guess:
the Pi runs other programs on the ports next to the game's (27 Nov 2026: the port after the game's was taken,
and lesson requests went to the program that had it).
"""
import os
import socket
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
FIRST_WAIT, LONGEST_WAIT = 1, 60     # seconds between restarts, doubling while it keeps failing
STEADY = 60                          # a run at least this long starts the waits over


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return str(s.getsockname()[1])


class Runner:
    def __init__(self, log, script=os.path.join(ROOT, "practice.py")):
        """log(level, category, message) is journal.log."""
        self.fixed = os.environ.get("SEATRADER_PRACTICE_PORT")
        self.port = None
        self.log, self.script = log, script
        self.proc = None
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._keep, daemon=True)
        self._thread.start()

    def _spawn(self):
        with self._lock:
            if self._stop.is_set():
                return None
            self.port = self.fixed or free_port()
            os.environ["SEATRADER_PRACTICE_PORT"] = self.port      # where manual_feed.practice asks
            # Its input stays open as long as we live; it leaves when that closes, however we ended.
            self.proc = subprocess.Popen([sys.executable, self.script], cwd=ROOT, stdin=subprocess.PIPE,
                                         env=dict(os.environ, SEATRADER_PRACTICE_PARENT="1"))
            return self.proc

    def _keep(self):
        wait = FIRST_WAIT
        while not self._stop.is_set():
            began = time.monotonic()
            try:
                proc = self._spawn()
                if proc is None:
                    return
                self.log("INFO", "practice", "Practice process started on port {}".format(self.port))
                code = proc.wait()
                if self._stop.is_set():
                    return
                if time.monotonic() - began >= STEADY:
                    wait = FIRST_WAIT
                self.log("WARN", "practice", "Practice process stopped (exit {}); restarting in {} s".format(code, wait))
            except OSError as e:
                self.log("ERROR", "practice", "Practice process could not start: {}; trying again in {} s".format(e, wait))
            self._stop.wait(wait)
            wait = min(LONGEST_WAIT, wait * 2)

    def stop(self):
        self._stop.set()
        with self._lock:
            proc = self.proc
        if proc is None:
            return
        try:
            proc.stdin.close()
            proc.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            self.log("WARN", "practice", "Practice process did not leave when asked; ending it")
            proc.kill()
        if self._thread:
            self._thread.join(timeout=5)
