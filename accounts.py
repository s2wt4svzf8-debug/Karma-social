"""KARMA account beta. The game server owns the wallet and match results."""

import datetime
import karma_pass
import asyncio, base64, hashlib, hmac, json, os, re, secrets, time
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import urlencode
from aiohttp import web, ClientSession, ClientTimeout

CAT = json.loads(Path(__file__).with_name("account_catalog.json").read_text())
COOKIE = "karma_session"
FLOW = "karma_oauth_verifier"
TTL = 30 * 86400
DB = None
LIMITS = defaultdict(deque)
SUPA = os.getenv("KARMA_SUPABASE_URL", "").rstrip("/")
SUPA_KEY = os.getenv("KARMA_SUPABASE_ANON_KEY", "")
PUBLIC_URL = os.getenv("KARMA_PUBLIC_URL", "").rstrip("/")
PROVIDERS = (
    {x.strip() for x in os.getenv("KARMA_OAUTH_PROVIDERS", "").split(",")} & {"google", "apple"}
    if SUPA.startswith("https://") and SUPA_KEY and PUBLIC_URL.startswith("https://")
    else set()
)


def init(db):
    global DB
    DB = db
    if db is None:
        return
    db.executescript("""CREATE TABLE IF NOT EXISTS karma_users(id TEXT PRIMARY KEY, email TEXT UNIQUE, password TEXT, external_id TEXT UNIQUE, profile TEXT NOT NULL, bank INTEGER NOT NULL CHECK(bank>=0), credits INTEGER NOT NULL CHECK(credits>=0));
    CREATE TABLE IF NOT EXISTS karma_sessions(digest TEXT PRIMARY KEY, user_id TEXT NOT NULL, expires INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS karma_daily(user_id TEXT NOT NULL,day TEXT NOT NULL,state TEXT NOT NULL,PRIMARY KEY(user_id,day));
    CREATE TABLE IF NOT EXISTS karma_stakes(match_id TEXT PRIMARY KEY,user_id TEXT NOT NULL,stake INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS karma_admin_audit(id INTEGER PRIMARY KEY, user_id TEXT NOT NULL, created INTEGER NOT NULL, bank INTEGER NOT NULL, credits INTEGER NOT NULL, skin TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS karma_matches(match_id TEXT NOT NULL,user_id TEXT NOT NULL, xp INTEGER NOT NULL,PRIMARY KEY(match_id,user_id));""")
    import redeem

    redeem.init(db)
    # Rooms are RAM-only. Refund abandoned unsettled stakes on server restart.
    with db:
        for match_id, uid, stake in db.execute(
            "SELECT match_id,user_id,stake FROM karma_stakes"
        ).fetchall():
            db.execute("UPDATE karma_users SET bank=bank+? WHERE id=?", (stake, uid))
        db.execute("DELETE FROM karma_stakes")


def fresh(name="Žaidėjas"):
    return dict(
        name=name,
        avatar="🃏",
        xp=0,
        stats=dict(
            matches=0,
            wins=0,
            places=[0] * 4,
            streak=0,
            bestStreak=0,
            burns=0,
            special2=0,
            special3=0,
            special10=0,
            forfeits=0,
            peakBank=25000,
            totalProfit=0,
        ),
        history=[],
        unlocked=[],
        purchasedSkins=[],
        cosmetics=dict(frame="classic", back="navy", table="classic", title="none"),
    )


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def rank_id(uid):
    return "acct:" + uid


QUESTS = {"matches": (2, 60), "special": (3, 40), "burns": (2, 70), "wins": (1, 100)}


def daily(uid):
    day = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    r = DB.execute("SELECT state FROM karma_daily WHERE user_id=? AND day=?", (uid, day)).fetchone()
    return json.loads(r[0]) if r else dict(day=day, progress={k: 0 for k in QUESTS}, claimed=[])


def write_daily(uid, d):
    DB.execute(
        "INSERT INTO karma_daily VALUES(?,?,?) ON CONFLICT(user_id,day) DO UPDATE SET state=excluded.state",
        (uid, d["day"], json.dumps(d)),
    )


