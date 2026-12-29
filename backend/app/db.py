import json, sqlite3, time

class DB:
    def __init__(self, path: str):
        self.path = path
        self._run("CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts REAL, tenant TEXT, username TEXT, action TEXT, allowed INT, detail TEXT)")
        self._run("CREATE TABLE IF NOT EXISTS revoked(tenant TEXT, username TEXT, PRIMARY KEY(tenant, username))")

    def _run(self, sql, args=()):
        con = sqlite3.connect(self.path, timeout=5)
        try:
            with con:
                return con.execute(sql, args).fetchall()
        finally:
            con.close()

    def log(self, user, action, allowed, **detail):
        self._run("INSERT INTO audit(ts,tenant,username,action,allowed,detail) VALUES(?,?,?,?,?,?)",
                  (time.time(), user["tenant"], user["username"], action, int(allowed), json.dumps(detail)))

    def audit(self, tenant):
        rows = self._run("SELECT ts,username,action,allowed,detail FROM audit WHERE tenant=? ORDER BY id DESC LIMIT 200", (tenant,))
        return [dict(zip(("ts", "username", "action", "allowed", "detail"), r)) for r in rows]

    def set_revoked(self, tenant, username, revoked):
        sql = "INSERT OR IGNORE INTO revoked VALUES(?,?)" if revoked else "DELETE FROM revoked WHERE tenant=? AND username=?"
        self._run(sql, (tenant, username))

    def is_revoked(self, user):
        return bool(self._run("SELECT 1 FROM revoked WHERE tenant=? AND username=?", (user["tenant"], user["username"])))
