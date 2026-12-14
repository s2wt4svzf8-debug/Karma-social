"""Fail-closed cloud launch. The setup endpoint exposes no player data."""
import os,sys,sqlite3,secrets,json
from aiohttp import web
from karma_db import connect_cloud,TABLES

if os.getenv("KARMA_CLOUD_PLAY_ENABLED")=="1":
    os.execv(sys.executable,[sys.executable,"app.py"])

def verify():
    db=connect_cloud()
    try:
        # Test real privileges and RLS, but leave no test account or balance behind.
        uid=secrets.token_hex(12)
        class RollbackProbe(Exception):pass
        try:
            with db:
                db.execute("INSERT INTO karma_users VALUES(?,?,?,NULL,?,25000,10)",(uid,uid+"@example.invalid","probe-only",json.dumps({"name":"Setup probe"})))
                assert db.execute("SELECT bank,credits FROM karma_users WHERE id=?",(uid,)).fetchone()==(25000,10)
                db.execute("UPDATE karma_users SET bank=bank+1 WHERE id=?",(uid,))
                assert db.execute("SELECT bank FROM karma_users WHERE id=?",(uid,)).fetchone()[0]==25001
                raise RollbackProbe()
        except RollbackProbe:pass
        assert db.execute("SELECT 1 FROM karma_users WHERE id=?",(uid,)).fetchone() is None
        print("KARMA CLOUD VERIFIED: PostgreSQL TLS, 23 tables, runtime RLS, read/write/rollback",flush=True)
        return True
    finally:db.close()

ready=False
try:ready=verify()
except Exception as e:
    msg=str(e).lower()
    categories={"certificate":("certificate","sslrootcert","ssl error","sslmode"),"authentication":("password authentication","authentication failed","invalid password","sasl"),"pooler identity":("tenant or user not found","tenant not found","user not found"),"network":("timeout","timed out","could not translate host","network is unreachable","connection refused"),"permission":("permission denied","missing runtime permission","row-level security"),"schema":("schema incomplete","does not exist")}
    matched=[k for k,terms in categories.items() if any(t in msg for t in terms)]
    for tag in ("sqlstate ","server closed the connection","connection reset","fatal:","invalid connection","database operation failed","connection failed","connection is bad","authentication method","ssl syscall","unexpected eof","role ","scram","pooler","proxy","unsupported","prepared statement","advisory lock"):
        if tag in msg:matched.append(tag)
    import re
    code=re.search(r"sqlstate ([a-z0-9]{5})",msg)
    if code:matched.append(code.group(1))
    print("KARMA CLOUD CHECK FAILED:",type(e).__name__,"category:",",".join(matched) or "unknown","sqlstate:",getattr(e,"sqlstate",None),flush=True)
async def health(request):
    return web.json_response({"ok":ready,"storage":"postgresql" if ready else "unverified","mode":"setup","registration":False},status=200 if ready else 503)
async def index(request):
    return web.Response(text="KARMA — cloud setup. Player registration is not yet enabled.",status=503,content_type="text/plain")
app=web.Application()
app.router.add_get("/health",health)
app.router.add_get("/{tail:.*}",index)
web.run_app(app,host="0.0.0.0",port=int(os.getenv("PORT","10000")))
