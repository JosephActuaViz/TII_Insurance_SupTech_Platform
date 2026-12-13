#!/usr/bin/env python3
"""task_manager_server.py — local server that auto-links task-prompt-manager.html to tasks.json.

Author: Joseph Jiang · © 2026 ActuaViz Co., Ltd. All rights reserved.

Usage (double-click open-task-manager.bat, or run from the repo root):
  python task_manager_server.py [--port 8765] [--no-browser]

- Serves the repo folder on http://127.0.0.1:<port>/ (localhost only).
- GET  /api/tasks  → {"mtime": <ms>, "data": <tasks.json>}
- PUT  /api/tasks  → body {"baseMtime": <ms>, "data": {...}}; writes tasks.json atomically.
                     Returns 409 if tasks.json changed on disk since baseMtime (e.g. git pull).
- GET  /api/ping   → {"app": "task-prompt-manager"}  (single-instance check)
Python standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import urllib.request
import webbrowser
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TASKS = ROOT / "tasks.json"
PAGE = "task-prompt-manager.html"
APP_ID = "task-prompt-manager"
LOCK = threading.Lock()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def mtime_ms() -> int:
    return int(TASKS.stat().st_mtime * 1000) if TASKS.exists() else 0


def read_tasks() -> dict:
    if not TASKS.exists():
        return {"version": 1, "tasks": []}
    text = TASKS.read_text(encoding="utf-8-sig").strip()
    data = json.loads(text) if text else {"version": 1, "tasks": []}
    if isinstance(data, list):
        data = {"version": 1, "tasks": data}
    if not isinstance(data.get("tasks"), list):
        raise ValueError("tasks.json has no 'tasks' array")
    return data


def write_tasks(data: dict) -> None:
    data["version"] = data.get("version", 1)
    data["updatedAt"] = data.get("updatedAt") or now_iso()
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    tmp = TASKS.with_name(TASKS.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, TASKS)  # atomic on the same volume


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):  # keep the console quiet except API writes
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _json(self, code: int, obj) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _local_only(self) -> bool:
        # Block cross-site requests from other web pages (only this server's own page may write).
        origin = self.headers.get("Origin")
        host = self.headers.get("Host", "")
        if origin and origin not in (f"http://{host}",):
            self._json(403, {"error": "forbidden origin"})
            return False
        return True

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/ping":
            return self._json(200, {"app": APP_ID})
        if path == "/api/tasks":
            if not self._local_only():
                return
            try:
                with LOCK:
                    return self._json(200, {"mtime": mtime_ms(), "data": read_tasks()})
            except Exception as e:  # malformed JSON etc.
                return self._json(500, {"error": str(e)})
        if path == "/":
            self.send_response(302)
            self.send_header("Location", "/" + PAGE)
            self.end_headers()
            return
        return super().do_GET()

    def do_PUT(self):
        if self.path.split("?", 1)[0] != "/api/tasks":
            return self._json(404, {"error": "not found"})
        if not self._local_only():
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            data = body["data"]
            if not isinstance(data.get("tasks"), list):
                raise ValueError("missing tasks array")
        except Exception as e:
            return self._json(400, {"error": f"bad request: {e}"})
        with LOCK:
            current = mtime_ms()
            base = body.get("baseMtime")
            if base is not None and current and int(base) != current:
                return self._json(409, {"error": "tasks.json changed on disk", "mtime": current})
            write_tasks(data)
            new = mtime_ms()
        print(f"[{datetime.now():%H:%M:%S}] saved tasks.json ({len(data['tasks'])} tasks)")
        return self._json(200, {"mtime": new})


def already_running(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=1) as r:
            return json.load(r).get("app") == APP_ID
    except Exception:
        return False


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    url = f"http://127.0.0.1:{args.port}/{PAGE}"
    if already_running(args.port):
        print(f"Server already running → {url}")
        if not args.no_browser:
            webbrowser.open(url)
        return

    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as e:
        sys.exit(f"ERROR: port {args.port} is in use by another program ({e}). Try --port 8766")

    print(f"Task Prompt Manager → {url}")
    print(f"tasks.json         → {TASKS}")
    print("Keep this window open while using the page. Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
