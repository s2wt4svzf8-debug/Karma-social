"""One-use promotional codes, personal aliases for the existing referral ledger."""

import re, time, json, sqlite3
import accounts as ac
import competitive as co

CODE = re.compile(r"[A-Z0-9_-]{4,20}")
ANS = [0, 1, 1, 0, 2, 1]
EXTRA = {
    "avatar:A09": "Royal Joker · avataras",
    "title:pass-legacy": "LEGACY KEEPER · titulas",
    "title:pass-royal": "ROYAL JOKER · titulas",
}


def init(db):
    if db is not None:
        db.executescript(
            """CREATE TABLE IF NOT EXISTS karma_codes(code TEXT PRIMARY KEY, owner TEXT UNIQUE, reward TEXT, expires INTEGER, max_uses INTEGER); CREATE TABLE IF NOT EXISTS karma_code_uses(code TEXT NOT NULL,uid TEXT NOT NULL,PRIMARY KEY(code,uid));"""
        )


def normalize(raw):
    if not isinstance(raw, str) or not CODE.fullmatch(raw.strip().upper()):
        raise ValueError("Kodas: 4–20 A–Z, 0–9, _ arba - simbolių.")
    return raw.strip().upper()


def inviter(db, raw):
    if not isinstance(raw, str):
        return None
    row = db.execute(
        "SELECT owner FROM karma_codes WHERE code=? AND owner IS NOT NULL", (raw.strip().upper(),)
    ).fetchone()
    return row[0] if row else None


def state(uid):
    db = ac.DB
    r = db.execute("SELECT code FROM karma_codes WHERE owner=?", (uid,)).fetchone()
    ref = co.referral_state(uid)
    return dict(
        code=r[0] if r else "",
        invited=ref["invited"],
        rewarded=ref["rewarded"],
        reward=co.REWARD,
        limit=ref["limit"],
        tutorial=bool(ac.user(uid)["profile"].get("tutorialDone")),
        registered=ref["registered"],
        paid=ref["paid"],
        progress=ref["progress"],
        opponents=ref["opponents"],
        admin=ac.is_admin(uid),
        items=[{"id": i, "title": v.get("title", i)} for i, v in ac.CAT["store"].items()]
        + [{"id": i, "title": v} for i, v in EXTRA.items()]
        if ac.is_admin(uid)
        else [],
        promos=[
            dict(code=c, expires=e, maxUses=m, used=n)
            for c, e, m, n in db.execute(
                "SELECT code,expires,max_uses,(SELECT COUNT(*) FROM karma_code_uses u WHERE u.code=c.code) FROM karma_codes c WHERE owner IS NULL ORDER BY code LIMIT 100"
            )
        ]
        if ac.is_admin(uid)
        else [],
    )


def grant(uid, reward):
    a = ac.user(uid)
    p = a["profile"]
    bank = reward.get("bank", 0)
    credits = reward.get("credits", 0)
    skin = reward.get("skin", "")
    if a["wallet"]["bank"] + bank > 1000000000 or a["wallet"]["credits"] + credits > 1000000:
        raise ValueError("Pasiekta balanso riba.")
    ac.DB.execute("UPDATE karma_users SET bank=bank+?,credits=credits+? WHERE id=?", (bank, credits, uid))
    if skin in EXTRA:
        field = "passAvatars" if skin.startswith("avatar:") else "passTitles"
        value = skin.split(":", 1)[1]
        if value not in p.setdefault(field, []):
            p[field].append(value)
    elif skin and skin not in p["purchasedSkins"]:
        p["purchasedSkins"].append(skin)
    ac.write_profile(uid, p)


async def endpoint(request):
    ac.guard(request)
    uid = ac.identity(request)
    if not uid:
        return ac.fail("Prisijunk prie paskyros.", 401)
    try:
        b = await request.json()
        op = b.get("op", "state")
        db = ac.DB
        if op != "state" and not ac.limit(request):
            return ac.fail("Per daug bandymų.", 429)
        with db:
            if op == "state":
                pass
            elif op == "create":
                c = normalize(b.get("code"))
                db.execute("INSERT INTO karma_codes VALUES(?,?,NULL,NULL,NULL)", (c, uid))
            elif op == "promo":
                if not ac.is_admin(uid):
                    return ac.fail("Prieiga negalima.", 403)
                c = normalize(b.get("code"))
                bank = b.get("bank", 0)
                credits = b.get("credits", 0)
                skin = b.get("skin", "")
                days = b.get("days")
                uses = b.get("uses")
                if (
                    any(
                        type(v) is not int or not lo <= v <= hi
                        for v, lo, hi in [
                            (bank, 0, 100000),
                            (credits, 0, 100),
                            (days, 1, 365),
                            (uses, 1, 100000),
                        ]
                    )
                    or not isinstance(skin, str)
                    or (skin and skin not in ac.CAT["store"] and skin not in EXTRA)
                    or not (bank or credits or skin)
                ):
                    raise ValueError("Neteisingi apdovanojimai arba limitai.")
                db.execute(
                    "INSERT INTO karma_codes VALUES(?,NULL,?,?,?)",
                    (
                        c,
                        json.dumps(dict(bank=bank, credits=credits, skin=skin)),
                        int(time.time()) + days * 86400,
                        uses,
                    ),
                )
            elif op == "redeem":
                c = normalize(b.get("code"))
                row = db.execute(
                    "SELECT owner,reward,expires,max_uses FROM karma_codes WHERE code=?", (c,)
                ).fetchone()
                if not row:
                    raise ValueError("Kodas nerastas.")
                if row[0]:
                    if row[0] == uid:
                        raise ValueError("Savo kodo naudoti negalima.")
                    p = ac.user(uid)["profile"]
                    rank = db.execute(
                        "SELECT played FROM rank_players WHERE account=?", (ac.rank_id(uid),)
                    ).fetchone()
                    if (
                        p["stats"]["matches"]
                        or (rank and rank[0])
                        or db.execute("SELECT 1 FROM karma_referrals WHERE invitee=?", (uid,)).fetchone()
                    ):
                        raise ValueError("Pakvietimo kodas skirtas naujam žaidėjui prieš pirmą partiją.")
                    co.register_referral(db, uid, row[0])
                else:
                    if (
                        row[2] <= time.time()
                        or db.execute("SELECT COUNT(*) FROM karma_code_uses WHERE code=?", (c,)).fetchone()[
                            0
                        ]
                        >= row[3]
                    ):
                        raise ValueError("Kodas nebegalioja arba limitas pasiektas.")
                    db.execute("INSERT INTO karma_code_uses VALUES(?,?)", (c, uid))
                    grant(uid, json.loads(row[1]))
            elif op == "tutorial":
                if (
                    not isinstance(b.get("answers"), list)
                    or any(type(x) is not int for x in b["answers"])
                    or b["answers"] != ANS
                ):
                    raise ValueError("Užbaik visas mokymo užduotis.")
                p = ac.user(uid)["profile"]
                if not p.get("tutorialDone"):
                    p["tutorialDone"] = True
                    ac.write_profile(uid, p)
                    grant(uid, {"bank": 1000})
            else:
                raise ValueError("Neleistinas veiksmas.")
        return ac.respond({"state": state(uid), "account": ac.user(uid)})
    except sqlite3.IntegrityError:
        return ac.fail("Kodas jau naudojamas arba jau turi savo kodą.", 409)
    except (ValueError, TypeError, AttributeError, KeyError) as e:
        return ac.fail(str(e)[:150])
