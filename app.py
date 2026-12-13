"""KARMA ONLINE: server-authoritative card game, in-memory rooms, virtual credits only.
Run with: python app.py (pip install -r requirements.txt)
"""

import asyncio
import json
import hashlib
import logging
import sqlite3
import os
import re
import secrets
import time
from pathlib import Path
from aiohttp import web, WSMsgType
import accounts
import rewards
import social
import competitive
import seasons

ROOT = Path(__file__).resolve().parent
VERSION = "1.1.0-rc2"
PUBLIC = ROOT / "public"
RANKS = [str(i) for i in range(2, 11)] + list("JQKA")
SUITS = "♠♥♦♣"
# Temporary prototype ledger only; paid credits require authenticated accounts and a database.
MAX_ROOMS = 200
ROOMS = {}
log = logging.getLogger(__name__)
# RANKED automatic 2–4 player matching. Queue only lives in RAM; no fake bot pairing.
RANK_QUEUE = {}  # SHA256(accountKey) -> queued browser socket
MAX_RANK_QUEUE = 300
MATCH_JOIN_TIMEOUT = 35  # Seconds to join an automatically paired lobby.
DISCONNECTED_ROOM_TTL = 1800
RECONNECT_GRACE_SECONDS = 90
# Optional hardening: comma separated full origins, e.g. https://my-site.netlify.app
# Enable on public release after account integration is verified.
REQUIRE_RANKED_ACCOUNT = os.getenv("KARMA_REQUIRE_RANKED_ACCOUNT", "0") == "1"
ALLOWED_ORIGINS = {
    o.strip().rstrip("/") for o in os.getenv("KARMA_ALLOWED_ORIGINS", "").split(",") if o.strip()
}


# KARMA Ranked beta: server-scored results with SQLite persistence.
# IMPORTANT: on Render a persistent disk/volume is required to survive redeploys.
# Account keys are bearer secrets generated in the browser; production requires real accounts.
RANK_DB = None
RANK_DB_PATH = os.getenv("KARMA_RANK_DB", str(ROOT / "karma_rank.sqlite3"))
RANK_DIVISIONS = (
    (0, "Bronza", "bronze"),
    (200, "Sidabras", "silver"),
    (400, "Auksas", "gold"),
    (600, "Smaragdas", "emerald"),
    (800, "Rubinas", "ruby"),
    (1000, "Deimantinis", "diamond"),
    (1200, "Legenda", "legend"),
)


def account_hash(account_key):
    if not isinstance(account_key, str) or re.fullmatch(r"[A-Za-z0-9_-]{40,96}", account_key) is None:
        return None
    return hashlib.sha256(account_key.encode("ascii")).hexdigest()


def init_rank_db():
    global RANK_DB
    try:
        dbpath = Path(RANK_DB_PATH)
        dbpath.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(str(dbpath), timeout=5)
        db.execute("PRAGMA busy_timeout=5000")
        db.execute(
            "CREATE TABLE IF NOT EXISTS rank_players (account TEXT PRIMARY KEY, points INTEGER NOT NULL DEFAULT 0, played INTEGER NOT NULL DEFAULT 0, wins INTEGER NOT NULL DEFAULT 0)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS ranked_results (match_id TEXT NOT NULL, account TEXT NOT NULL, PRIMARY KEY(match_id,account))"
        )
        db.commit()
        RANK_DB = db
    except (OSError, sqlite3.Error) as err:
        print("KARMA ranked DB unavailable:", err, flush=True)
        RANK_DB = None


def rating_data(key):
    return rating_for(account_hash(key))


def rating_for(account):
    if RANK_DB is None or not account:
        return {
            "supported": RANK_DB is not None,
            "authorized": False,
            "matchmaking": True,
            "points": 0,
            "played": 0,
            "wins": 0,
            "placements": 5,
            "matchSizes": [2, 3, 4],
        }
    row = RANK_DB.execute(
        "SELECT points,played,wins FROM rank_players WHERE account=?", (account,)
    ).fetchone()
    points, played, wins = row if row else (0, 0, 0)
    return {
        "supported": True,
        "authorized": True,
        "matchmaking": True,
        "points": points,
        "played": played,
        "wins": wins,
        "placements": max(0, 5 - played),
        "matchSizes": [2, 3, 4],
    }


def ranked_delta(place, num):
    return {2: (22, -17), 3: (26, 4, -18), 4: (30, 10, -10, -20)}[num][place - 1]


def settle_ranked(room):
    if (
        RANK_DB is None
        or room.get("rankedSettled")
        or room["phase"] != "finished"
        or not room["rules"].get("ranked")
    ):
        return
    room["rankedSettled"] = True
    outcomes = {}
    season = seasons.current()
    try:
        with RANK_DB:
            for i in room["order"]:
                player = room["players"][i]
                account = player.get("account")
                if not account:
                    continue
                match_id = room.get("matchId", "")
                previous = RANK_DB.execute(
                    "SELECT points,played,wins FROM rank_players WHERE account=?", (account,)
                ).fetchone() or (0, 0, 0)
                existing = RANK_DB.execute(
                    "SELECT 1 FROM ranked_results WHERE match_id=? AND account=?", (match_id, account)
                ).fetchone()
                if existing:
                    continue
                place = room["order"].index(i) + 1
                delta = ranked_delta(place, len(room["players"]))
                after = max(0, previous[0] + delta)
                RANK_DB.execute(
                    "INSERT INTO rank_players(account,points,played,wins) VALUES(?,?,?,?) ON CONFLICT(account) DO UPDATE SET points=excluded.points,played=excluded.played,wins=excluded.wins",
                    (account, after, previous[1] + 1, previous[2] + (1 if place == 1 else 0)),
                )
                RANK_DB.execute(
                    "INSERT INTO ranked_results (match_id,account) VALUES(?,?)", (match_id, account)
                )
                seasons.record(RANK_DB, account, delta, place == 1, season)
                outcomes[i] = {
                    "delta": after - previous[0],
                    "before": previous[0],
                    "points": after,
                    "played": previous[1] + 1,
                    "wins": previous[2] + (1 if place == 1 else 0),
                    "placements": max(0, 4 - previous[1]),
                }
        room["ratingResults"] = outcomes
    except sqlite3.Error as e:
        print("KARMA rank settle failed:", e, flush=True)
        room["rankedSettled"] = False


def now():
    return time.time()


def queued_socket(ws):
    return any(entry["ws"] is ws for entry in RANK_QUEUE.values())


def reserved_match(ws):
    for match in ROOMS.values():
        if (
            match.get("autoMatch")
            and match["phase"] == "lobby"
            and ws in match.get("inviteSockets", {}).values()
        ):
            return match
    return None


def rank(c):
    return RANKS.index(c["r"])


