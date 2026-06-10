#!/usr/bin/env python3
"""
Departure board server.

Usage:
    REJSEPLANEN_API_KEY=<your_key> python3 server.py

Or create a .env file in this directory:
    REJSEPLANEN_API_KEY=<your_key>
"""

import http.server
import json
import os
import urllib.request
import urllib.parse
from pathlib import Path

PORT = 8765
STATION_ID = "8600626"   # Kobenhavn H
HERE = Path(__file__).parent


def load_api_key():
    key = os.environ.get("REJSEPLANEN_API_KEY", "")
    if not key:
        env_file = HERE / ".env"
        if env_file.exists():
            for line in env_file.read_text().splitlines():
                line = line.strip()
                if line.startswith("REJSEPLANEN_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    return key


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # quiet log

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self.serve_file()
        elif self.path.startswith("/api/departures"):
            self.proxy_departures()
        else:
            self.send_error(404)

    def serve_file(self):
        html = (HERE / "index.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def proxy_departures(self):
        api_key = load_api_key()
        if not api_key:
            self.send_json({"error": "Ingen API-nøgle sat. Sæt REJSEPLANEN_API_KEY som miljøvariabel."}, 500)
            return

        params = urllib.parse.urlencode({
            "accessId": api_key,
            "id": STATION_ID,
            "maxJourneys": 40,
            "useTrain": 1,
            "useBus": 0,
            "useMetro": 0,
            "format": "json",
            "duration": 120,
        })
        url = f"https://www.rejseplanen.dk/api/departureBoard?{params}"

        try:
            req = urllib.request.Request(url, headers={"User-Agent": "tog-app/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = resp.read()
            self.send_json_raw(data)
        except urllib.error.HTTPError as e:
            self.send_json({"error": f"Rejseplanen fejl: HTTP {e.code}"}, e.code)
        except Exception as e:
            self.send_json({"error": str(e)}, 502)

    def send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_json_raw(body, status)

    def send_json_raw(self, body, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    api_key = load_api_key()
    if not api_key:
        print("ADVARSEL: Ingen API-nøgle fundet.")
        print("  Sæt REJSEPLANEN_API_KEY som miljøvariabel, eller opret en .env fil.")
        print()

    print(f"Server kører på http://localhost:{PORT}")
    print("Tryk Ctrl+C for at stoppe.")
    http.server.HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
