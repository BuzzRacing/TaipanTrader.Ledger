"""Preview local Market lesson assets against the LAN Manual and disposable practice API."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gallery", required=True)
    parser.add_argument("--port", type=int, default=18885)
    args = parser.parse_args()

    class Handler(BaseHTTPRequestHandler):
        def relay(self, data=None):
            request = Request(args.gallery.rstrip("/") + self.path, data=data,
                              headers={"Content-Type": "application/json"} if data else {})
            with urlopen(request, timeout=20) as response:
                body, mime = response.read(), response.headers.get("Content-Type", "application/octet-stream")
            return body, mime

        def send(self, body, mime):
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path in ("/lesson.js", "/lesson.css", "/manual.js", "/assets/manual/lesson.json"):
                return self.send((ROOT / "web" / path[1:]).read_bytes(),
                                 "application/json" if path.endswith('.json') else "text/javascript" if path.endswith(".js") else "text/css")
            try:
                self.send(*self.relay())
            except Exception as error:
                print("Lesson preview GET failed:", path, error, flush=True)
                self.send_error(502)

        def do_POST(self):
            if self.path != "/api/manual/practice":
                self.send_error(405)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if size > 4096:
                    self.send_error(413)
                    return
                self.send(*self.relay(self.rfile.read(size)))
            except Exception as error:
                print("Lesson preview practice failed:", error, flush=True)
                self.send_error(502)

    print(f"Lesson preview: http://127.0.0.1:{args.port}/manual/purse", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
