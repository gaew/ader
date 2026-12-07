#!/usr/bin/env python3
"""StepMat 9 results API (Python 3 standard library only, no pip install).

  GET  /api/sessions?name=X -> sessions of that one trainee (exact name, spaces/case ignored)
  GET  /api/sessions        -> all sessions, newest first (max 5000) - admin only (X-Admin-Token)
  PUT  /api/sessions/<id>   -> save one session (JSON object)
  GET  /api/admin/status    -> {"set": true/false}  (is an admin password set?)
  POST /api/admin/setup     -> {"password"} first time only, returns {"token"}
  POST /api/admin/login     -> {"password"} returns {"token"} (valid 12 hours)
  GET  /api/backup          -> every session (no limit), oldest first - admin only
  GET  /api/health          -> "ok"

Admin password hash: $ADER_ADMIN (default /var/lib/ader/admin.json).
To reset a forgotten password: sudo rm /var/lib/ader/admin.json  (then set a new one on the web page).

Data is kept in SQLite at $ADER_DB (default /var/lib/ader/results.db).
Listens on 127.0.0.1:$ADER_PORT (default 8099); nginx forwards /ader/api/ here.
"""
import hashlib, hmac, json, os, re, secrets, sqlite3, threading, time
from urllib.parse import parse_qs, unquote
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = os.environ.get("ADER_DB", "/var/lib/ader/results.db")
PORT = int(os.environ.get("ADER_PORT", "8099"))
ADMIN = os.environ.get("ADER_ADMIN", os.path.join(os.path.dirname(DB), "admin.json"))
TOKEN_TTL = 12 * 3600
tokens = {}  # token -> expiry time
MAX_BODY = 64 * 1024
ID_RE = re.compile(r"^[A-Za-z0-9._\-]{1,100}$")
lock = threading.Lock()

os.makedirs(os.path.dirname(DB), exist_ok=True)
conn = sqlite3.connect(DB, check_same_thread=False)
conn.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, start_iso TEXT, data TEXT NOT NULL, saved_at TEXT DEFAULT CURRENT_TIMESTAMP)")
conn.commit()


def norm(name):
    return " ".join(str(name or "").split()).lower()


def pw_hash(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), bytes.fromhex(salt), 200000).hex()


def admin_rec():
    try:
        with open(ADMIN) as f:
            return json.load(f)
    except Exception:
        return None


def new_token():
    t = secrets.token_urlsafe(32)
    now = time.time()
    for k in [k for k, v in tokens.items() if v < now]:
        tokens.pop(k, None)
    tokens[t] = now + TOKEN_TTL
    return json.dumps({"token": t})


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

    def _is_admin(self):
        t = self.headers.get("X-Admin-Token") or ""
        return bool(t) and tokens.get(t, 0) > time.time()

    def _json_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_BODY:
            return None
        try:
            o = json.loads(self.rfile.read(n).decode("utf-8"))
            return o if isinstance(o, dict) else None
        except Exception:
            return None

    def do_GET(self):
        p = self._path()
        if p == "/api/health":
            return self._send(200, "ok", "text/plain")
        if p == "/api/backup":
            if not self._is_admin():
                return self._send(403, '{"error":"admin only"}')
            with lock:
                rows = conn.execute("SELECT data FROM sessions ORDER BY start_iso ASC").fetchall()
            return self._send(200, "[" + ",".join(r[0] for r in rows) + "]")
        if p == "/api/admin/status":
            return self._send(200, json.dumps({"set": admin_rec() is not None}))
        if p == "/api/sessions":
            q = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
            if "name" in q:
                want = norm(q["name"][0])
                if not want:
                    return self._send(200, "[]")
                with lock:
                    rows = conn.execute("SELECT data FROM sessions ORDER BY start_iso DESC").fetchall()
                out = [r[0] for r in rows if norm(json.loads(r[0]).get("trainee")) == want][:2000]
                return self._send(200, "[" + ",".join(out) + "]")
            if not self._is_admin():
                return self._send(403, '{"error":"admin only"}')
            with lock:
                rows = conn.execute("SELECT data FROM sessions ORDER BY start_iso DESC LIMIT 5000").fetchall()
            return self._send(200, "[" + ",".join(r[0] for r in rows) + "]")
        self._send(404, '{"error":"not found"}')

    def do_POST(self):
        p = self._path()
        if p not in ("/api/admin/setup", "/api/admin/login"):
            return self._send(404, '{"error":"not found"}')
        o = self._json_body() or {}
        pw = str(o.get("password") or "")
        with lock:
            rec = admin_rec()
            if p == "/api/admin/setup":
                if rec is not None:
                    return self._send(409, '{"error":"already set"}')
                if len(pw) < 4:
                    return self._send(400, '{"error":"too short"}')
                salt = secrets.token_hex(16)
                fd = os.open(ADMIN, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w") as f:
                    json.dump({"salt": salt, "hash": pw_hash(pw, salt)}, f)
                return self._send(200, new_token())
        if rec is None:
            return self._send(409, '{"error":"not set"}')
        if hmac.compare_digest(pw_hash(pw, rec["salt"]), rec["hash"]):
            return self._send(200, new_token())
        time.sleep(1)
        self._send(401, '{"error":"wrong password"}')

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