def size(p):
    return len(p["hand"]) + sum(c is not None for c in p["up"]) + sum(c is not None for c in p["down"])


def mask(card):
    return bool(card)


def sanitize(s, length=16):
    return re.sub(r"[<>\x00-\x1f]", "", str(s or "Žaidėjas")).strip()[:length] or "Žaidėjas"


def demo_credits(body):
    value = body.get("credits", 0)
    if type(value) is not int or value < 0:
        raise ValueError("Neteisingas bandomųjų kreditų balansas")
    return min(value, 100000)


def code():
    while True:
        v = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
        if v not in ROOMS:
            return v


def next_player(room, i):
    players = room["players"]
    for j in range(1, len(players) + 1):
        idx = (i + j) % len(players)
        if not players[idx]["out"]:
            return idx
    return i


def top(room):
    return room["pile"][-1] if room["pile"] else None


def valid(room, c):
    t = top(room)
    return (
        t is None
        or c["r"] in ("2", "3", "10")
        or t["r"] == "2"
        or rank(c) > rank(t)
        or (room["rules"]["equal"] and rank(c) == rank(t))
    )


def deal(room):
    room.pop("competitiveRecorded", None)
    room.pop("emptySince", None)
    room.pop("introUntil", None)
    deck = [{"id": r + s, "r": r, "s": s} for s in SUITS for r in RANKS]
    secrets.SystemRandom().shuffle(deck)
    room.update(
        rematchVotes=set(),
        rankedSettled=False,
        ratingResults={},
        accountSettled=False,
        accountResults={},
        bankResults={},
        phase="playing",
        deck=deck,
        pile=[],
        burned=[],
        turn=0,
        moves=0,
        order=[],
        forfeits=[],
        last="Partija prasidėjo!",
        lastCards=[],
        soundEvents=[],
        endAt=0,
        matchId=secrets.token_hex(8),
    )
    for p in room["players"]:
        p.pop("peekRequests", None)
        p.update(
            hand=[],
            up=[None] * 3,
            down=[None] * 3,
            out=False,
            ready=False,
            accountRound={k: 0 for k in ("special2", "special3", "special10", "burns")},
        )
    for zone in ("down", "up", "hand"):
        for pos in range(3):
            for p in room["players"]:
                c = deck.pop()
                if zone == "hand":
                    p["hand"].append(c)
                else:
                    p[zone][pos] = c
    for p in room["players"]:
        p["hand"].sort(key=lambda c: (rank(c), SUITS.index(c["s"])))
    if not room["rules"]["refill"]:
        room["burned"].extend(deck)
        deck.clear()


def check_finished(room):
    for idx, p in enumerate(room["players"]):
        if not p["out"] and size(p) == 0 and not room["deck"]:
            p["out"] = True
            room["order"].append(idx)
    active = [i for i, p in enumerate(room["players"]) if not p["out"]]
    if room["rules"].get("solo") and room["players"][0]["out"]:
        room["order"].extend(active)
        room["order"].extend(reversed(room.get("forfeits", [])))
        room["phase"] = "finished"
        room["endAt"] = 0
        room["last"] = "Partija baigta!"
        return True
    if len(active) <= 1:
        room["order"].extend(active)
        # A player who leaves early cannot earn a winner's placement.
        room["order"].extend(reversed(room.get("forfeits", [])))
        room["phase"] = "finished"
        room["endAt"] = 0
        room["last"] = "Partija baigta!"
        return True
    return False


def forfeit_player(room, i, reason="pasitraukė iš partijos"):
    if room["phase"] != "playing" or room["players"][i]["out"]:
        return False
    p = room["players"][i]
    p["out"] = True
    room.setdefault("forfeits", []).append(i)
    room["lastCards"] = []
    room["soundEvents"] = []
    room["last"] = f"{p['name']} {reason}."
    room["moves"] += 1
    was_turn = room["turn"] == i
    if was_turn:
        room["turn"] = next_player(room, i)
    # Keep casual rooms playable when a disconnected host forfeits.
    if p.get("host") and not room.get("autoMatch"):
        for other in room["players"]:
            if (
                other is not p
                and not other["out"]
                and other.get("ws") is not None
                and not other["ws"].closed
            ):
                p["host"] = False
                other["host"] = True
                break
    if not check_finished(room) and was_turn:
        # If someone leaves during the deal, the next player still gets a full turn.
        clock(room)
        room["endAt"] += max(0, room.get("introUntil", 0) - now())
    return True


def replenish(room, p):
    if room["rules"]["refill"]:
        while len(p["hand"]) < 3 and room["deck"]:
            p["hand"].append(room["deck"].pop())
        p["hand"].sort(key=lambda c: (rank(c), SUITS.index(c["s"])))


def pickup(room, i):
    p = room["players"][i]
    count = len(room["pile"])
    if count:
        p["hand"].extend(room["pile"])
        room["pile"] = []
        p["hand"].sort(key=lambda c: (rank(c), SUITS.index(c["s"])))
    return count


def clock(room):
    if room["phase"] == "playing":
        room["endAt"] = now() + (
            0.9 if room["players"][room["turn"]].get("bot") else room["rules"]["timer"]
        )


def opening_clock(room):
    room["introUntil"] = now() + 3.8
    clock(room)
    room["endAt"] += 3.8


