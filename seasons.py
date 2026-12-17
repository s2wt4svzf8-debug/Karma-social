"""UTC calendar seasons, independent of lifetime RP. SQLite authoritative."""

import datetime as dt
import accounts as ac


def current():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m")


def end_at(s):
    y, m = map(int, s.split("-"))
    return dt.datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=dt.timezone.utc).isoformat()


def init(db):
    if db is None:
        return
    db.executescript("""CREATE TABLE IF NOT EXISTS karma_season_rank(season TEXT NOT NULL,account TEXT NOT NULL,points INTEGER NOT NULL,played INTEGER NOT NULL,wins INTEGER NOT NULL,PRIMARY KEY(season,account));
    CREATE TABLE IF NOT EXISTS karma_season_claim(season TEXT NOT NULL,account TEXT NOT NULL,PRIMARY KEY(season,account));
    CREATE INDEX IF NOT EXISTS karma_season_order ON karma_season_rank(season,points DESC,wins DESC,account ASC);""")


def record(db, account, delta, win, season):
    # Called inside the lifetime result transaction after its duplicate guard.
    if not account.startswith("acct:"):
        return
    db.execute(
        """INSERT INTO karma_season_rank VALUES(?,?,?,?,?) ON CONFLICT(season,account) DO UPDATE SET points=MAX(0,points+?),played=played+1,wins=wins+excluded.wins""",
        (season, account, max(0, delta), 1, int(win), delta),
    )


def board(uid, season=None):
    import competitive as c

    db = ac.DB
    active = current()
    s = season or active
    available = [
        r[0]
        for r in db.execute(
            "SELECT DISTINCT season FROM karma_season_rank WHERE season<? ORDER BY season DESC LIMIT 24",
            (active,),
        )
    ]
    if s != active and s not in available:
        raise ValueError("Sezonas nerastas.")
    base = "FROM karma_season_rank r JOIN karma_users u ON r.account='acct:'||u.id WHERE r.season=? AND r.played>=5"

    def item(row):
        u, raw, rp, played, wins = row
        p = c.profile_summary(u, raw, (rp, played, wins))
        return dict(
            id=u,
            name=p["name"],
            avatar=p["avatar"],
            frame=p["frame"],
            level=p["level"],
            rp=rp,
            rankPlayed=played,
            rankWins=wins,
            rank=c.rank_name(rp, played),
        )

    rows = db.execute(
        "SELECT u.id,u.profile,r.points,r.played,r.wins "
        + base
        + " ORDER BY r.points DESC,r.wins DESC,r.account ASC LIMIT 100",
        (s,),
    ).fetchall()
    raw, points, played, wins = db.execute(
        "SELECT u.profile,r.points,r.played,r.wins FROM karma_users u "
        "LEFT JOIN karma_season_rank r ON r.season=? AND r.account=? WHERE u.id=?",
        (s, ac.rank_id(uid), uid),
    ).fetchone()
    r = (points or 0, played or 0, wins or 0)
    me = item((uid, raw, *r))
    me["position"] = None
    if r[1] >= 5:
        me["position"] = (
            1
            + db.execute(
                "SELECT COUNT(*) "
                + base
                + " AND (r.points>? OR (r.points=? AND (r.wins>? OR (r.wins=? AND r.account<?))))",
                (s, r[0], r[0], r[2], r[2], ac.rank_id(uid)),
            ).fetchone()[0]
        )
    claimed = bool(
        db.execute(
            "SELECT 1 FROM karma_season_claim WHERE season=? AND account=?", (s, ac.rank_id(uid))
        ).fetchone()
    )
    return dict(
        season=s,
        current=active,
        endAt=end_at(s),
        past=available,
        items=[dict(item(row), position=i) for i, row in enumerate(rows, 1)],
        total=db.execute("SELECT COUNT(*) " + base, (s,)).fetchone()[0],
        me=me,
        claimed=claimed,
        eligible=s < active and r[1] >= 5 and r[0] >= 400,
    )


def claim(uid, season):
    if not isinstance(season, str):
        raise ValueError("Pasirink sezoną.")
    data = board(uid, season)
    if not data["eligible"] or data["claimed"]:
        raise ValueError("Sezono atlygis neprieinamas arba atsiimtas.")
    with ac.DB:
        if not ac.DB.execute(
            "INSERT OR IGNORE INTO karma_season_claim VALUES(?,?)", (season, ac.rank_id(uid))
        ).rowcount:
            raise ValueError("Atlygis jau atsiimtas.")
        p = ac.user(uid)["profile"]
        p["seasonTitles"] = list(set(p.get("seasonTitles", []) + ["season-gold"]))
        ac.write_profile(uid, p)
        ac.DB.execute("UPDATE karma_users SET bank=bank+5000 WHERE id=?", (uid,))
    return {"account": ac.user(uid)}
