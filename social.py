"""First-party social beta. Only authenticated accounts can use it."""

import time, re, secrets, json
from collections import defaultdict, deque
import accounts as ac
import competitive as comp
import seasons
import rewards

PRESENCE = {}
LIMITS = defaultdict(deque)
ROOMS = {}
QUEUE = {}
REACTIONS = {
    "gg": "Gera partija!",
    "wow": "😮",
    "laugh": "😄",
    "nice": "👏",
    "oops": "😅",
    "luck": "Sėkmės!",
    "move": "Geras ėjimas!",
    "thanks": "Ačiū!",
    "think": "🤔",
    "fire": "🔥",
}


def init(db, rooms, queue):
    global ROOMS, QUEUE
    ROOMS = rooms
    QUEUE = queue
    PRESENCE.clear()
    LIMITS.clear()
    if db is not None:
        db.executescript("""CREATE TABLE IF NOT EXISTS karma_friends(a TEXT NOT NULL,b TEXT NOT NULL,sender TEXT NOT NULL,accepted INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(a,b));
        CREATE INDEX IF NOT EXISTS karma_friends_b ON karma_friends(b);
        CREATE TABLE IF NOT EXISTS karma_invites(id TEXT PRIMARY KEY,sender TEXT NOT NULL,recipient TEXT NOT NULL,room TEXT NOT NULL,expires INTEGER NOT NULL, UNIQUE(sender,recipient,room));
        CREATE INDEX IF NOT EXISTS karma_invites_recipient ON karma_invites(recipient);""")
        with db:
            db.execute("DELETE FROM karma_invites")  # rooms do not survive restart


def pair(a, b):
    return tuple(sorted((a, b)))


def relationship(a, b):
    r = ac.DB.execute("SELECT sender,accepted FROM karma_friends WHERE a=? AND b=?", pair(a, b)).fetchone()
    return "none" if not r else "friend" if r[1] else "outgoing" if r[0] == a else "incoming"


def related(uid):
    return [
        (b if a == uid else a, s, accepted)
        for a, b, s, accepted in ac.DB.execute(
            "SELECT a,b,sender,accepted FROM karma_friends WHERE a=? OR b=?", (uid, uid)
        )
    ]


def player(uid, viewer=None):
    row = ac.DB.execute("SELECT profile FROM karma_users WHERE id=?", (uid,)).fetchone()
    if not row:
        return None
    p = json.loads(row[0])
    r = ac.DB.execute(
        "SELECT points,played,wins FROM rank_players WHERE account=?", (ac.rank_id(uid),)
    ).fetchone() or (0, 0, 0)
    d = {
        "id": uid,
        "name": p["name"],
        "avatar": p["avatar"],
        "level": ac.level(p["xp"]),
        "rp": r[0],
        "rankPlayed": r[1],
        "rankWins": r[2],
    }
    if viewer and relationship(viewer, uid) == "friend":
        d["online"] = time.monotonic() - PRESENCE.get(uid, -1000000) < 65
    return d


def valid_room(code, sender):
    r = ROOMS.get(code)
    return bool(
        r
        and r["phase"] == "lobby"
        and not r["rules"].get("ranked")
        and not r["rules"].get("solo")
        and len(r["players"]) < r["rules"]["max"]
        and any(
            p.get("uid") == sender and p.get("ws") is not None and not p["ws"].closed for p in r["players"]
        )
    )


def snapshot(uid):
    t = int(time.time())
    now = time.monotonic()
    for key, v in list(PRESENCE.items()):
        if now - v > 90:
            PRESENCE.pop(key, None)
    with ac.DB:
        ac.DB.execute("DELETE FROM karma_invites WHERE expires<=?", (t,))
    friends = []
    incoming = []
    outgoing = []
    invites = []
    for other, s, accepted in related(uid):
        p = player(other, uid)
        if p:
            (friends if accepted else outgoing if s == uid else incoming).append(p)
    for i, s, c, e in ac.DB.execute(
        "SELECT id,sender,room,expires FROM karma_invites WHERE recipient=? AND expires>?", (uid, t)
    ):
        if relationship(uid, s) == "friend" and valid_room(c, s):
            invites.append({"id": i, "sender": player(s, uid), "expires": e})
    friends.sort(key=lambda p: (not p["online"], p["name"].casefold()))
    gift = rewards.state(uid)
    return dict(
        friends=friends,
        incoming=incoming,
        outgoing=outgoing,
        invites=invites,
        gift={"day": gift["day"], "claimed": gift["claimed"]},
    )


def rate(uid):
    t = time.monotonic()
    q = LIMITS[uid]
    while q and t - q[0] > 60:
        q.popleft()
    if len(q) >= 40:
        return False
    q.append(t)
    if len(LIMITS) > 3000:
        for k, v in list(LIMITS.items()):
            if not v or t - v[-1] > 60:
                LIMITS.pop(k, None)
    return True


