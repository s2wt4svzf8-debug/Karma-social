"""PostgreSQL connection for KARMA's single authoritative server.

All request mutations run synchronously on the server event loop; explicit
transaction blocks preserve atomic reward settlement. No SQL or credentials
are supplied by browser clients. Never fall back to SQLite in cloud mode.
"""
import hashlib
import os
import re
import sqlite3

TABLES = frozenset(("rank_players","ranked_results","karma_users","karma_sessions","karma_daily","karma_stakes","karma_admin_audit","karma_matches","karma_friends","karma_invites","karma_head_matches","karma_head","karma_referrals","karma_ref_matches","karma_ref_opponents","karma_season_rank","karma_season_claim","karma_login_rewards","karma_ad_claims","karma_ad_attempts","karma_codes","karma_code_uses","karma_owner"))

def translate(sql, params=()):
    sql = sql.strip()
    if not sql:
        raise ValueError("Empty SQL")
    # Only the existing, static SQLite dialect statements are translated.
    if sql.upper().startswith("INSERT OR IGNORE INTO "):
        sql = "INSERT INTO " + sql[len("INSERT OR IGNORE INTO "):].rstrip(";") + " ON CONFLICT DO NOTHING"
    sql = sql.replace("MAX(0,points+?)", "GREATEST(0,karma_season_rank.points+?)")
    sql = sql.replace("played=played+1,wins=wins+excluded.wins",
                      "played=karma_season_rank.played+1,wins=karma_season_rank.wins+excluded.wins")
    sql = sql.replace("ahead=ahead+excluded.ahead,behind=behind+excluded.behind",
                      "ahead=karma_head.ahead+excluded.ahead,behind=karma_head.behind+excluded.behind")
    sql = sql.replace("DO UPDATE SET count=count+1", "DO UPDATE SET count=karma_ad_claims.count+1")
    if params:
        sql = sql.replace("%", "%%").replace("?", "%s")
    return sql

class WriterBusy(RuntimeError):
    """The previous runtime still owns the single-writer lease."""


