"""Server-authoritative public profiles, competition and referral ledger."""

import json, re, time
import accounts as ac

ID = re.compile(r"[a-f0-9]{24}")
REWARD = 2500


def init(db):
    if db is None:
        return
    db.executescript("""CREATE TABLE IF NOT EXISTS karma_head_matches(match_id TEXT PRIMARY KEY, created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS karma_head(a TEXT NOT NULL,b TEXT NOT NULL,mode TEXT NOT NULL,ahead INTEGER NOT NULL DEFAULT 0,behind INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(a,b,mode));
    CREATE TABLE IF NOT EXISTS karma_referrals(invitee TEXT PRIMARY KEY,inviter TEXT NOT NULL,paid INTEGER NOT NULL DEFAULT 0,created INTEGER NOT NULL);
    CREATE INDEX IF NOT EXISTS karma_ref_inviter ON karma_referrals(inviter);
    CREATE TABLE IF NOT EXISTS karma_ref_matches(invitee TEXT NOT NULL,match_id TEXT NOT NULL,PRIMARY KEY(invitee,match_id));
    CREATE TABLE IF NOT EXISTS karma_ref_opponents(invitee TEXT NOT NULL,opponent TEXT NOT NULL,PRIMARY KEY(invitee,opponent));
    CREATE INDEX IF NOT EXISTS karma_rank_order ON rank_players(points DESC,wins DESC,account ASC);""")


def valid_id(v):
    return isinstance(v, str) and ID.fullmatch(v) is not None