async def handler(request):
    ac.guard(request)
    uid = ac.identity(request)
    if not uid:
        return ac.fail("Prisijunk prie KARMA paskyros.", 401)
    if not rate(uid):
        return ac.fail("Per daug veiksmų. Pabandyk vėliau.", 429)
    try:
        b = await request.json()
        op = b.get("op")
        other = b.get("id")
        db = ac.DB
        if op == "state":
            if b.get("visible") is True:
                PRESENCE[uid] = time.monotonic()
            return ac.respond(snapshot(uid))
        if op == "leaderboard":
            return ac.respond(comp.leaderboard(uid))
        if op == "season":
            return ac.respond(seasons.board(uid, b.get("season")))
        if op == "season_claim":
            return ac.respond(seasons.claim(uid, b.get("season")))
        if op == "profile":
            p = comp.public_profile(other)
            if not p:
                raise ValueError("Žaidėjas nerastas.")
            return ac.respond(
                {
                    "player": p,
                    "head": comp.head(uid, other),
                    "relationship": relationship(uid, other) if uid != other else "self",
                }
            )
        if op == "referrals":
            return ac.respond(comp.referral_state(uid))
        if op == "search":
            q = b.get("q", "").strip().lstrip("#").casefold()
            if not 3 <= len(q) <= 24:
                raise ValueError("Įvesk bent 3 simbolius arba KARMA ID.")
            results = []
            # Exact ID or case-folded nickname substring, no email search.
            if re.fullmatch(r"[a-f0-9]{24}", q):
                rows = db.execute("SELECT id,profile FROM karma_users WHERE id=?", (q,))
            else:
                rows = db.execute("SELECT id,profile FROM karma_users WHERE id!=?", (uid,))
            for i, raw in rows:
                if i != uid and (i == q or q in json.loads(raw)["name"].casefold()):
                    results.append({**player(i, uid), "relationship": relationship(uid, i)})
                    if len(results) >= 20:
                        break
            return ac.respond({"results": results})
        if op in ("request", "accept", "remove", "invite"):
            if (
                not isinstance(other, str)
                or not re.fullmatch(r"[a-f0-9]{24}", other)
                or other == uid
                or not player(other)
            ):
                raise ValueError("Žaidėjas nerastas.")
            rel = relationship(uid, other)
            a, c = pair(uid, other)
            with db:
                if op == "request":
                    if rel != "none":
                        raise ValueError("Draugystė arba užklausa jau yra.")
                    if len(related(uid)) >= 100 or len(related(other)) >= 100:
                        raise ValueError("Pasiektas draugų ir užklausų limitas.")
                    db.execute("INSERT INTO karma_friends VALUES(?,?,?,0)", (a, c, uid))
                elif op == "accept":
                    if rel != "incoming":
                        raise ValueError("Nėra gautos užklausos.")
                    db.execute("UPDATE karma_friends SET accepted=1 WHERE a=? AND b=?", (a, c))
                elif op == "remove":
                    if rel == "none":
                        raise ValueError("Ryšys nerastas.")
                    db.execute("DELETE FROM karma_friends WHERE a=? AND b=?", (a, c))
                    db.execute(
                        "DELETE FROM karma_invites WHERE (sender=? AND recipient=?) OR (sender=? AND recipient=?)",
                        (uid, other, other, uid),
                    )
                else:
                    code = b.get("room")
                    if rel != "friend" or not isinstance(code, str) or not valid_room(code, uid):
                        raise ValueError("Pakviesti galima tik draugą iš laisvo paprasto kambario.")
                    if any(p.get("uid") == other for p in ROOMS[code]["players"]):
                        raise ValueError("Draugas jau kambaryje.")
                    t = int(time.time())
                    db.execute("DELETE FROM karma_invites WHERE expires<=?", (t,))
                    if db.execute(
                        "SELECT 1 FROM karma_invites WHERE sender=? AND recipient=? AND room=?",
                        (uid, other, code),
                    ).fetchone():
                        raise ValueError("Pakvietimas jau išsiųstas.")
                    if (
                        db.execute("SELECT COUNT(*) FROM karma_invites WHERE sender=?", (uid,)).fetchone()[
                            0
                        ]
                        >= 20
                    ):
                        raise ValueError("Per daug aktyvių pakvietimų.")
                    db.execute(
                        "INSERT INTO karma_invites VALUES(?,?,?,?,?)",
                        (secrets.token_hex(12), uid, other, code, t + 120),
                    )
            return ac.respond(snapshot(uid))
        if op in ("join_invite", "decline_invite"):
            if not isinstance(other, str):
                raise ValueError("Pakvietimas nerastas.")
            r = db.execute(
                "SELECT sender,room,expires FROM karma_invites WHERE id=? AND recipient=?", (other, uid)
            ).fetchone()
            if not r or r[2] <= time.time():
                raise ValueError("Pakvietimas nebegalioja.")
            if op == "join_invite":
                if relationship(uid, r[0]) != "friend" or not valid_room(r[1], r[0]):
                    raise ValueError("Kambarys nebeprieinamas.")
                if ac.rank_id(uid) in QUEUE or any(
                    x["phase"] in ("lobby", "playing")
                    and (
                        ac.rank_id(uid) in x.get("autoAccounts", set())
                        or any(p.get("uid") == uid for p in x["players"])
                    )
                    for x in ROOMS.values()
                ):
                    raise ValueError("Pirmiausia užbaik aktyvią partiją arba paiešką.")
            with db:
                db.execute("DELETE FROM karma_invites WHERE id=?", (other,))
            return ac.respond({"room": r[1]} if op == "join_invite" else snapshot(uid))
        raise ValueError("Neleistinas veiksmas.")
    except (ValueError, TypeError, AttributeError, KeyError) as e:
        return ac.fail(str(e)[:120])


def routes(app):
    app.router.add_post("/api/social", handler)