def user(uid):
    if not uid or DB is None:
        return None
    r = DB.execute(
        "SELECT id,email,external_id,profile,bank,credits FROM karma_users WHERE id=?", (uid,)
    ).fetchone()
    if not r:
        return None
    return dict(
        id=r[0],
        email=r[1],
        method="social" if r[2] else "email",
        profile=json.loads(r[3]),
        wallet=dict(bank=r[4], credits=r[5]),
        daily=daily(uid),
    )


def identity(request):
    token = request.cookies.get(COOKIE, "")
    if DB is None or not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        return None
    r = DB.execute(
        "SELECT user_id FROM karma_sessions WHERE digest=? AND expires>?", (digest(token), int(time.time()))
    ).fetchone()
    return r[0] if r else None


def secure(request):
    return (
        request.secure
        or PUBLIC_URL.startswith("https://")
        or request.headers.get("X-Forwarded-Proto") == "https"
    )


def session(request, uid, response):
    token = secrets.token_urlsafe(32)
    with DB:
        DB.execute(
            "DELETE FROM karma_sessions WHERE expires<=? OR digest=?",
            (int(time.time()), digest(request.cookies.get(COOKIE, ""))),
        )
        DB.execute("INSERT INTO karma_sessions VALUES(?,?,?)", (digest(token), uid, int(time.time()) + TTL))
    response.set_cookie(
        COOKIE, token, max_age=TTL, httponly=True, secure=secure(request), samesite="Lax", path="/"
    )
    return response


def respond(data, status=200):
    return web.json_response(data, status=status, headers={"Cache-Control": "no-store"})


def fail(msg, status=400):
    return respond({"error": msg}, status)


def guard(request):
    if DB is None:
        raise web.HTTPServiceUnavailable(text="Accounts DB unavailable")
    origin = request.headers.get("Origin")
    expected = PUBLIC_URL or f"{'https' if secure(request) else request.scheme}://{request.host}"
    if origin and origin != expected:
        raise web.HTTPForbidden(text="Origin mismatch")
    if request.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site"):
        raise web.HTTPForbidden(text="Cross-origin request")


def limit(request):
    # Global + per peer limit; a proxy may share the peer address.
    t = time.monotonic()
    k = request.remote or "unknown"
    for key, maxn in [(k, 30), ("global", 150)]:
        q = LIMITS[key]
        while q and t - q[0] > 60:
            q.popleft()
        if len(q) >= maxn:
            return False
    LIMITS[k].append(t)
    LIMITS["global"].append(t)
    if len(LIMITS) > 2000:
        for k, q in list(LIMITS.items()):
            if not q or t - q[-1] > 60:
                LIMITS.pop(k, None)
    return True


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return (
        salt
        + ":"
        + hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1, dklen=32).hex()
    )


def name_ok(n):
    return isinstance(n, str) and 2 <= len(n) <= 16 and all(c.isalnum() or c in " _.-" for c in n)


async def credentials(request):
    guard(request)
    if not limit(request):
        return fail("Per daug bandymų. Pabandyk vėliau.", 429)
    try:
        b = await request.json()
        email = b.get("email", "").strip().lower()
        pw = b.get("password", "")
        name = b.get("name", "").strip()
        if (
            len(email) > 254
            or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)
            or not isinstance(pw, str)
            or not 10 <= len(pw) <= 128
        ):
            return fail("Įvesk el. paštą ir 10–128 simbolių slaptažodį.")
    except (ValueError, TypeError, AttributeError):
        return fail("Neteisingi duomenys.")
    if request.path.endswith("/register"):
        if not name_ok(name):
            return fail("Slapyvardis: 2–16 raidžių arba skaičių.")
        hashed = await asyncio.to_thread(password_hash, pw)
        uid = secrets.token_hex(12)
        try:
            with DB:
                DB.execute(
                    "INSERT INTO karma_users VALUES(?,?,?,NULL,?,25000,10)",
                    (uid, email, hashed, json.dumps(fresh(name), ensure_ascii=False)),
                )
                if b.get("referral"):
                    from competitive import register_referral

                    register_referral(DB, uid, b["referral"])
        except ValueError as exc:
            return fail(str(exc))
        except __import__("sqlite3").IntegrityError:
            return fail("Paskyros sukurti nepavyko. Jei jau turi paskyrą, prisijunk.", 409)
    else:
        row = DB.execute("SELECT id,password FROM karma_users WHERE email=?", (email,)).fetchone()
        stored = row[1] if row and row[1] else "0" * 32 + ":" + "0" * 64
        got = await asyncio.to_thread(password_hash, pw, stored.split(":")[0])
        if not row or not row[1] or not hmac.compare_digest(stored, got):
            return fail("Neteisingi prisijungimo duomenys.", 401)
        uid = row[0]
    return session(request, uid, respond({"account": user(uid)}))