def take_turn(room, i, body):
    if room["phase"] != "playing" or i != room["turn"]:
        raise ValueError("Dabar ne tavo ėjimas")
    if "expectedMoves" in body and (
        type(body["expectedMoves"]) is not int or body["expectedMoves"] != room["moves"]
    ):
        raise ValueError("Ėjimas jau pasikeitė")
    if "matchId" in body and body["matchId"] != room.get("matchId"):
        raise ValueError("Partija jau pasikeitė")
    p = room["players"][i]
    if p["out"]:
        raise ValueError("Jau baigei partiją")
    kind = body.get("kind")
    sounds = []
    deck_before = len(room["deck"])
    if kind == "take":
        if not room["pile"]:
            raise ValueError("Krūva tuščia")
        room["lastCards"] = []
        n = pickup(room, i)
        sounds.append("pickup")
        room["last"] = f"{p['name']} pasiėmė {n} kortų."
        room["turn"] = next_player(room, i)
    elif kind == "play":
        zone = body.get("zone")
        cards = []
        if zone == "hand":
            ids = body.get("ids")
            if (
                not isinstance(ids, list)
                or not 1 <= len(ids) <= 4
                or any(not isinstance(x, str) for x in ids)
                or len(set(ids)) != len(ids)
            ):
                raise ValueError("Pasirink 1–4 kortas")
            cards = [next((c for c in p["hand"] if c["id"] == id_), None) for id_ in ids]
            if any(c is None for c in cards) or any(c["r"] != cards[0]["r"] for c in cards):
                raise ValueError("Kortos turi būti vienodos vertės")
            if len(cards) == 2 and (not top(room) or top(room)["r"] != cards[0]["r"]):
                raise ValueError("Dvi kortas galima mesti tik ant tos pačios vertės")
            if not valid(room, cards[0]):
                raise ValueError("Šių kortų mesti negali")
            chosen = set(ids)
            p["hand"] = [c for c in p["hand"] if c["id"] not in chosen]
        elif zone in ("up", "down"):
            j = body.get("index")
            if type(j) is not int or not 0 <= j <= 2:
                raise ValueError("Pasirink kortą")
            if p["hand"] or room["deck"] or (zone == "down" and any(p["up"])):
                raise ValueError("Dar negalima žaisti šios kortos")
            c = p[zone][j]
            if not c:
                raise ValueError("Šioje vietoje kortos nebėra")
            p[zone][j] = None
            cards = [c]
            if not valid(room, c):
                room["lastCards"] = []
                n = pickup(room, i)
                p["hand"].append(c)
                p["hand"].sort(key=lambda x: (rank(x), SUITS.index(x["s"])))
                room["last"] = f"{p['name']} atvertė netinkančią kortą ir pasiėmė krūvą."
                room["moves"] += 1
                room["soundEvents"] = ["flip", "pickup"] if zone == "up" else ["pickup"]
                if not check_finished(room):
                    room["turn"] = next_player(room, i)
                clock(room)
                return {"private": c if zone == "down" else None}
        else:
            raise ValueError("Pasirink kortas")
        room["lastCards"] = cards
        r = cards[0]["r"]
        room["moves"] += 1
        if zone in ("up", "down"):
            sounds.append("flip")
        sounds.append({"2": "two", "3": "three", "10": "ten"}.get(r, "group" if len(cards) > 1 else "card"))
        counts = p.get("accountRound")
        if counts is not None and r in ("2", "3", "10"):
            counts["special" + r] += len(cards)
        nxt = next_player(room, i)
        if r == "3" and len(cards) < 4:
            room["burned"].extend(cards)
            n = pickup(room, nxt)
            if n:
                sounds.append("pickup")
            replenish(room, p)
            room["last"] = f"{p['name']} padėjo 3 – {room['players'][nxt]['name']} " + (
                f"pasiėmė {n} kortų ir praleido ėjimą." if n else "praleido ėjimą."
            )
            room["turn"] = next_player(room, nxt)
        else:
            room["pile"].extend(cards)
            replenish(room, p)
            run = 0
            for c in reversed(room["pile"]):
                if c["r"] == r:
                    run += 1
                else:
                    break
            if r == "10" or run >= 4:
                if counts is not None:
                    counts["burns"] += 1
                room["burned"].extend(room["pile"])
                room["pile"] = []
                sounds.append("burn")
                room["last"] = f"{p['name']} užvertė krūvą " + (
                    "dešimtake." if r == "10" else "keturiomis vienodomis."
                )
            elif r == "2":
                room["last"] = f"{p['name']} padėjo 2 – dabar galima mesti bet kurią kortą."
            else:
                room["last"] = f"{p['name']} išmetė {len(cards)} kort."
            room["turn"] = nxt
    else:
        raise ValueError("Nežinomas veiksmas")
    if len(room["deck"]) < deck_before:
        sounds.append("draw")
    room["soundEvents"] = sounds
    room["moves"] += 1 if kind == "take" else 0
    if not check_finished(room) and room["players"][room["turn"]]["out"]:
        room["turn"] = next_player(room, room["turn"])
    clock(room)
    return {}


def timer_expire(room):
    if room["phase"] != "playing":
        return
    room["lastCards"] = []
    room["soundEvents"] = []
    i = room["turn"]
    p = room["players"][i]
    if room["pile"]:
        n = pickup(room, i)
        room["soundEvents"] = ["pickup"]
        room["last"] = f"{p['name']}: laikas baigėsi – pasiėmė {n} kortų."
    elif room["deck"]:
        p["hand"].append(room["deck"].pop())
        room["soundEvents"] = ["draw"]
        p["hand"].sort(key=lambda c: (rank(c), SUITS.index(c["s"])))
        room["last"] = f"{p['name']}: laikas baigėsi – paėmė kortą iš kaladės."
    else:
        room["last"] = f"{p['name']}: laikas baigėsi – ėjimas praleistas."
    room["moves"] += 1
    if not check_finished(room):
        room["turn"] = next_player(room, i)
    clock(room)


def bot_turn(room):
    i = room["turn"]
    p = room["players"][i]
    if p["hand"]:
        legal = [c for c in p["hand"] if valid(room, c)]
        if legal:
            # Match the offline strategy: prefer low ordinary cards and save specials.
            ordinary = [x for x in legal if x["r"] not in ("2", "3", "10")]
            c = (
                min(ordinary, key=rank)
                if ordinary
                else (
                    next((x for x in legal if x["r"] == "3" and len(room["pile"]) >= 3), None)
                    or next((x for x in legal if x["r"] == "10"), None)
                    or legal[0]
                )
            )
            # Break repetitive exchanges without looking at hidden cards.
            if room.get("moves", 0) >= 60 and len(legal) > 1 and secrets.randbelow(5) == 0:
                c = secrets.choice(legal)
            same = [x["id"] for x in legal if x["r"] == c["r"]]
            ids = (
                same
                if len(same) >= 3 or (len(same) == 2 and top(room) and top(room)["r"] == c["r"])
                else same[:1]
            )
            take_turn(room, i, {"kind": "play", "zone": "hand", "ids": ids})
            return
    elif not room["deck"]:
        zone = "up" if any(p["up"]) else "down"
        slots = [j for j, c in enumerate(p[zone]) if c]
        if slots:
            # Choose face-down cards without consulting their values.
            j = (
                secrets.choice(slots)
                if zone == "down"
                else next((j for j in slots if valid(room, p[zone][j])), slots[0])
            )
            take_turn(room, i, {"kind": "play", "zone": zone, "index": j})
            return
    if room["pile"]:
        take_turn(room, i, {"kind": "take"})
    else:
        timer_expire(room)


def account_busy(uid, exclude=None):
    return uid and any(
        r is not exclude
        and r["phase"] in ("lobby", "playing")
        and (
            accounts.rank_id(uid) in r.get("autoAccounts", set())
            or any(p.get("uid") == uid for p in r["players"])
        )
        for r in ROOMS.values()
    )


