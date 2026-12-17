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
    "laugh": "Juokas",
    "cool": "Kietas",
    "move": "Geras ėjimas!",
    "nice": "Puiku!",
    "smug": "Pasitikėjimas",
    "clap": "Plojimai",
    "thanks": "Ačiū!",
    "love": "Meilė",
    "kiss": "Bučinys",
    "gift": "Dovana",
    "wow": "Nuostaba",
    "tearlaugh": "Juokas iki ašarų",
    "angry": "Pyktis",
    "sad": "Liūdesys",
    "oops": "Ups!",
    "think": "Mąstau",
    "luck": "Sėkmės!",
    "gg": "Gera partija!",
    "special2": "Specialioji korta 2",
    "special3": "Specialioji korta 3",
    "special10": "Specialioji korta 10",
    "sleepy": "Mieguistas",
    "nervous": "Nerimas",
    "cheer": "Valio!",
    "fire": "Liepsna"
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


def card_summary(uid, p, r, friend):
    d = {
        "id": uid,
        "name": p["name"],
        "avatar": p["avatar"],
        "level": ac.level(p["xp"]),
        "rp": r[0],
        "rankPlayed": r[1],
        "rankWins": r[2],
    }
    if friend:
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
    # Expiry is enforced here and at acceptance. The invite write path
    # already removes expired rows, so polling never needs a transaction.
    friends, incoming, outgoing, invites = [], [], [], []
    accepted_players = {}
    rows = ac.DB.execute("""
        SELECT u.id, f.sender, f.accepted, u.profile, r.points, r.played, r.wins
        FROM karma_friends f
        JOIN karma_users u ON u.id = CASE WHEN f.a = ? THEN f.b ELSE f.a END
        LEFT JOIN rank_players r ON r.account = (? || u.id)
        WHERE f.a = ? OR f.b = ?
    """, (uid, ac.rank_id(""), uid, uid))
    for other, sender, accepted, raw, rp, played, wins in rows:
        player = card_summary(other, json.loads(raw), (rp or 0, played or 0, wins or 0), accepted)
        if accepted:
            accepted_players[other] = player
            friends.append(player)
        else:
            (outgoing if sender == uid else incoming).append(player)
    if accepted_players:
        for i, sender, code, expires in ac.DB.execute(
            "SELECT id,sender,room,expires FROM karma_invites WHERE recipient=? AND expires>?", (uid, t)
        ):
            if sender in accepted_players and valid_room(code, sender):
                invites.append({"id": i, "sender": accepted_players[sender], "expires": expires})
    friends.sort(key=lambda p: (not p["online"], p["name"].casefold()))
    day = rewards.day()
    gift = ac.DB.execute("SELECT last_day FROM karma_login_rewards WHERE user_id=?", (uid,)).fetchone()
    return dict(
        friends=friends,
        incoming=incoming,
        outgoing=outgoing,
        invites=invites,
        gift={"day": day, "claimed": bool(gift and gift[0] == day)},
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
            matches = {}
            for i, raw in rows:
                profile = json.loads(raw)
                if i != uid and (i == q or q in profile["name"].casefold()):
                    matches[i] = profile
                    if len(matches) >= 20:
                        break
            if matches:
                relations = {i: "friend" if accepted else "outgoing" if sender == uid else "incoming"
                             for i, sender, accepted in related(uid)}
                params = tuple(ac.rank_id(i) for i in matches)
                slots = ",".join("?" for _ in params)
                ranks = {k: values for k, *values in db.execute(
                    f"SELECT account,points,played,wins FROM rank_players WHERE account IN ({slots})", params)}
                for i, profile in matches.items():
                    rel = relations.get(i, "none")
                    player = card_summary(i, profile, ranks.get(ac.rank_id(i), (0,0,0)), rel == "friend")
                    results.append({**player, "relationship": rel})
            return ac.respond({"results": results})
        if op in ("request", "accept", "remove", "invite"):
            if (
                not isinstance(other, str)
                or not re.fullmatch(r"[a-f0-9]{24}", other)
                or other == uid
                or not db.execute("SELECT 1 FROM karma_users WHERE id=?", (other,)).fetchone()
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