def is_admin(uid):
    return bool(
        uid
        and uid
        in {
            x.strip().lower()
            for x in os.getenv("KARMA_ADMIN_IDS", "").split(",")
            if re.fullmatch(r"[0-9a-fA-F]{24}", x.strip())
        }
    )


async def me(request):
    guard(request)
    uid = identity(request)
    allowed = is_admin(uid)
    return respond(
        {
            "account": user(uid),
            "providers": sorted(PROVIDERS),
            "admin": allowed,
            "adminItems": [{"id": i, "title": CAT["store"][i].get("title", i)} for i in CAT["store"]]
            if allowed
            else [],
        }
    )


async def admin_grant(request):
    guard(request)
    uid = identity(request)
    if not is_admin(uid):
        return fail("Prieiga negalima.", 403)
    if not limit(request):
        return fail("Per daug bandymų.", 429)
    try:
        b = await request.json()
        bank = b.get("bank", 0)
        credits = b.get("credits", 0)
        skin = b.get("skin", "")
        if (
            type(bank) is not int
            or not 0 <= bank <= 1000000
            or type(credits) is not int
            or not 0 <= credits <= 10000
            or not isinstance(skin, str)
            or (skin and skin != "all" and skin not in CAT["store"])
            or not (bank or credits or skin)
        ):
            return fail("Neteisingi duomenys.")
        a = user(uid)
        if not a:
            return fail("Paskyra nerasta.", 403)
        if a["wallet"]["bank"] + bank > 1000000000 or a["wallet"]["credits"] + credits > 1000000:
            return fail("Pasiekta balanso riba.")
        p = a["profile"]
        with DB:
            DB.execute(
                "UPDATE karma_users SET bank=bank+?,credits=credits+? WHERE id=?", (bank, credits, uid)
            )
            for i in list(CAT["store"]) if skin == "all" else [skin] if skin else []:
                if i not in p["purchasedSkins"]:
                    p["purchasedSkins"].append(i)
            write_profile(uid, p)
            DB.execute(
                "INSERT INTO karma_admin_audit(user_id,created,bank,credits,skin) VALUES(?,?,?,?,?)",
                (uid, int(time.time()), bank, credits, skin),
            )
        return respond({"account": user(uid)})
    except (ValueError, TypeError, AttributeError):
        return fail("Neteisingi duomenys.")


async def logout(request):
    guard(request)
    with DB:
        DB.execute("DELETE FROM karma_sessions WHERE digest=?", (digest(request.cookies.get(COOKIE, "")),))
    r = respond({"ok": True})
    r.del_cookie(COOKIE, path="/")
    return r


def level(xp):
    n = 1
    while n < 500 and xp >= 100 + (n - 1) * 40:
        xp -= 100 + (n - 1) * 40
        n += 1
    return n


def title_owned(p, v):
    item = CAT["titles"].get(v) if isinstance(v, str) else None
    if isinstance(v, str) and v.startswith("pass-"):
        return v in p.get("passTitles", [])
    if v == "season-gold":
        return v in p.get("seasonTitles", [])
    return bool(
        item
        and level(p["xp"]) >= item["level"]
        and (not item.get("achievement") or item["achievement"] in p.get("unlocked", []))
    )


