"""Run against a DISPOSABLE local PostgreSQL database only.
Requires KARMA_TEST_DATABASE_URL (not the production URL).
Creates and drops an isolated random schema, never touches production tables.
"""
import os,secrets,sqlite3
from pathlib import Path
from psycopg import connect,sql
from psycopg.conninfo import conninfo_to_dict
from karma_db import PostgresDB
dsn=os.environ["KARMA_TEST_DATABASE_URL"]
cfg=conninfo_to_dict(dsn)
if cfg.get("host") not in ("localhost","127.0.0.1","::1") or cfg.get("dbname")!="karma_test":
    raise RuntimeError("Test requires local disposable karma_test database")
schema="karma_test_"+secrets.token_hex(6)
with connect(dsn,autocommit=True) as admin:
    admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    try:
        admin.execute(sql.SQL("SET search_path TO {}, pg_catalog").format(sql.Identifier(schema)))
        for stmt in (Path(__file__).with_name("schema.sql").read_text()).split(";"):
            if stmt.strip():admin.execute(stmt)
        db=PostgresDB(dsn,schema,local_test=True)
        import accounts as ac
        ac.init(db)
        import rewards, social, competitive, seasons
        rooms={};queue={}
        social.init(db,rooms,queue);competitive.init(db);seasons.init(db);rewards.init(db,rooms,queue)
        import json
        uid=secrets.token_hex(12)
        with db:
            db.execute("INSERT INTO karma_users VALUES(?,?,?,NULL,?,25000,10)",(uid,"qa@example.invalid","test-only",json.dumps(ac.fresh("QA Player"))))
        assert ac.user(uid)["wallet"]=={"bank":25000,"credits":10}
        ac.stake_start(uid,"test-stake",100)
        assert ac.user(uid)["wallet"]["bank"]==24900
        try:
            with db:
                db.execute("UPDATE karma_users SET bank=bank+100 WHERE id=?",(uid,))
                db.execute("INSERT INTO karma_users VALUES(?,?,?,NULL,?,25000,10)",(uid,"duplicate@example.invalid","test-only","{}"))
        except sqlite3.IntegrityError:pass
        else:raise AssertionError("Expected rollback")
        assert ac.user(uid)["wallet"]["bank"]==24900
        with db:
            db.execute("INSERT INTO karma_owner VALUES(1,?)",(uid,))
            p=ac.user(uid)["profile"];item=ac.claim_case(p,"royal",admin=True);ac.write_profile(uid,p)
        assert ac.is_admin(uid)
        for _ in range(2):
            with db:seasons.record(db,ac.rank_id(uid),22,True,seasons.current())
        assert db.execute("SELECT points FROM karma_season_rank WHERE account=?",(ac.rank_id(uid),)).fetchone()[0]==44
        with db:
            for _ in range(11):
                seasons.record_cup(db,seasons.cup_week(),ac.rank_id(uid),4,2,False)
        cup=seasons.cup_board(uid)
        assert cup['me']['points']==40 and cup['me']['played']==10 and cup['me']['position']==1
        assert seasons.board(uid)['me']['rankPlayed']==2 and not seasons.open_prizes(uid)
        print("PASS PostgreSQL weekly standings, ten-match cap and separate monthly RP")
        with db:
            for _ in range(2):db.execute("INSERT OR IGNORE INTO karma_ref_matches VALUES(?,?)",(uid,"m1"))
        assert db.execute("SELECT count(*) FROM karma_ref_matches WHERE invitee=?",(uid,)).fetchone()[0]==1
        try:PostgresDB(dsn,schema,local_test=True)
        except RuntimeError as e:assert "already holds" in str(e)
        else:raise AssertionError("Second writer was not blocked")
        db.close()
        db=PostgresDB(dsn,schema,local_test=True);ac.init(db)
        assert ac.user(uid)["wallet"]["bank"]==25000
        assert item["id"] in ac.user(uid)["profile"]["purchasedSkins"] and ac.is_admin(uid)
        assert ac.user(uid)["wallet"]["credits"]==10
        db.close()
        print("PASS PostgreSQL account, atomic rollback, stake restart refund, owner and cosmetic persistence, season upsert, deduplication and single-writer protection")
    finally:
        admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
