#!/usr/bin/env python3
"""Serve Kingdom Day on the local network so a phone can open it.

Vibe-coded by ALR.

Run:  python3 serve.py
Then open the printed address on the phone (same Wi-Fi) and
use Share -> Add to Home Screen for a full-screen app.
"""
import http.server, socket, socketserver, os, sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 8766))
HERE = os.path.dirname(os.path.abspath(__file__))

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=HERE, **kw)
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()
    def log_message(self, *a):  # quiet
        pass

def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()

socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("", PORT), Handler) as httpd:
    print(f"Kingdom Day is live.\n  on this Mac:   http://localhost:{PORT}\n  on your phone: http://{lan_ip()}:{PORT}\nCtrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
