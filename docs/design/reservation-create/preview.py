"""Read-only, loopback-only design review. No Django, database or application runtime."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
FILES = {
    "/": (ROOT / "index.html", "text/html; charset=utf-8"),
    "/index.html": (ROOT / "index.html", "text/html; charset=utf-8"),
    "/review.css": (ROOT / "review.css", "text/css; charset=utf-8"),
    "/icons.js": (ROOT / "icons.js", "application/javascript; charset=utf-8"),
    "/review.js": (ROOT / "review.js", "application/javascript; charset=utf-8"),
    "/airbnb_agent/bookings/static/frontend/modern-dashboard/assets/mladis-connected-intelligence.png": (
        REPO / "airbnb_agent/bookings/static/frontend/modern-dashboard/assets/mladis-connected-intelligence.png",
        "image/png",
    ),
}


class ReviewHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        route = urlsplit(self.path).path
        if route == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        target = FILES.get(route)
        if target is None:
            self.send_error(404)
            return
        file_path, mime = target
        payload = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; img-src 'self'; style-src 'self'; script-src 'self'; connect-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), ReviewHandler)
    print(f"Design review: http://127.0.0.1:{server.server_port}/", flush=True)
    server.serve_forever()