class PostgresDB:
    backend = "postgresql"
    def __init__(self, dsn, schema="karma", *, local_test=False):
        if not re.fullmatch(r"karma(?:_test_[a-f0-9]{12})?", schema):
            raise ValueError("Invalid database schema")
        if schema != "karma" and not local_test:
            raise ValueError("Production schema must be karma")
        import psycopg
        self.psycopg = psycopg
        self.dsn, self.schema, self.local_test = dsn, schema, local_test
        self.conn = None
        self.stack = []
        self._connect()

    def _connect(self):
        from psycopg import sql
        from psycopg.conninfo import conninfo_to_dict
        cfg = conninfo_to_dict(self.dsn)
        if not self.local_test and cfg.get("sslmode") not in ("verify-ca", "verify-full"):
            raise ValueError("Cloud database requires certificate-verified TLS")
        c = self.psycopg.connect(self.dsn, autocommit=True, connect_timeout=8,
                                 application_name="karma-online", prepare_threshold=None)
        if not self.local_test: print("KARMA CLOUD TLS CONNECTION ESTABLISHED",flush=True)
        try:
            c.execute(sql.SQL("SET search_path TO {}, pg_catalog").format(sql.Identifier(self.schema)))
            c.execute("SET statement_timeout = '8000ms'")
            c.execute("SET lock_timeout = '5000ms'")
            names = {r[0] for r in c.execute("SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname=%s", (self.schema,))}
            if not TABLES.issubset(names):
                raise RuntimeError("Cloud schema incomplete: " + ", ".join(sorted(TABLES-names)))
            # Check every (table, permission) pair in one round trip, even on a cold pooler.
            missing = c.execute(
                """SELECT tbl, perm
                   FROM unnest(%s::text[]) AS names(tbl)
                   CROSS JOIN unnest(%s::text[]) AS permissions(perm)
                   WHERE has_table_privilege(tbl, perm) IS NOT TRUE
                   LIMIT 1""",
                ([self.schema + "." + t for t in sorted(TABLES)], ["SELECT", "INSERT", "UPDATE", "DELETE"]),
            ).fetchone()
            if missing:
                raise RuntimeError("Missing runtime permission: " + " ".join(missing))
            if not self.local_test: print("KARMA CLOUD SCHEMA AND GRANTS VERIFIED",flush=True)
            # A second server must not refund reservations owned by the first.
            # Production updates require a drained/stopped old instance first.
            lock_id = int.from_bytes(hashlib.sha256(("karma-single-writer:"+self.schema).encode()).digest()[:8], "big", signed=True)
            if not c.execute("SELECT pg_try_advisory_lock(%s)", (lock_id,)).fetchone()[0]:
                raise WriterBusy("Another KARMA server already holds this database")
            if not self.local_test: print("KARMA CLOUD SINGLE WRITER VERIFIED",flush=True)
            self.conn = c
        except BaseException:
            c.close()
            raise

    def _ensure(self):
        if self.conn is None or self.conn.closed or self.conn.broken:
            if self.stack:
                raise sqlite3.OperationalError("Database disconnected during transaction")
            try:
                self._connect()
            except Exception:
                raise sqlite3.OperationalError("Cloud database unavailable") from None

    def _map(self, exc):
        if isinstance(exc, self.psycopg.IntegrityError):
            return sqlite3.IntegrityError("Database constraint rejected operation")
        code=getattr(exc,"sqlstate",None)
        return sqlite3.OperationalError("Cloud database operation failed (SQLSTATE "+str(code)+")")

    def execute(self, query, params=()):
        if re.match(r"^\s*CREATE\s+(?:TABLE|INDEX)\s+IF\s+NOT\s+EXISTS\b", query, re.I):
            # Schema and indexes are provisioned by a separate privileged migration.
            # The runtime account has no CREATE privileges.
            self._ensure()
            return None
        self._ensure()
        try:
            return self.conn.execute(translate(query, params), params or None)
        except self.psycopg.Error as exc:
            raise self._map(exc) from None

    def executemany(self, query, rows):
        rows = list(rows)
        self._ensure()
        try:
            cur = self.conn.cursor()
            if rows:
                cur.executemany(translate(query, rows[0]), rows)
            return cur
        except self.psycopg.Error as exc:
            raise self._map(exc) from None

    def executescript(self, script):
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)
        return self

    def __enter__(self):
        self._ensure()
        ctx = self.conn.transaction()
        try:
            ctx.__enter__()
        except self.psycopg.Error as exc:
            raise self._map(exc) from None
        self.stack.append(ctx)
        return self

    def __exit__(self, exc_type, exc, tb):
        ctx = self.stack.pop()
        try:
            return ctx.__exit__(exc_type, exc, tb)
        except self.psycopg.Error as err:
            raise self._map(err) from None

    def commit(self):
        if self.stack:
            raise RuntimeError("Explicit commit inside managed transaction")
        # Statements outside a managed transaction use autocommit.

    def rollback(self):
        if self.stack:
            raise RuntimeError("Explicit rollback inside managed transaction")

    def healthy(self):
        try:
            return self.execute("SELECT 1").fetchone()[0] == 1
        except Exception:
            return False

    def close(self):
        if self.conn is not None:
            self.conn.close()

def connect_cloud():
    dsn = os.getenv("KARMA_DATABASE_URL", "").strip()
    if not dsn:
        raise RuntimeError("KARMA_DATABASE_URL is required in cloud mode")
    from pathlib import Path
    from psycopg.conninfo import conninfo_to_dict, make_conninfo
    cfg=conninfo_to_dict(dsn)
    if cfg.get("host","").endswith(".pooler.supabase.com") and cfg.get("sslrootcert")=="system":
        cert=Path(__file__).resolve().parent/"release"/"prod-ca-2021.crt"
        if not cert.is_file():
            raise RuntimeError("Supabase root certificate is missing")
        dsn=make_conninfo(dsn,sslrootcert=str(cert))
    return PostgresDB(dsn)
