"""Read-only admission checks shared by the proxy and payment oneshot."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import stat


OPEN = b"mladis-writers-open-v1\n"


def admitted(path, owner):
    """Only an exact, independently owned positive grant can admit work."""
    try:
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as grant:
            info = os.fstat(grant.fileno())
            return (stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                    and info.st_uid == owner and stat.S_IMODE(info.st_mode) == 0o644
                    and grant.read(len(OPEN) + 1) == OPEN)
    except OSError:
        return False


def serve(path, owner, port):
    class AdmissionProbe(BaseHTTPRequestHandler):
        def do_GET(self):
            allow = self.path == "/admission" and admitted(path, owner)
            self.send_response(204 if allow else 503)
            self.send_header("Cache-Control", "no-store")
            if not allow:
                self.send_header("Retry-After", "120")
                self.send_header("X-MLADIS-Writer-Admission", "closed")
            self.end_headers()

        def log_message(self, *_args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", port), AdmissionProbe) as server:
        server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grant", type=Path)
    parser.add_argument("owner", type=int)
    parser.add_argument("--probe-port", type=int)
    args = parser.parse_args()
    if not args.grant.is_absolute() or args.owner < 0:
        parser.error("an absolute grant path and an explicit owner are required")
    if args.probe_port is None:
        raise SystemExit(0 if admitted(args.grant, args.owner) else 1)
    serve(args.grant, args.owner, args.probe_port)
