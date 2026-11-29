"""Preview server for the Voyage Chronicle mock-up (design/voyage-chronicle-mockup-v2.html).

Serves this project folder to this PC only, and passes read-only requests under /pi/ to the running game, so the
mock-up shows the chart, badges and pictures chosen in that game's Media Library. Set CHRONICLE_GAME to point at
another game server (default http://crimson.ledger).
"""
import functools
import http.server
import os
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.environ.get("CHRONICLE_GAME", "http://crimson.ledger").rstrip("/")
PORT = 8791
ALLOWED = ("/uploads/", "/media/", "/assets/")


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if not self.path.startswith("/pi/"):
            return super().do_GET()
        rest = self.path[3:]
        if ".." in rest or not (rest == "/api/info" or rest.startswith(ALLOWED)):
            return self.send_error(404)
        headers = {"Range": self.headers["Range"]} if self.headers.get("Range") else {}
        try:
            with urllib.request.urlopen(urllib.request.Request(GAME + rest, headers=headers), timeout=20) as r:
                body, status, head = r.read(), r.status, r.headers
        except urllib.error.HTTPError as e:
            return self.send_error(e.code)
        except OSError as e:
            self.log_error("Could not reach the game at %s: %s", GAME, e)
            return self.send_error(502)
        self.send_response(status)
        for name in ("Content-Type", "Content-Range", "Accept-Ranges"):
            if head.get(name):
                self.send_header(name, head[name])
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except ConnectionError:
            pass                                    # the browser stopped a clip part way


if __name__ == "__main__":
    print("Chronicle mock-up on http://localhost:{}/design/voyage-chronicle-mockup-v2.html (game: {})".format(PORT, GAME))
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Handler, directory=ROOT)).serve_forever()
