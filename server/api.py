#!/usr/bin/env python3
"""StepMat 9 results API (Python 3 standard library only, no pip install).

  GET  /api/sessions        -> all saved sessions, newest first (max 2000)
  PUT  /api/sessions/<id>   -> save one session (JSON object)
  GET  /api/health          -> "ok"

Data is kept in SQLite at $ADER_DB (default /var/lib/ader/results.db).
Listens on 127.0.0.1:$ADER_PORT (default 8099); nginx forwards /ader/api/ here.
"""
import json, os, re, sqlite3, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = os.environ.get("ADER_DB", "/var/lib/ader/results.db")
PORT = int(os.environ.get("ADER_PORT", "8099"))
MAX_BODY = 64 * 1024
ID_RE = re.compile(r"^[A-Za-z0-9._\-]{1,100}$")
lock = threading.Lock()

os.makedirs(os.path.dirname(DB), exist_ok=True)
conn = sqlite3.connect(DB, check_same_thread=False)
conn.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, start_iso TEXT, data TEXT NOT NULL, saved_at TEXT DEFAULT CURRENT_TIMESTAMP)")
conn.commit()


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        b = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _path(self):
        return self.path.split("?", 1)[0].rstrip("/")

    def do_GET(self):
        p = self._path()
        if p == "/api/health":
            return self._send(200, "ok", "text/plain")
        if p == "/api/sessions":
            with lock:
                rows = conn.execute("SELECT data FROM sessions ORDER BY start_iso DESC LIMIT 2000").fetchall()
            return self._send(200, "[" + ",".join(r[0] for r in rows) + "]")
        self._send(404, '{"error":"not found"}')

    def do_PUT(self):
        p = self._path()
        if not p.startswith("/api/sessions/"):
            return self._send(404, '{"error":"not found"}')
        sid = p[len("/api/sessions/"):]
        try:
            from urllib.parse import unquote
            sid = unquote(sid)
        except Exception:
            pass
        if not ID_RE.match(sid):
            return self._send(400, '{"error":"bad id"}')
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_BODY:
            return self._send(413, '{"error":"bad size"}')
        try:
            o = json.loads(self.rfile.read(n).decode("utf-8"))
            assert isinstance(o, dict)
        except Exception:
            return self._send(400, '{"error":"bad json"}')
        o["id"] = o.get("id", sid)
        data = json.dumps(o, ensure_ascii=False)
        with lock:
            conn.execute("INSERT OR REPLACE INTO sessions (id, start_iso, data) VALUES (?,?,?)", (sid, str(o.get("startISO", "")), data))
            conn.commit()
        self._send(200, '{"ok":true}')

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    print(f"StepMat 9 API on 127.0.0.1:{PORT}, db {DB}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
