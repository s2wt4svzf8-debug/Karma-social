"""Daily login rewards and explicitly non-production ad testing.
H5 JS callbacks are not server-signed proof. Live rewards deliberately disabled.
"""

import datetime as dt, os, re, secrets, time
from collections import defaultdict, deque
import accounts as ac

SCHEDULE = ((500, 0), (750, 0), (1000, 0), (0, 1), (1500, 0), (2000, 0), (0, 3))
LIMITS = {"bank": 3, "credits": 2, "double": 1}
TOTAL_LIMIT = 5
MODE = os.getenv("KARMA_REWARD_AD_MODE", "off")
PUBLISHER = os.getenv("KARMA_ADS_PUBLISHER", "")
if MODE not in ("demo", "google-test") or (
    MODE == "google-test" and not re.fullmatch(r"ca-pub-\d{16}", PUBLISHER)
):
    MODE = "off"
RATE = defaultdict(deque)
ROOMS = {}
QUEUE = {}


def day():
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def init(db, rooms, queue):
    global ROOMS, QUEUE
    ROOMS = rooms
    QUEUE = queue
    RATE.clear()
    if db is None:
        return
    db.executescript("""CREATE TABLE IF NOT EXISTS karma_login_rewards(user_id TEXT PRIMARY KEY, last_day TEXT NOT NULL, next_index INTEGER NOT NULL CHECK(next_index BETWEEN 0 AND 6));
    CREATE TABLE IF NOT EXISTS karma_ad_claims(user_id TEXT NOT NULL, day TEXT NOT NULL, kind TEXT NOT NULL, count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id,day,kind));
    CREATE TABLE IF NOT EXISTS karma_ad_attempts(token TEXT PRIMARY KEY,user_id TEXT NOT NULL,day TEXT NOT NULL,kind TEXT NOT NULL,mode TEXT NOT NULL,created REAL NOT NULL,expires REAL NOT NULL,used INTEGER NOT NULL DEFAULT 0);
    CREATE INDEX IF NOT EXISTS karma_ad_attempts_user ON karma_ad_attempts(user_id,expires);""")


def state(uid, today=None):
    today = today or day()
    db = ac.DB
    r = db.execute("SELECT last_day,next_index FROM karma_login_rewards WHERE user_id=?", (uid,)).fetchone()
    last, idx = r if r else ("", 0)
    claimed = last == today
    current = (idx - 1) % 7 if claimed else idx
    counts = dict.fromkeys(LIMITS, 0)
    counts.update(
        db.execute(
            "SELECT kind,count FROM karma_ad_claims WHERE user_id=? AND day=?", (uid, today)
        ).fetchall()
    )
    return dict(
        day=today,
        claimed=claimed,
        index=current,
        schedule=[dict(bank=b, credits=c) for b, c in SCHEDULE],
        counts=counts,
        limits=LIMITS,
        totalLimit=TOTAL_LIMIT,
        mode=MODE,
        publisher=PUBLISHER if MODE == "google-test" else "",
    )


def in_match(uid):
    return ac.rank_id(uid) in QUEUE or any(
        r["phase"] in ("lobby", "playing")
        and (
            ac.rank_id(uid) in r.get("autoAccounts", set())
            or any(p.get("uid") == uid for p in r["players"])
        )
        for r in ROOMS.values()
    )


def credit(uid, amount):
    ac.DB.execute("UPDATE karma_users SET bank=bank+?,credits=credits+? WHERE id=?", (*amount, uid))


def eligible(s, kind):
    if MODE == "off":
        raise ValueError("Reklamos dar neįjungtos.")
    if kind not in LIMITS:
        raise ValueError("Nežinomas atlygis.")
    if sum(s["counts"].values()) >= TOTAL_LIMIT or s["counts"][kind] >= LIMITS[kind]:
        raise ValueError("Šiandienos reklamų limitas pasiektas.")
    if kind == "double" and not s["claimed"]:
        raise ValueError("Pirmiausia atsiimk dienos dovaną.")