def offer_day():
    return int(time.time() // 86400)


def offer_ids(day):
    ids = CAT["offer_ids"]
    return [ids[(day * 2) % len(ids)], ids[(day * 2 + 1) % len(ids)]]


def purchase_price(item_id, item, quote):
    if quote is None:
        return item["price"]
    if (
        type(quote) is not int
        or quote != offer_day()
        or item_id not in offer_ids(quote)
        or item.get("currency") != "bank"
    ):
        raise ValueError("Pasiūlymas pasikeitė. Atnaujink parduotuvę.")
    return item["price"] * 7 // 10


def owned(p, t, v):
    if t == "title":
        return title_owned(p, v)
    if any(
        x["type"] == t and x["value"] == v and x["id"] in p.get("purchasedSkins", [])
        for x in karma_pass.C["items"]
    ):
        return True
    if {"frame": "classic", "back": "navy", "table": "classic"}.get(t) == v:
        return True
    return any(
        x["type"] == t and x["value"] == v and level(p["xp"]) >= x["level"] for x in CAT["rewards"].values()
    ) or any(
        x["type"] == t and x["value"] == v and i in p["purchasedSkins"] for i, x in {**CAT["store"], **CAT.get("case_items", {})}.items()
    )



# Case progression uses only server-settled free solo games. No client supplied
# progress, price, odds or reward. Existing accounts start at zero on migration.
CASE_RARITIES = {"classic": ("Common", "Rare"), "royal": ("Epic",),
                 "legendary": ("Legendary",), "joker": ("Mythic",)}


def case_progress(p):
    week = (int(time.time()) + 3 * 86400) // 604800
    raw = p.get("caseProgress", {})
    same = raw.get("week") == week
    def n(key):
        value = raw.get(key, 0)
        return min(1000000, max(0, value)) if type(value) is int else 0
    return dict(week=week, matches=n("matches") if same else 0,
                wins=n("wins") if same else 0, totalWins=n("totalWins"),
                classic=same and raw.get("classic") is True,
                royal=same and raw.get("royal") is True,
                legendary=n("legendary"), joker=n("joker"))


def record_case_match(p, place):
    c = case_progress(p)
    c["matches"] = min(1000000, c["matches"] + 1)
    if place == 1:
        c["wins"] = min(1000000, c["wins"] + 1)
        c["totalWins"] = min(1000000, c["totalWins"] + 1)
    p["caseProgress"] = c


def claim_case(p, case_id):
    if not isinstance(case_id, str) or case_id not in CASE_RARITIES:
        raise ValueError("Nežinoma skrynia.")
    c = case_progress(p)
    ready = {"classic": c["matches"] >= 10 and not c["classic"],
             "royal": c["wins"] >= 5 and not c["royal"],
             "legendary": c["totalWins"] // 25 > c["legendary"],
             "joker": c["totalWins"] // 50 > c["joker"]}[case_id]
    if not ready:
        raise ValueError("Skrynia dar neatrakinta arba atidaryta.")
    pool = [dict(x, id=i) for i, x in CAT["case_items"].items() if x["case"] == case_id]
    pool += [dict(x, id=i) for i, x in CAT["store"].items()
             if x["type"] in ("back", "table", "frame") and x["rarity"] in CASE_RARITIES[case_id]]
    pool = [x for x in pool if not owned(p, x["type"], x["value"])]
    if not pool:
        raise ValueError("Visi skrynios daiktai jau surinkti.")
    item = secrets.choice(pool)
    if case_id in ("classic", "royal"):
        c[case_id] = True
    else:
        c[case_id] += 1
    p["caseProgress"] = c
    p["purchasedSkins"].append(item["id"])
    return item

def write_profile(uid, p):
    DB.execute("UPDATE karma_users SET profile=? WHERE id=?", (json.dumps(p, ensure_ascii=False), uid))


async def change(request):
    guard(request)
    uid = identity(request)
    if not uid:
        return fail("Prisijunk prie paskyros.", 401)
    try:
        b = await request.json()
        op = b.get("op")
        a = user(uid)
        p = a["profile"]
        case_reward = None
        with DB:
            if op == "name":
                n = b.get("value", "")
                n = n.strip() if isinstance(n, str) else None
                if not name_ok(n):
                    raise ValueError("Neteisingas slapyvardis.")
                p["name"] = n
            elif op == "avatar":
                v = b.get("value")
                req = CAT["avatars"].get(v, 9999)
                if (v == "A09" and v not in p.get("passAvatars", [])) or (
                    v != "A09" and level(p["xp"]) < req
                ):
                    raise ValueError("Avataras dar neatrakintas.")
                p["avatar"] = v
            elif op == "equip":
                t, v = b.get("type"), b.get("value")
                if t not in ("frame", "back", "table", "title") or not owned(p, t, v):
                    raise ValueError("Skinas dar neatrakintas.")
                p["cosmetics"][t] = v
            elif op == "claim":
                q = b.get("id")
                d = daily(uid)
                if q not in QUESTS or q in d["claimed"] or d["progress"][q] < QUESTS[q][0]:
                    raise ValueError("Užduotis dar neįvykdyta arba atsiimta.")
                p["xp"] += QUESTS[q][1]
                d["claimed"].append(q)
                write_daily(uid, d)
                achievements(p)
            elif op == "pass_claim":
                reward = karma_pass.claim(p, b)
                if reward["type"] == "bank":
                    DB.execute("UPDATE karma_users SET bank=bank+? WHERE id=?", (reward["value"], uid))
                elif reward["type"] == "credits":
                    DB.execute(
                        "UPDATE karma_users SET credits=credits+? WHERE id=?", (reward["value"], uid)
                    )
            elif op == "pass_admin":
                if not is_admin(uid):
                    return fail("Prieiga negalima.", 403)
                karma_pass.activate(p, b)
                DB.execute(
                    "INSERT INTO karma_admin_audit(user_id,created,bank,credits,skin) VALUES(?,?,?,?,?)",
                    (uid, int(time.time()), 0, 0, "pass-premium"),
                )
            elif op == "case_open":
                case_reward = claim_case(p, b.get("id"))
            elif op == "buy":
                item = CAT["store"].get(b.get("id"))
                if not item or owned(p, item["type"], item["value"]):
                    raise ValueError("Skinas neprieinamas arba jau įsigytas.")
                price = purchase_price(b["id"], item, b.get("offerDay"))
                if item.get("currency") == "bank":
                    if (
                        DB.execute(
                            "UPDATE karma_users SET bank=bank-? WHERE id=? AND bank>=?", (price, uid, price)
                        ).rowcount
                        != 1
                    ):
                        raise ValueError("Nepakanka žetonų")
                else:
                    debit(uid, price, commit=False)
                p["purchasedSkins"].append(b["id"])
                p["cosmetics"][item["type"]] = item["value"]
            else:
                raise ValueError("Neleistinas veiksmas.")
            write_profile(uid, p)
        return respond({"account": user(uid), **({"caseReward": case_reward} if case_reward else {})})
    except (ValueError, TypeError, AttributeError, KeyError) as e:
        return fail(str(e)[:100])


def debit(uid, cost, commit=True):
    cur = DB.execute(
        "UPDATE karma_users SET credits=credits-? WHERE id=? AND credits>=?", (cost, uid, cost)
    )
    if cur.rowcount != 1:
        if commit:
            DB.rollback()
        raise ValueError("Nepakanka kreditų")
    if commit:
        DB.commit()
    return user(uid)["wallet"]["credits"]


def achievements(p):
    s = p["stats"]
    tests = {
        "first": s["wins"] >= 1,
        "five": s["matches"] >= 5,
        "streak": s["bestStreak"] >= 3,
        "ten": s["special10"] >= 10,
        "burn": s["burns"] >= 10,
        "veteran": s["matches"] >= 25,
        "champ": s["wins"] >= 25,
        "first-five": s["matches"] >= 10,
        "fifty-games": s["matches"] >= 50,
        "hundred-games": s["matches"] >= 100,
        "two-wins": s["wins"] >= 5,
        "ten-wins": s["wins"] >= 10,
        "fifty-wins": s["wins"] >= 50,
        "streak-five": s["bestStreak"] >= 5,
        "streak-ten": s["bestStreak"] >= 10,
        "twos": s["special2"] >= 20,
        "threes": s["special3"] >= 20,
        "tens-fifty": s["special10"] >= 50,
        "burn-fifty": s["burns"] >= 50,
        "all-places": all(s["places"]),
        "runner-up": s["places"][1] >= 10,
        "stayer": s["matches"] >= 250,
    }
    p["unlocked"] = [k for k, v in tests.items() if v]
    for lv, skin in [(10, "back-ruby"), (20, "table-forest")]:
        if level(p["xp"]) >= lv and skin not in p["purchasedSkins"]:
            p["purchasedSkins"].append(skin)


def stake_start(uid, match_id, stake):
    with DB:
        if (
            DB.execute(
                "UPDATE karma_users SET bank=bank-? WHERE id=? AND bank>=?", (stake, uid, stake)
            ).rowcount
            != 1
        ):
            raise ValueError("Nepakanka žetonų")
        DB.execute("INSERT INTO karma_stakes VALUES(?,?,?)", (match_id, uid, stake))


def stake_payout(stake, players, place):
    """Same whole-token allocation as the RC1 client (largest remainder)."""
    weights = {2: [200, 0], 3: [180, 120, 0], 4: [170, 120, 110, 0]}[players]
    parts = [divmod(stake * w, 100) for w in weights]
    values = [amount for amount, _ in parts]
    missing = stake * players - sum(values)
    for i in sorted(range(players), key=lambda i: (-parts[i][1], i))[:missing]:
        values[i] += 1
    return values[place - 1]


def settle(room):
    if DB is None or room.get("accountSettled") or room["phase"] != "finished":
        return
    results = {}
    bank_results = {}
    ranked = room["rules"].get("ranked", False)
    with DB:
        for place, i in enumerate(room["order"], 1):
            q = room["players"][i]
            uid = q.get("uid")
            a = user(uid)
            if not a:
                continue
            old = DB.execute(
                "SELECT xp FROM karma_matches WHERE match_id=? AND user_id=?", (room["matchId"], uid)
            ).fetchone()
            if old:
                results[i] = old[0]
                continue
            p = a["profile"]
            s = p["stats"]
            gained = 0
            forfeit = i in room.get("forfeits", [])
            if not ranked:
                s["matches"] += 1
                s["places"][place - 1] += 1
                if place == 1 and not forfeit:
                    s["wins"] += 1
                    s["streak"] += 1
                    s["bestStreak"] = max(s["bestStreak"], s["streak"])
                else:
                    s["streak"] = 0
                if forfeit:
                    s["forfeits"] += 1
                for k, v in q.get("accountRound", {}).items():
                    s[k] += v
                if not forfeit:
                    gained = (
                        20 + [50, 30, 15, 0][place - 1] + (40 if place == 1 and s["streak"] == 3 else 0)
                    )
                p["xp"] += gained
                stake = room["rules"].get("stake", 0)
                payout = 0
                if stake:
                    reserved = DB.execute(
                        "SELECT stake FROM karma_stakes WHERE match_id=? AND user_id=?",
                        (room["matchId"], uid),
                    ).fetchone()
                    if not reserved:
                        raise ValueError("Missing stake reservation")
                    payout = 0 if forfeit else stake_payout(stake, len(room["players"]), place)
                    DB.execute("UPDATE karma_users SET bank=bank+? WHERE id=?", (payout, uid))
                    DB.execute("DELETE FROM karma_stakes WHERE match_id=?", (room["matchId"],))
                    bank_results[i] = payout - stake
                    s["totalProfit"] += payout - stake
                    s["peakBank"] = max(s["peakBank"], user(uid)["wallet"]["bank"])
                achievements(p)
                if not forfeit and room["rules"].get("solo") and not stake:
                    record_case_match(p, place)
                if not forfeit:
                    d = daily(uid)
                    round_ = q.get("accountRound", {})
                    increments = {
                        "matches": 1,
                        "wins": int(place == 1),
                        "special": sum(round_.get(k, 0) for k in ("special2", "special3", "special10")),
                        "burns": round_.get("burns", 0),
                    }
                    for k, v in increments.items():
                        d["progress"][k] = min(QUESTS[k][0], d["progress"][k] + v)
                    write_daily(uid, d)
            if not forfeit:
                karma_pass.earn(p, place, ranked)
            p["history"] = [
                dict(
                    rank=place,
                    players=len(room["players"]),
                    mode="ranked"
                    if ranked
                    else (
                        "stake"
                        if room["rules"].get("stake")
                        else "free"
                        if room["rules"].get("solo")
                        else "online"
                    ),
                    stake=room["rules"].get("stake", 0),
                    payout=0 if ranked else payout,
                    time=int(time.time() * 1000),
                )
            ] + p["history"][:19]
            write_profile(uid, p)
            DB.execute("INSERT INTO karma_matches VALUES(?,?,?)", (room["matchId"], uid, gained))
            results[i] = gained
    room["accountResults"] = results
    room["bankResults"] = bank_results
    room["accountSettled"] = True


async def oauth_start(request):
    guard(request)
    provider = request.match_info["provider"]
    if provider not in PROVIDERS:
        return fail("Šis prisijungimas dar nesukonfigūruotas.", 503)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    url = (
        SUPA
        + "/auth/v1/authorize?"
        + urlencode(
            dict(
                provider=provider,
                redirect_to=PUBLIC_URL + "/api/accounts/oauth/callback",
                code_challenge=challenge,
                code_challenge_method="s256",
            )
        )
    )
    r = web.HTTPFound(url)
    r.set_cookie(
        FLOW,
        verifier,
        max_age=600,
        httponly=True,
        secure=True,
        samesite="Lax",
        path="/api/accounts/oauth/callback",
    )
    return r


async def oauth_callback(request):
    if DB is None or not PROVIDERS:
        return web.HTTPFound("/?account_error=1")
    verifier = request.cookies.get(FLOW, "")
    code = request.query.get("code", "")
    try:
        if not verifier or not code:
            raise ValueError()
        async with ClientSession(timeout=ClientTimeout(total=15)) as http:
            async with http.post(
                SUPA + "/auth/v1/token?grant_type=pkce",
                headers={"apikey": SUPA_KEY},
                json={"auth_code": code, "code_verifier": verifier},
            ) as r:
                if r.status != 200:
                    raise ValueError()
                data = await r.json()
                u = data["user"]
                external = u["id"]
        if not isinstance(external, str) or not re.fullmatch(r"[a-fA-F0-9-]{36}", external):
            raise ValueError()
        row = DB.execute("SELECT id FROM karma_users WHERE external_id=?", (external,)).fetchone()
        uid = row[0] if row else secrets.token_hex(12)
        if not row:
            with DB:
                DB.execute(
                    "INSERT INTO karma_users VALUES(?,NULL,NULL,?,?,25000,10)",
                    (uid, external, json.dumps(fresh(), ensure_ascii=False)),
                )
        result = session(request, uid, web.HTTPFound("/?account_ok=1"))
    except Exception:
        result = web.HTTPFound("/?account_error=1")
    result.del_cookie(FLOW, path="/api/accounts/oauth/callback")
    result.headers["Cache-Control"] = "no-store"
    return result


def routes(app):
    import redeem

    app.router.add_post("/api/accounts/codes", redeem.endpoint)
    app.router.add_post("/api/accounts/me", me)
    app.router.add_post("/api/accounts/admin-grant", admin_grant)
    app.router.add_post("/api/accounts/register", credentials)
    app.router.add_post("/api/accounts/login", credentials)
    app.router.add_post("/api/accounts/logout", logout)
    app.router.add_post("/api/accounts/change", change)
    app.router.add_get("/api/accounts/oauth/callback", oauth_callback)
    app.router.add_get("/api/accounts/oauth/{provider}", oauth_start)
