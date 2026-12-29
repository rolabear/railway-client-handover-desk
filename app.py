"""Single-owner, self-hosted client website handover checklist."""
import base64
import hmac
import json
import os
import sqlite3
import time
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

TOKEN = os.environ.get("ADMIN_TOKEN", "")
if len(TOKEN) < 24:
    raise SystemExit("Set ADMIN_TOKEN to a random secret of at least 24 characters.")
DATA = Path(os.environ.get("DATA_DIR", "./data"))
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA / "handover.sqlite3"
ROOT = Path(__file__).resolve().parent
TASKS = [
    "Domain and DNS verified", "HTTPS certificate working", "Mobile layout checked",
    "Forms and notifications tested", "Accessibility essentials checked",
    "Analytics and search console configured if requested", "Backup and restore plan agreed",
    "Account ownership transferred", "Client documentation supplied", "Final approval recorded",
]

def connect():
    conn = sqlite3.connect(DB, timeout=8)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

with closing(connect()) as c:
    c.executescript("""
      PRAGMA journal_mode=WAL;
      CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY, name TEXT NOT NULL, site TEXT NOT NULL, created INTEGER NOT NULL);
      CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        label TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0);
    """)

class Handler(BaseHTTPRequestHandler):
    # No request URLs or authentication details in logs.
    def log_message(self, *args): pass

    def reply(self, code, data, kind="application/json", extra=None):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def authorized(self):
        expected = "Basic " + base64.b64encode(("admin:" + TOKEN).encode()).decode()
        if hmac.compare_digest(self.headers.get("Authorization", "").encode(), expected.encode()):
            return True
        self.reply(401, {"error": "Sign in as admin with ADMIN_TOKEN."}, extra={"WWW-Authenticate": 'Basic realm="Handover desk", charset="UTF-8"'})
        return False

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/health":
            return self.reply(200, {"status": "ok"})
        if not self.authorized(): return
        files = {"/": ("index.html", "text/html; charset=utf-8"),
                 "/app.js": ("app.js", "text/javascript; charset=utf-8"),
                 "/style.css": ("style.css", "text/css; charset=utf-8")}
        if path in files:
            file, typ = files[path]
            return self.reply(200, (ROOT / file).read_bytes(), typ)
        if path in ["/api/projects", "/export.json"]:
            with closing(connect()) as c:
                projects = [dict(p) for p in c.execute("SELECT * FROM projects ORDER BY id DESC")]
                for p in projects:
                    p["tasks"] = [dict(t) for t in c.execute("SELECT id,label,done FROM tasks WHERE project_id=? ORDER BY id", (p["id"],))]
            return self.reply(200, projects, extra={"Content-Disposition": 'attachment; filename="handover.json"'} if path == "/export.json" else None)
        self.reply(404, {"error": "Not found"})

    def do_POST(self):
        if not self.authorized(): return
        # Require a non-simple custom header and JSON. No cross-origin preflights are allowed.
        if self.headers.get("X-Handover-Request") != "1" or self.headers.get_content_type() != "application/json":
            return self.reply(403, {"error": "Invalid request"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 16000: return self.reply(413, {"error": "Request too large"})
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict): raise ValueError()
        except (ValueError, UnicodeError):
            return self.reply(400, {"error": "Invalid JSON"})
        path = urlsplit(self.path).path
        try:
            with closing(connect()) as c, c:
                if path == "/api/projects":
                    name, site = data.get("name", ""), data.get("site", "")
                    if not isinstance(name, str) or not isinstance(site, str): raise ValueError()
                    name, site = name.strip(), site.strip()
                    if not name or len(name)>100 or len(site)>200: raise ValueError()
                    if site:
                        url = urlsplit(site)
                        if url.scheme not in ("https", "http") or not url.hostname or url.username or url.password or url.query or url.fragment: raise ValueError()
                    if c.execute("SELECT COUNT(*) FROM projects").fetchone()[0] >= 500:
                        return self.reply(409, {"error": "Project limit reached"})
                    owner = c.execute("INSERT INTO projects(name,site,created) VALUES (?,?,?)", (name,site,int(time.time()))).lastrowid
                    c.executemany("INSERT INTO tasks(project_id,label) VALUES (?,?)", [(owner,t) for t in TASKS])
                elif path == "/api/toggle":
                    task, done = data.get("id"), data.get("done")
                    if type(task) is not int or task < 1 or type(done) is not bool: raise ValueError()
                    if not c.execute("UPDATE tasks SET done=? WHERE id=?", (int(done),task)).rowcount:
                        return self.reply(404, {"error": "Task missing"})
                elif path == "/api/task":
                    project, label = data.get("project"), data.get("label")
                    if type(project) is not int or not isinstance(label,str) or not label.strip() or len(label)>120: raise ValueError()
                    if not c.execute("SELECT id FROM projects WHERE id=?", (project,)).fetchone(): return self.reply(404, {"error": "Project missing"})
                    if c.execute("SELECT COUNT(*) FROM tasks WHERE project_id=?", (project,)).fetchone()[0]>=80: return self.reply(409, {"error":"Task limit reached"})
                    c.execute("INSERT INTO tasks(project_id,label) VALUES (?,?)", (project,label.strip()))
                elif path == "/api/delete":
                    project = data.get("id")
                    if type(project) is not int or project < 1: raise ValueError()
                    if not c.execute("DELETE FROM projects WHERE id=?", (project,)).rowcount: return self.reply(404, {"error":"Project missing"})
                else: return self.reply(404, {"error":"Not found"})
        except (ValueError, OverflowError):
            return self.reply(400, {"error": "Check the field values."})
        except sqlite3.Error:
            return self.reply(500, {"error": "Could not save. Check storage and try again."})
        self.reply(200, {"ok": True})

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