def public_view(room, idx):
    players = []
    owner = accounts.user(room["players"][idx].get("uid"))
    for i, p in enumerate(room["players"]):
        v = {
            "name": p["name"],
            "avatar": p["avatar"],
            "ready": p["ready"],
            "connected": bool(p.get("bot") or (p["ws"] is not None and not p["ws"].closed)),
            "bot": bool(p.get("bot")),
            "host": p["host"],
            "out": p["out"],
            "handCount": len(p["hand"]),
            "up": p["up"],
            "down": [bool(c) for c in p["down"]],
        }
        if i == idx:
            v["hand"] = p["hand"]
            v["credits"] = owner["wallet"]["credits"] if owner else p.get("credits", 0)
        players.append(v)
    return {
        "type": "state",
        "version": VERSION,
        "code": room["code"],
        "phase": room["phase"],
        "you": idx,
        "players": players,
        "rules": room["rules"],
        "turn": room.get("turn", 0),
        "deckCount": len(room.get("deck", [])),
        "pile": room.get("pile", []),
        "moves": room.get("moves", 0),
        "last": room.get("last", ""),
        "lastCards": room.get("lastCards", []),
        "soundEvents": room.get("soundEvents", []),
        "deadline": int(room.get("endAt", 0) * 1000),
        "introUntil": int(room.get("introUntil", 0) * 1000)
        if room["phase"] == "playing" and room.get("introUntil", 0) > now()
        else 0,
        "order": room.get("order", []),
        "forfeited": idx in room.get("forfeits", []),
        "rematchVotes": sum(p["token"] in room.get("rematchVotes", set()) for p in room["players"]),
        "rematchVoted": room["players"][idx]["token"] in room.get("rematchVotes", set()),
        "matchId": room.get("matchId"),
        "savingResult": settlement_pending(room),
        "rankSelf": room.get("ratingResults", {}).get(idx),
        "accountXP": room.get("accountResults", {}).get(idx),
        "accountBankChange": room.get("bankResults", {}).get(idx, 0),
        "accountState": {k: v for k, v in (owner or {}).items() if k != "email"} or None,
        "now": int(now() * 1000),
        "visibility": "public" if room.get("public") else "private",
    }


async def send(ws, payload):
    if ws is not None and not ws.closed:
        if getattr(ws, "karma_uid", None) and accounts.identity(ws.karma_auth_request) != ws.karma_uid:
            await ws.close(code=1008, message=b"Account session expired")
            return
        try:
            await ws.send_json(payload)
        except Exception:
            pass


async def broadcast(room):
    if room["phase"] == "finished":
        room["settlementAttemptAt"] = now()
        settle_ranked(room)
        try:
            accounts.settle(room)
        except (sqlite3.Error, ValueError) as exc:
            print("Account settlement failed:", exc, flush=True)
        try:
            competitive.record(room)
        except (sqlite3.Error, ValueError) as exc:
            print("Competitive settlement failed:", exc, flush=True)
    for i, p in enumerate(room["players"]):
        await send(p["ws"], public_view(room, i))


def settlement_pending(room):
    if room["phase"] != "finished":
        return False
    if room["rules"].get("ranked") and RANK_DB is not None and not room.get("rankedSettled"):
        return True
    if (
        accounts.DB is not None
        and any(p.get("uid") for p in room["players"])
        and not room.get("accountSettled")
    ):
        return True
    if (
        accounts.DB is not None
        and not room["rules"].get("solo")
        and sum(bool(p.get("uid")) for p in room["players"]) >= 2
        and not room.get("competitiveRecorded")
    ):
        return True
    return False


async def leave(room, token, forget=False):
    p = next((p for p in room["players"] if p["token"] == token), None)
    if not p:
        return
    p["ws"] = None
    p["disconnectedAt"] = now()
    room.get("rematchVotes", set()).discard(token)
    if forget:
        p["left"] = True
    if forget and room["phase"] == "playing":
        forfeit_player(room, room["players"].index(p))
    if room["phase"] == "lobby" or forget:
        if room["phase"] == "lobby":
            room["players"].remove(p)
            if room["players"] and p["host"]:
                room["players"][0].update(host=True, ready=True)
            if not room["players"] and not room.get("autoMatch"):
                ROOMS.pop(room["code"], None)
                return
    await broadcast(room)
    release_room(room, now())


def release_room(room, t):
    # A long game must not consume a player's reconnection window.
    humans = [p for p in room["players"] if not p.get("bot")]
    if any(p.get("ws") is not None and not p["ws"].closed for p in humans):
        room.pop("emptySince", None)
        return
    since = room.setdefault("emptySince", t)
    if room["phase"] != "finished" or settlement_pending(room):
        return
    if all(p.get("left") for p in humans) or t - since >= DISCONNECTED_ROOM_TTL:
        if ROOMS.get(room["code"]) is room:
            ROOMS.pop(room["code"])


def reset_lobby(room):
    # Keep only lobby data when a host returns from a completed match.
    for field in (
        "matchId",
        "order",
        "forfeits",
        "rematchVotes",
        "introUntil",
        "endAt",
        "turn",
        "deck",
        "pile",
        "burned",
        "lastCards",
        "soundEvents",
        "moves",
        "ratingResults",
        "accountResults",
        "bankResults",
        "rankedSettled",
        "accountSettled",
        "competitiveRecorded",
        "settlementAttemptAt",
        "emptySince",
    ):
        room.pop(field, None)
    room.update(phase="lobby", last="")
    for player in room["players"]:
        player.update(ready=player["host"], out=False, hand=[], up=[], down=[])
        player.pop("accountRound", None)
        player.pop("peekRequests", None)