def action(uid, op, b):
    db = ac.DB
    today = day()
    now = time.time()
    if op == "state":
        return {"state": state(uid, today), "account": ac.user(uid)}
    if in_match(uid):
        raise ValueError("Pirmiausia užbaik partiją arba kambario paiešką.")
    # Single SQLite writer; there are no awaits inside the transaction.
    with db:
        s = state(uid, today)
        if op == "daily":
            if s["claimed"]:
                raise ValueError("Dienos dovana jau atsiimta.")
            credit(uid, SCHEDULE[s["index"]])
            db.execute(
                "INSERT INTO karma_login_rewards VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET last_day=excluded.last_day,next_index=excluded.next_index",
                (uid, today, (s["index"] + 1) % 7),
            )
        elif op == "start":
            kind = b.get("kind")
            eligible(s, kind)
            db.execute("DELETE FROM karma_ad_attempts WHERE expires<?", (now - 86400,))
            if db.execute(
                "SELECT 1 FROM karma_ad_attempts WHERE user_id=? AND used=0 AND expires>?", (uid, now)
            ).fetchone():
                raise ValueError("Reklama jau pradėta. Užbaik arba palauk, kol baigsis jos galiojimas.")
            token = secrets.token_urlsafe(24)
            db.execute(
                "INSERT INTO karma_ad_attempts VALUES(?,?,?,?,?,?,?,0)",
                (token, uid, today, kind, MODE, now, now + 180),
            )
            return {"token": token, "state": s}
        elif op in ("finish", "cancel"):
            token = b.get("token")
            if not isinstance(token, str) or len(token) != 32:
                raise ValueError("Neteisingas reklamos kodas.")
            r = db.execute(
                "SELECT day,kind,mode,created,expires,used FROM karma_ad_attempts WHERE token=? AND user_id=?",
                (token, uid),
            ).fetchone()
            if not r or r[5]:
                raise ValueError("Reklamos kodas nebegalioja.")
            if op == "cancel":
                db.execute("UPDATE karma_ad_attempts SET used=1 WHERE token=?", (token,))
            else:
                ad_day, kind, mode, created, expires, _ = r
                if ad_day != today or expires < now or mode != MODE or now - created < 2:
                    raise ValueError("Reklama dar nebaigta arba nebegalioja.")
                eligible(s, kind)
                amount = {"bank": (500, 0), "credits": (0, 1), "double": SCHEDULE[s["index"]]}[kind]
                credit(uid, amount)
                db.execute("UPDATE karma_ad_attempts SET used=1 WHERE token=?", (token,))
                db.execute(
                    "INSERT INTO karma_ad_claims VALUES(?,?,?,1) ON CONFLICT(user_id,day,kind) DO UPDATE SET count=count+1",
                    (uid, today, kind),
                )
        else:
            raise ValueError("Neleistinas veiksmas.")
    return {"state": state(uid, today), "account": ac.user(uid)}


async def handler(request):
    ac.guard(request)
    uid = ac.identity(request)
    if not uid:
        return ac.fail("Prisijunk prie KARMA paskyros.", 401)
    now = time.monotonic()
    q = RATE[uid]
    while q and q[0] < now - 60:
        q.popleft()
    if len(q) >= 40:
        return ac.fail("Per daug veiksmų. Pabandyk vėliau.", 429)
    q.append(now)
    if len(RATE) > 3000:
        for k, v in list(RATE.items()):
            if not v or v[-1] < now - 60:
                RATE.pop(k, None)
    try:
        b = await request.json()
        return ac.respond(action(uid, b.get("op"), b))
    except (ValueError, TypeError, AttributeError, KeyError) as e:
        return ac.fail(str(e)[:150])


def routes(app):
    app.router.add_post("/api/rewards", handler)
