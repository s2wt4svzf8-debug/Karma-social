"""Server-authoritative season pass; no browser-supplied XP or wallet changes."""

import json, time
from pathlib import Path

C = json.loads(Path(__file__).with_name("pass_catalog.json").read_text())
MAX = C["step"] * len(C["rows"])


def season():
    return max(0, (int(time.time() * 1000) - C["epoch"]) // (C["duration"] * 86400000))


def state(p):
    n = season()
    v = p.get("pass")
    if not isinstance(v, dict) or v.get("season") != n:
        v = {"season": n, "xp": 0, "premium": False, "claimed": []}
        p["pass"] = v
    return v


def earn(p, place, ranked):
    v = state(p)
    v["xp"] = min(MAX, v["xp"] + ((120 if place == 1 else 80) if ranked else (100 if place == 1 else 60)))


def validate_season(p, b):
    v = state(p)
    if type(b.get("season")) is not int or b["season"] != v["season"]:
        raise ValueError("Sezonas pasikeitė.")
    return v


def activate(p, b):
    validate_season(p, b)["premium"] = True


def claim(p, b):
    v = validate_season(p, b)
    track = b.get("track")
    level = b.get("level")
    if track not in ("free", "premium") or type(level) is not int or not 1 <= level <= len(C["rows"]):
        raise ValueError("Neteisingas etapas.")
    key = f"{track}:{level}"
    if v["xp"] < level * C["step"] or key in v["claimed"] or track == "premium" and not v["premium"]:
        raise ValueError("Atlygis užrakintas arba atsiimtas.")
    r = C["rows"][level - 1][track]
    v["claimed"].append(key)
    if r["type"] in ("skin", "title", "avatar"):
        k = {"skin": "purchasedSkins", "title": "passTitles", "avatar": "passAvatars"}[r["type"]]
        p[k] = list(dict.fromkeys(p.get(k, []) + [r["value"]]))
    return r