# Prefer players at roughly the same RANKED RP; widen only with longer waits.
# Placement players pair with each other first. No bots and no fabricated results.
def rank_allowed(a, b, t):
    waited = max(t - a["since"], t - b["since"])
    both_placement = (a["played"] < 5) == (b["played"] < 5)
    if not both_placement and waited < 45:
        return False
    threshold = min(600, 200 + int(waited // 20) * 100)
    return abs(a["points"] - b["points"]) <= threshold


# Every size queues separately. A 3/4-player match starts only when that many real
# players with acceptably close RP are waiting; never fill slots with bots.
async def try_rank_match():
    t = now()
    for k, v in list(RANK_QUEUE.items()):
        if v["ws"].closed:
            RANK_QUEUE.pop(k, None)
    # Only group equal requested seat counts; never fill a four-player room with two people.
    entries = sorted(RANK_QUEUE.values(), key=lambda x: x["since"])
    for seats in (2, 3, 4):
        pool = [entry for entry in entries if entry.get("seats") == seats]
        for a in pool:
            if a["account"] not in RANK_QUEUE:
                continue
            group = [a]
            for b in sorted(pool, key=lambda x: (abs(x["points"] - a["points"]), x["since"])):
                if b["account"] not in RANK_QUEUE or b["account"] == a["account"]:
                    continue
                if b["ws"] in [v["ws"] for v in group]:
                    continue
                if not all(rank_allowed(b, g, t) for g in group):
                    continue
                group.append(b)
                if len(group) == seats:
                    break
            if len(group) != seats:
                continue
            if len(ROOMS) >= MAX_ROOMS:
                return
            for entry in group:
                RANK_QUEUE.pop(entry["account"], None)
            c = code()
            room = {
                "code": c,
                "rules": {
                    "max": seats,
                    "timer": 10,
                    "refill": True,
                    "equal": True,
                    "ranked": True,
                    "matchmaking": True,
                },
                "phase": "lobby",
                "players": [],
                "created": now(),
                "last": "Automatiškai suporuota RANKED partija.",
                "autoMatch": True,
                "autoAccounts": {entry["account"] for entry in group},
                "inviteSockets": {entry["account"]: entry["ws"] for entry in group},
                "matchedAt": now(),
            }
            ROOMS[c] = room
            for entry in group:
                await send(
                    entry["ws"], {"type": "match_found", "code": c, "seats": seats, "players": seats}
                )


def public_room_list():
    # Do not publish private rooms, RANKED matches, active games or full rooms.
    listing = []
    for r in ROOMS.values():
        if not r.get("public") or r.get("autoMatch") or r["rules"].get("ranked") or r["phase"] != "lobby":
            continue
        seats = r["rules"]["max"]
        joined = len(r["players"])
        if joined == 0 or joined >= seats:
            continue
        host = next((p for p in r["players"] if p["host"]), r["players"][0])
        if host["ws"] is None or host["ws"].closed:
            continue
        listing.append(
            {
                "code": r["code"],
                "host": host["name"],
                "players": joined,
                "max": seats,
                "timer": r["rules"]["timer"],
            }
        )
    listing.sort(key=lambda e: (-e["players"], e["code"]))
    return listing[:100]


async def ws_handler(request):
    origin = request.headers.get("Origin", "").rstrip("/")
    same_origin = (
        accounts.PUBLIC_URL or f"{'https' if accounts.secure(request) else request.scheme}://{request.host}"
    )
    uid = accounts.identity(request)
    if uid and origin and origin != same_origin:
        raise web.HTTPForbidden(text="Account origin mismatch")
    if ALLOWED_ORIGINS and origin not in ALLOWED_ORIGINS and origin != same_origin:
        raise web.HTTPForbidden(text="WebSocket origin not allowed")
    ws = web.WebSocketResponse(heartbeat=20, max_msg_size=4096)
    await ws.prepare(request)
    if uid:
        ws.karma_auth_request = request
        ws.karma_uid = uid
    token = None
    room = None
    recent_messages = []
    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                continue
            t = now()
            recent_messages = [stamp for stamp in recent_messages if t - stamp < 10]
            recent_messages.append(t)
            if len(recent_messages) > 60:
                await send(ws, {"type": "error", "message": "Per daug užklausų. Prisijunk iš naujo."})
                await ws.close(code=1008, message=b"Rate limit")
                break
            try:
                op = None
                body = json.loads(msg.data)
                if not isinstance(body, dict):
                    raise ValueError("Neteisinga užklausa")
                op = body.get("op")
                if (uid and accounts.identity(request) != uid) or (
                    body.get("accountRequired") is True and not uid
                ):
                    await ws.close(code=1008, message=b"Account session expired")
                    break
                acct = accounts.rank_id(uid) if uid else account_hash(body.get("accountKey"))
                if uid:
                    ap = accounts.user(uid)
                    body["name"] = ap["profile"]["name"]
                    body["avatar"] = ap["profile"]["avatar"]
                    body["credits"] = ap["wallet"]["credits"]
                if op == "rooms_list":
                    await send(ws, {"type": "rooms_list", "version": VERSION, "rooms": public_room_list()})
                elif op == "queue_join":
                    if REQUIRE_RANKED_ACCOUNT and not uid:
                        raise ValueError("Prisijunk prie KARMA paskyros")
                    if room or account_busy(uid):
                        raise ValueError("Pirma išeik iš aktyvios partijos")
                    if queued_socket(ws):
                        raise ValueError("Jau ieškai partijos. Pirmiausia atšauk paiešką")
                    if reserved_match(ws):
                        raise ValueError("Rasta partija. Prisijunk prie jos arba palauk naujos paieškos")
                    account = acct
                    if RANK_DB is None or not account:
                        raise ValueError("Automatinis RANKED neprieinamas")
                    if any(
                        r.get("rules", {}).get("ranked")
                        and r.get("phase") not in ("finished", "expired")
                        and (
                            account in r.get("autoAccounts", set())
                            or any(x.get("account") == account for x in r["players"])
                        )
                        for r in ROOMS.values()
                    ):
                        raise ValueError("Tavo RANKED paskyra jau yra kitoje partijoje")
                    if len(RANK_QUEUE) >= MAX_RANK_QUEUE:
                        raise ValueError("Per daug ieškančių žaidėjų")
                    if account in RANK_QUEUE and RANK_QUEUE[account]["ws"] is not ws:
                        raise ValueError("Ši paskyra jau ieško partijos kitame įrenginyje")
                    match_size = body.get("size", 2)
                    if type(match_size) is not int or match_size not in (2, 3, 4):
                        raise ValueError("RANKED žaidėjų skaičius turi būti 2, 3 arba 4")
                    info = rating_for(acct)
                    RANK_QUEUE[account] = {
                        "ws": ws,
                        "account": account,
                        "points": info["points"],
                        "played": info["played"],
                        "name": sanitize(body.get("name")),
                        "avatar": sanitize(body.get("avatar", "🃏"), 4),
                        "seats": match_size,
                        "since": now(),
                    }
                    await send(
                        ws,
                        {
                            "type": "queue_status",
                            "status": "waiting",
                            "players": sum(q["seats"] == match_size for q in RANK_QUEUE.values()),
                            "size": match_size,
                        },
                    )
                    await try_rank_match()
                elif op == "queue_cancel":
                    for k, v in list(RANK_QUEUE.items()):
                        if v["ws"] is ws:
                            RANK_QUEUE.pop(k, None)
                    await send(ws, {"type": "queue_status", "status": "cancelled"})
                elif op == "rank_info":
                    details = rating_for(None if REQUIRE_RANKED_ACCOUNT and not uid else acct)
                    await send(ws, {"type": "rank_info", "version": VERSION, **details})
                elif op == "solo":
                    if not uid:
                        raise ValueError("Prisijunk prie KARMA paskyros")
                    if room or account_busy(uid) or acct in RANK_QUEUE or queued_socket(ws):
                        raise ValueError("Pirma užbaik aktyvią partiją arba paiešką")
                    if len(ROOMS) >= MAX_ROOMS:
                        raise ValueError("Per daug kambarių")
                    seats = body.get("max", 3)
                    stake = body.get("stake", 0)
                    if (
                        type(seats) is not int
                        or seats not in (2, 3, 4)
                        or type(stake) is not int
                        or not (stake == 0 or 10 <= stake <= 100000)
                    ):
                        raise ValueError("Neteisingi partijos nustatymai")
                    if stake > ap["wallet"]["bank"]:
                        raise ValueError("Nepakanka žetonų")
                    token = secrets.token_urlsafe(24)
                    players = [
                        dict(
                            name=ap["profile"]["name"],
                            avatar=ap["profile"]["avatar"],
                            ready=True,
                            host=True,
                            token=token,
                            account=acct,
                            uid=uid,
                            ws=ws,
                            credits=ap["wallet"]["credits"],
                        )
                    ]
                    for n in range(seats - 1):
                        players.append(
                            dict(
                                name=["Mantas (BOT)", "Ieva (BOT)", "Tomas (BOT)"][n],
                                avatar=["🦊", "🌙", "⚡"][n],
                                ready=True,
                                host=False,
                                token=secrets.token_urlsafe(24),
                                ws=None,
                                bot=True,
                                credits=0,
                            )
                        )
                    room = {
                        "code": code(),
                        "rules": {
                            "max": seats,
                            "timer": 10,
                            "refill": body.get("refill") is True,
                            "equal": body.get("equal") is True,
                            "ranked": False,
                            "public": False,
                            "solo": True,
                            "stake": stake,
                        },
                        "phase": "lobby",
                        "players": players,
                        "created": now(),
                        "last": "",
                        "public": False,
                    }
                    deal(room)
                    opening_clock(room)
                    if stake:
                        try:
                            accounts.stake_start(uid, room["matchId"], stake)
                        except Exception:
                            room = None
                            token = None
                            raise
                    ROOMS[room["code"]] = room
                    await send(ws, {"type": "session", "code": room["code"], "token": token})
                    await broadcast(room)
                elif op == "create":
                    if room or account_busy(uid) or (uid and acct in RANK_QUEUE):
                        raise ValueError("Jau esi kambaryje")
                    if queued_socket(ws) or reserved_match(ws):
                        raise ValueError("Pirmiausia užbaik RANKED paiešką")
                    if len(ROOMS) >= MAX_ROOMS:
                        raise ValueError("Per daug kambarių")
                    # RANKED may only be created by the SERVER matchmaking routine.
                    # A client-supplied ranked:true was previously an exploitable bypass.
                    if body.get("ranked") is True:
                        raise ValueError("RANKED galima žaisti tik per automatinę paiešką")
                    is_ranked = False
                    account = acct
                    seats, seconds = body.get("max", 4), body.get("timer", 10)
                    if type(seats) is not int or seats not in (2, 3, 4) or type(seconds) is not int:
                        raise ValueError("Neteisingi partijos nustatymai")
                    rules = {
                        "max": seats,
                        "timer": seconds,
                        "refill": body.get("refill") is True,
                        "equal": body.get("equal") is True,
                    }
                    if rules["timer"] not in (10, 15, 20, 30):
                        raise ValueError("Neleistinas laikmatis")
                    rules["ranked"] = is_ranked
                    rules["public"] = not is_ranked and body.get("public") is True
                    if is_ranked:
                        rules.update(timer=10, refill=True, equal=True, public=False)
                    credits = demo_credits(body)
                    room = {
                        "code": code(),
                        "rules": rules,
                        "phase": "lobby",
                        "players": [],
                        "created": now(),
                        "last": "",
                        "public": rules["public"],
                    }
                    ROOMS[room["code"]] = room
                    token = secrets.token_urlsafe(24)
                    room["players"].append(
                        {
                            "name": sanitize(body.get("name")),
                            "avatar": sanitize(body.get("avatar", "🃏"), 4),
                            "ready": True,
                            "host": True,
                            "token": token,
                            "account": account,
                            "uid": uid,
                            "ws": ws,
                            "out": False,
                            "hand": [],
                            "up": [],
                            "down": [],
                            "credits": credits,
                        }
                    )
                    await send(ws, {"type": "session", "code": room["code"], "token": token})
                    await broadcast(room)
                elif op == "join":
                    if room:
                        raise ValueError("Jau esi kambaryje")
                    if queued_socket(ws):
                        raise ValueError("Pirmiausia atšauk RANKED paiešką")
                    reserved = reserved_match(ws)
                    room = ROOMS.get(str(body.get("code", "")).upper().strip())
                    if not room:
                        raise ValueError("Kambarys nerastas arba jau uždarytas")
                    account = acct
                    if room["rules"].get("ranked") and (
                        RANK_DB is None or not account or (REQUIRE_RANKED_ACCOUNT and not uid)
                    ):
                        raise ValueError("RANKED reikalingas atnaujintas serveris ir paskyros raktas")
                    if reserved and reserved is not room:
                        raise ValueError("Jau esi suporuotas su kita partija")
                    old = body.get("token")
                    reconnect = (
                        next(
                            (p for p in room["players"] if p["token"] == old and isinstance(old, str)), None
                        )
                        if old
                        else None
                    )
                    # New players must use the originally invited socket. However,
                    # returning players with their private session token AND matching
                    # account key must be allowed to reconnect from a fresh socket.
                    if room.get("autoMatch") and (
                        account not in room.get("autoAccounts", set())
                        or (not reconnect and room.get("inviteSockets", {}).get(account) is not ws)
                    ):
                        raise ValueError(
                            "Tai automatiškai suporuota partija; prisijungti gali tik pakviestas žaidėjas"
                        )
                    if old and (not reconnect or reconnect.get("left")):
                        raise ValueError("Sesija nebegalioja")
                    if reconnect:
                        if (room["rules"].get("ranked") or reconnect.get("uid") or uid) and reconnect.get(
                            "account"
                        ) != account:
                            raise ValueError("RANKED sesija priklauso kitai paskyrai")
                        room.pop("emptySince", None)
                        old_ws = reconnect["ws"]
                        reconnect["ws"] = ws
                        reconnect["disconnectedAt"] = None
                        token = old
                        if old_ws and old_ws is not ws and not old_ws.closed:
                            await old_ws.close()
                    else:
                        if account_busy(uid, room) or (uid and acct in RANK_QUEUE):
                            raise ValueError("Pirma užbaik aktyvią partiją")
                        if room["rules"].get("solo"):
                            raise ValueError("Privati botų partija")
                        if room["phase"] != "lobby":
                            raise ValueError("Partija jau prasidėjo")
                        if len(room["players"]) >= room["rules"]["max"]:
                            raise ValueError("Kambarys pilnas")
                        if (uid or room["rules"].get("ranked")) and any(
                            other.get("account") == account for other in room["players"]
                        ):
                            raise ValueError("Tas pats žaidėjas jau yra kambaryje")
                        credits = demo_credits(body)
                        token = secrets.token_urlsafe(24)
                        room["players"].append(
                            {
                                "name": sanitize(body.get("name")),
                                "avatar": sanitize(body.get("avatar", "🃏"), 4),
                                "ready": bool(room.get("autoMatch")),
                                "host": bool(room.get("autoMatch") and not room["players"]),
                                "token": token,
                                "account": account,
                                "uid": uid,
                                "ws": ws,
                                "out": False,
                                "hand": [],
                                "up": [],
                                "down": [],
                                "credits": credits,
                            }
                        )
                    await send(ws, {"type": "session", "code": room["code"], "token": token})
                    if (
                        room.get("autoMatch")
                        and room["phase"] == "lobby"
                        and len(room["players"]) == room["rules"]["max"]
                    ):
                        deal(room)
                        opening_clock(room)
                    await broadcast(room)
                elif op in ("ready", "start", "move", "leave", "restart", "peek", "reaction", "rematch"):
                    if not room or not token:
                        raise ValueError("Pirmiausia prisijunk prie kambario")
                    p = next((p for p in room["players"] if p["token"] == token), None)
                    if not p or p.get("ws") is not ws:
                        raise ValueError("Žaidėjas nerastas arba sesija pakeista")
                    i = room["players"].index(p)
                    if (
                        op in ("peek", "move")
                        and room["phase"] == "playing"
                        and now() < room.get("introUntil", 0)
                    ):
                        raise ValueError("Kortos dar dalinamos. Palauk, kol prasidės ėjimas.")
                    if op == "reaction":
                        reaction = body.get("reaction")
                        if (
                            not uid
                            or room["phase"] != "playing"
                            or room["rules"].get("solo")
                            or reaction not in social.REACTIONS
                        ):
                            raise ValueError("Reakcija neprieinama")
                        if now() - p.get("reactionAt", 0) < 4:
                            raise ValueError("Palauk kelias sekundes")
                        p["reactionAt"] = now()
                        for target in room["players"]:
                            await send(
                                target["ws"],
                                {
                                    "type": "reaction",
                                    "player": p["name"],
                                    "reaction": reaction,
                                    "code": room["code"],
                                },
                            )
                    elif op == "leave":
                        await leave(room, token, forget=True)
                        room = None
                        token = None
                        await send(ws, {"type": "left"})
                    elif op == "ready":
                        if room.get("autoMatch") or room["phase"] != "lobby" or p["host"]:
                            raise ValueError("Negalima pakeisti pasiruošimo")
                        p["ready"] = bool(body.get("value"))
                        await broadcast(room)
                    elif op == "start":
                        if room.get("autoMatch") or room["phase"] != "lobby" or not p["host"]:
                            raise ValueError("Tik šeimininkas gali pradėti")
                        if len(room["players"]) < 2 or not all(
                            x["ready"] and x["ws"] is not None for x in room["players"]
                        ):
                            raise ValueError("Reikia bent 2 pasiruošusių žaidėjų")
                        deal(room)
                        opening_clock(room)
                        await broadcast(room)
                    elif op == "rematch":
                        if (
                            room["phase"] != "finished"
                            or room["rules"].get("ranked")
                            or room["rules"].get("solo")
                            or body.get("matchId") != room.get("matchId")
                        ):
                            raise ValueError("Pakartotinė partija neprieinama")
                        if len(room["players"]) < 2 or not all(
                            x.get("ws") is not None and not x["ws"].closed for x in room["players"]
                        ):
                            raise ValueError("Ne visi žaidėjai liko kambaryje")
                        if settlement_pending(room):
                            raise ValueError("Rezultatas dar neišsaugotas")
                        votes = room.setdefault("rematchVotes", set())
                        votes.add(token)
                        if len(votes) == len(room["players"]):
                            deal(room)
                            opening_clock(room)
                        await broadcast(room)
                    elif op == "restart":
                        if (
                            room.get("autoMatch")
                            or room["rules"].get("solo")
                            or room["phase"] != "finished"
                            or not p["host"]
                        ):
                            raise ValueError("Automatinė RANKED partija neturi pakartotinių susitikimų")
                        if settlement_pending(room):
                            raise ValueError("Rezultatas dar neišsaugotas")
                        # Do not let absent players occupy seats after a casual restart.
                        room["players"] = [
                            x for x in room["players"] if x.get("ws") is not None and not x["ws"].closed
                        ]
                        if not room["players"]:
                            raise ValueError("Nėra prisijungusių žaidėjų")
                        reset_lobby(room)
                        await broadcast(room)
                    elif op == "peek":
                        if room["rules"].get("ranked"):
                            raise ValueError("RANKED partijose kortų peržiūros galios išjungtos")
                        if room["phase"] != "playing" or p["out"]:
                            raise ValueError("Kortų peržiūra dabar nepasiekiama")
                        if body.get("matchId", room["matchId"]) != room["matchId"]:
                            raise ValueError("Partija jau pasikeitė")
                        request_id = body.get("requestId")
                        if request_id is not None:
                            if not isinstance(request_id, str) or not re.fullmatch(
                                r"[A-Za-z0-9_-]{1,64}", request_id
                            ):
                                raise ValueError("Neteisinga užklausa")
                            if request_id in p.get("peekRequests", []):
                                raise ValueError("Peržiūra jau panaudota.")
                        kind = body.get("kind")
                        if kind not in ("one", "all"):
                            raise ValueError("Neteisinga peržiūra")
                        valid_targets = [
                            (j, q) for j, q in enumerate(room["players"]) if j != i and not q["out"]
                        ]
                        if kind == "all":
                            if len(valid_targets) < 2:
                                raise ValueError("Visų peržiūrai reikia bent dviejų priešininkų")
                            targets = valid_targets
                            cost = 3
                        else:
                            idx = body.get("target")
                            if type(idx) is not int:
                                raise ValueError("Pasirink priešininką")
                            targets = [(j, q) for j, q in valid_targets if j == idx]
                            cost = 1
                            if not targets:
                                raise ValueError("Priešininkas nebežaidžia")
                        if p.get("uid"):
                            p["credits"] = accounts.user(p["uid"])["wallet"]["credits"]
                        if p.get("credits", 0) < cost:
                            raise ValueError("Nepakanka kreditų")
                        if all(not q["hand"] for _, q in targets):
                            await send(
                                ws,
                                {
                                    "type": "peek_result",
                                    "targets": [],
                                    "cost": 0,
                                    "credits": p.get("credits", 0),
                                },
                            )
                        else:
                            p["credits"] = accounts.debit(uid, cost) if uid else p["credits"] - cost
                            if request_id is not None:
                                p["peekRequests"] = [*p.get("peekRequests", [])[-63:], request_id]
                            # Only requesting socket receives hidden hands. Never part of broadcast.
                            await send(
                                ws,
                                {
                                    "type": "peek_result",
                                    "targets": [
                                        {"name": q["name"], "avatar": q["avatar"], "hand": q["hand"]}
                                        for _, q in targets
                                    ],
                                    "cost": cost,
                                    "credits": p["credits"],
                                },
                            )
                            await send(ws, public_view(room, i))
                    elif op == "move":
                        if room["phase"] == "playing" and room.get("endAt") and now() >= room["endAt"]:
                            timer_expire(room)
                            await broadcast(room)
                            raise ValueError("Ėjimo laikas baigėsi")
                        detail = take_turn(room, i, body)
                        await broadcast(room)
                        if detail.get("private"):
                            await send(ws, {"type": "private_card", "card": detail["private"]})
                elif op == "ping":
                    await send(ws, {"type": "pong"})
                else:
                    raise ValueError("Nežinomas veiksmas")
            except (ValueError, TypeError, KeyError) as exc:
                if room is not None and token is None:
                    room = None  # failed join must not capture a private room
                await send(
                    ws,
                    {"type": "error", "message": str(exc)[:130], "op": op if isinstance(op, str) else None},
                )
            except Exception:
                if room is not None and token is None:
                    room = None
                log.exception("Could not process room action")
                await send(
                    ws,
                    {
                        "type": "error",
                        "message": "Nepavyko atlikti veiksmo",
                        "op": op if isinstance(op, str) else None,
                    },
                )
    finally:
        for k, v in list(RANK_QUEUE.items()):
            if v["ws"] is ws:
                RANK_QUEUE.pop(k, None)
        if room and token:
            p = next((p for p in room["players"] if p["token"] == token), None)
            if p and p["ws"] is ws:
                await leave(room, token)
    return ws


async def tick_room(room, t):
    if room["phase"] == "playing":
        changed = False
        for i, p in enumerate(room["players"]):
            if (
                p.get("disconnectedAt")
                and not p["out"]
                and t - p["disconnectedAt"] > RECONNECT_GRACE_SECONDS
            ):
                changed = forfeit_player(room, i, "negrįžo po ryšio nutrūkimo") or changed
        if changed:
            await broadcast(room)
    if (
        room.get("autoMatch")
        and room["phase"] == "lobby"
        and t - room.get("matchedAt", t) > MATCH_JOIN_TIMEOUT
    ):
        # Expire incomplete pairing. Nobody is awarded RP for this lobby.
        ROOMS.pop(room["code"], None)
        room["phase"] = "expired"
        for invited in list(room.get("inviteSockets", {}).values()):
            await send(
                invited,
                {
                    "type": "match_cancelled",
                    "message": "Ne visi žaidėjai prisijungė per 35 s. Pradėk naują paiešką.",
                },
            )
        # Joined clients still have a room binding. Closing their old socket
        # also releases that binding before they start a fresh search.
        for player in room["players"]:
            if player["ws"] and not player["ws"].closed:
                await player["ws"].close(code=1001, message=b"Match expired")
        return
    if room["phase"] == "playing" and room.get("endAt") and room["endAt"] < t:
        if room["players"][room["turn"]].get("bot"):
            bot_turn(room)
        else:
            timer_expire(room)
        await broadcast(room)
    if settlement_pending(room) and t - room.get("settlementAttemptAt", 0) >= 2:
        await broadcast(room)
    release_room(room, t)


async def tick(app):
    try:
        while True:
            await asyncio.sleep(0.3)
            if RANK_QUEUE:
                try:
                    await try_rank_match()
                except Exception:
                    log.exception("Matchmaking tick failed")
            for room in list(ROOMS.values()):
                try:
                    await tick_room(room, now())
                except Exception:
                    log.exception("Room update failed")
    except asyncio.CancelledError:
        pass


async def start_tick(app):
    init_rank_db()
    accounts.init(RANK_DB)
    social.init(RANK_DB, ROOMS, RANK_QUEUE)
    competitive.init(RANK_DB)
    seasons.init(RANK_DB)
    rewards.init(RANK_DB, ROOMS, RANK_QUEUE)
    app["ticker"] = asyncio.create_task(tick(app))


async def stop_tick(app):
    app["ticker"].cancel()
    await app["ticker"]
    if RANK_DB is not None:
        RANK_DB.close()


async def index(request):
    file = PUBLIC / "index.html"
    if file.is_file():
        return web.FileResponse(file)
    return web.json_response(
        {"service": "KARMA Online", "status": "ok", "version": VERSION, "health": "/health"}
    )


async def health(request):
    return web.json_response(
        {
            "ok": True,
            "rooms": len(ROOMS),
            "version": VERSION,
            "build": VERSION,
            "accounts": accounts.DB is not None,
            "ranked": RANK_DB is not None,
            "matchmaking": True,
            "matchSizes": [2, 3, 4],
            "publicRooms": True,
            "openPublicRooms": len(public_room_list()),
            "queued": len(RANK_QUEUE),
        }
    )


app = web.Application(client_max_size=8192)
accounts.routes(app)
social.routes(app)
rewards.routes(app)
app.router.add_get("/ws", ws_handler)
app.router.add_get("/health", health)
app.router.add_get("/", index)
# Serve only the matching packaged frontend, never server source or SQLite.
if PUBLIC.is_dir():
    app.router.add_static("/assets/", PUBLIC / "assets")
    for filename in (
        "accounts.css",
        "accounts.js",
        "card-experience.css",
        "card-experience.js",
        "case-catalog.js",
        "cases-skins.css",
        "cases.css",
        "cases.js",
        "competitive.css",
        "competitive.js",
        "cosmetics.css",
        "dialog-back.css",
        "dialog-back.js",
        "experience.css",
        "experience.js",
        "game.js",
        "gesture.css",
        "gesture.js",
        "i18n.js",
        "iap-catalog-preview.json",
        "icon-192.png",
        "icon-512.png",
        "index.html",
        "karma-config.js",
        "karma-jokers.png",
        "manifest.webmanifest",
        "navigation.css",
        "navigation.js",
        "notifications.css",
        "notifications.js",
        "online.js",
        "pass-catalog.js",
        "pass.css",
        "pass.js",
        "player.css",
        "player.js",
        "reward-ads.js",
        "rewards.css",
        "rewards.js",
        "rules.js",
        "social.css",
        "social.js",
        "sw.js",
        "workshop.css",
        "workshop.js",
    ):

        async def public_file(request, filename=filename):
            return web.FileResponse(PUBLIC / filename)

        app.router.add_get("/" + filename, public_file)
app.on_startup.append(start_tick)
app.on_cleanup.append(stop_tick)

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=int(os.getenv("PORT", "8765")))