def rank_name(rp, played):
    if played < 5:
        return "unranked"
    return ("bronze", "silver", "gold", "emerald", "ruby", "diamond", "legend")[min(6, max(0, rp // 200))]


def public_profile(uid):
    if not valid_id(uid):
        return None
    row = ac.DB.execute(
        "SELECT u.profile,r.points,r.played,r.wins FROM karma_users u "
        "LEFT JOIN rank_players r ON r.account=? WHERE u.id=?", (ac.rank_id(uid), uid)
    ).fetchone()
    if not row:
        return None
    return profile_summary(uid, row[0], row[1:] if row[1] is not None else (0, 0, 0))


def profile_summary(uid, raw, r):
    p = json.loads(raw)
    s = p["stats"]
    title_id = p.get("cosmetics", {}).get("title", "none")
    title = (
        ac.CAT["titles"].get(title_id, {}).get("title", "")
        if title_id != "none" and ac.title_owned(p, title_id)
        else ""
    )
    frame = p.get("cosmetics", {}).get("frame", "classic")
    return dict(
        title=title,
        frame=frame,
        id=uid,
        name=p["name"],
        avatar=p["avatar"],
        level=ac.level(p["xp"]),
        rp=r[0],
        rankPlayed=r[1],
        rankWins=r[2],
        rank=rank_name(r[0], r[1]),
        winRate=round(100 * r[2] / r[1], 1) if r[1] else None,
        casualPlayed=s["matches"],
        casualWins=s["wins"],
        achievements=p.get("unlocked", []),
    )


def leaderboard(uid):
    base = "FROM rank_players r JOIN karma_users u ON r.account='acct:'||u.id WHERE r.played>=5"
    rows = ac.DB.execute(
        "SELECT u.id,u.profile,r.points,r.played,r.wins " + base + " ORDER BY r.points DESC,r.wins DESC,r.account ASC LIMIT 100"
    ).fetchall()
    items = [dict(profile_summary(r[0], r[1], r[2:]), position=i) for i, r in enumerate(rows, 1)]
    me = public_profile(uid)
    position = None
    if me and me["rankPlayed"] >= 5:
        position = (
            1
            + ac.DB.execute(
                "SELECT COUNT(*) "
                + base
                + " AND (r.points>? OR (r.points=? AND (r.wins>? OR (r.wins=? AND r.account<?))))",
                (me["rp"], me["rp"], me["rankWins"], me["rankWins"], ac.rank_id(uid)),
            ).fetchone()[0]
        )
    return dict(
        items=items,
        total=ac.DB.execute("SELECT COUNT(*) " + base).fetchone()[0],
        me=dict(me, position=position) if me else None,
    )


def head(uid, other):
    if uid == other:
        return []
    a, b = sorted((uid, other))
    rows = ac.DB.execute("SELECT mode,ahead,behind FROM karma_head WHERE a=? AND b=?", (a, b)).fetchall()
    return [dict(mode=m, ahead=x if uid == a else y, behind=y if uid == a else x) for m, x, y in rows]


def register_referral(db, uid, raw):
    if not raw:
        return
    if not isinstance(raw, str):
        raise ValueError("Neteisingas pakvietimo kodas.")
    from redeem import inviter as resolve_alias

    inviter = resolve_alias(db, raw) or raw.strip().lstrip("#").lower()
    if (
        not valid_id(inviter)
        or inviter == uid
        or not db.execute("SELECT 1 FROM karma_users WHERE id=?", (inviter,)).fetchone()
    ):
        raise ValueError("Pakvietimo kodas nerastas.")
    if db.execute("SELECT COUNT(*) FROM karma_referrals WHERE inviter=?", (inviter,)).fetchone()[0] >= 10:
        raise ValueError("Šio kvietėjo beta pakvietimų limitas pasiektas.")
    db.execute("INSERT INTO karma_referrals VALUES(?,?,0,?)", (uid, inviter, int(time.time())))


def referral_state(uid):
    db = ac.DB
    r = db.execute("SELECT paid FROM karma_referrals WHERE invitee=?", (uid,)).fetchone()
    n = db.execute(
        "SELECT COUNT(*),COALESCE(SUM(paid),0) FROM karma_referrals WHERE inviter=?", (uid,)
    ).fetchone()
    progress = db.execute("SELECT COUNT(*) FROM karma_ref_matches WHERE invitee=?", (uid,)).fetchone()[0]
    opponents = db.execute("SELECT COUNT(*) FROM karma_ref_opponents WHERE invitee=?", (uid,)).fetchone()[0]
    alias = db.execute("SELECT code FROM karma_codes WHERE owner=?", (uid,)).fetchone()
    return dict(
        code=alias[0] if alias else uid.upper(),
        invited=n[0],
        rewarded=n[1],
        progress=progress,
        opponents=opponents,
        registered=bool(r),
        paid=bool(r and r[0]),
        reward=REWARD,
        limit=10,
    )


def record(room):
    db = ac.DB
    if (
        db is None
        or room.get("competitiveRecorded")
        or room["phase"] != "finished"
        or not room.get("accountSettled")
        or room["rules"].get("solo")
    ):
        return
    order = room["order"]
    players = room["players"]
    match = room.get("matchId")
    if not match or len(order) != len(players) or len(set(order)) != len(players):
        return
    mode = "ranked" if room["rules"].get("ranked") else "casual"
    if mode == "ranked" and not room.get("rankedSettled"):
        return
    actual = [
        (i, players[i].get("uid")) for i in order if players[i].get("uid") and not players[i].get("bot")
    ]
    if len(actual) < 2:
        return
    with db:
        if not db.execute(
            "INSERT OR IGNORE INTO karma_head_matches VALUES(?,?)", (match, int(time.time()))
        ).rowcount:
            room["competitiveRecorded"] = True
            return
        for pos, (i, uid) in enumerate(actual):
            for j, other in actual[pos + 1 :]:
                if uid == other:
                    continue
                a, b = sorted((uid, other))
                win = int(uid == a)
                db.execute(
                    "INSERT INTO karma_head VALUES(?,?,?,?,?) ON CONFLICT(a,b,mode) DO UPDATE SET ahead=ahead+excluded.ahead,behind=behind+excluded.behind",
                    (a, b, mode, win, 1 - win),
                )
        # Only completed human matchmaking or public games, without forfeits.
        if (
            (room.get("autoMatch") or room.get("public"))
            and not room.get("forfeits")
            and len(actual) == len(players)
        ):
            for _, uid in actual:
                r = db.execute(
                    "SELECT inviter,paid FROM karma_referrals WHERE invitee=?", (uid,)
                ).fetchone()
                if not r or r[1]:
                    continue
                others = {o for _, o in actual if o != uid}
                if r[0] in others or not others:
                    continue
                db.execute("INSERT OR IGNORE INTO karma_ref_matches VALUES(?,?)", (uid, match))
                db.executemany(
                    "INSERT OR IGNORE INTO karma_ref_opponents VALUES(?,?)", [(uid, o) for o in others]
                )
                n = db.execute("SELECT COUNT(*) FROM karma_ref_matches WHERE invitee=?", (uid,)).fetchone()[
                    0
                ]
                distinct = db.execute(
                    "SELECT COUNT(*) FROM karma_ref_opponents WHERE invitee=?", (uid,)
                ).fetchone()[0]
                paid = db.execute(
                    "SELECT COUNT(*) FROM karma_referrals WHERE inviter=? AND paid=1", (r[0],)
                ).fetchone()[0]
                if (
                    n >= 5
                    and distinct >= 3
                    and paid < 10
                    and db.execute(
                        "UPDATE karma_referrals SET paid=1 WHERE invitee=? AND paid=0", (uid,)
                    ).rowcount
                ):
                    db.execute("UPDATE karma_users SET bank=bank+? WHERE id IN (?,?)", (REWARD, uid, r[0]))
    room["competitiveRecorded"] = True
