#!/usr/bin/env python3
"""Statisk filserver för Magiska Rutor (webb/). Kör på 0.0.0.0:8080."""

import http.server
import os

ROT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "webb")
PORT = int(os.environ.get("PORT", "8080"))


class Handlare(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROT, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format, *args):
        pass  # tyst serverlogg


def main() -> None:
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    with http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handlare) as httpd:
        print(f"Magiska Rutor körs på http://0.0.0.0:{PORT}", flush=True)
        httpd.serve_forever()


if __name__ == "__main__":
    main()
