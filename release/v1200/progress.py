"""Private account milestones and Monday UTC missions, settled in the match transaction."""
from datetime import datetime, timedelta, timezone

WEEKLY = {"games": (10, 200), "wins": (4, 250), "online": (3, 150), "special": (20, 120)}
MILESTONES = {"debut": ("online", 1, 50), "victor": ("onlineWins", 5, 200),
              "contender": ("ranked", 5, 150), "regular": ("weeks", 3, 300)}


def period():
    day = datetime.now(timezone.utc).date()
    return (day - timedelta(days=day.weekday())).isoformat()


def state(p):
    data = p.setdefault("journey", {})
    data.setdefault("totals", {})
    data.setdefault("earned", [])
    week = period()
    if data.get("week") != week:
        data.update(week=week, progress={}, claimed=[])
    return data


def goals(p):
    data = state(p)
    def row(key, target, prize, value, claimed):
        return dict(id=key, target=target, xp=prize, n=min(value,target), claimed=key in claimed)
    return dict(week=data["week"],
                weekly=[row(k, n, xp, data["progress"].get(k,0), data["claimed"])
                        for k,(n,xp) in WEEKLY.items()],
                badges=[row(k, n, xp, data["totals"].get(stat,0), data["earned"])
                        for k,(stat,n,xp) in MILESTONES.items()])


def record(p, rules, place, counts):
    data = state(p)
    live = int(not rules.get("solo"))
    win = int(place == 1)
    special = sum(counts.get(k, 0) for k in ("special2", "special3", "special10"))
    for k, value in dict(games=1,wins=win,online=live,special=special).items():
        data["progress"][k] = min(WEEKLY[k][0], data["progress"].get(k,0)+value)
    totals = data["totals"]
    for k, value in dict(online=live,onlineWins=live*win,ranked=int(bool(rules.get("ranked"))),
                         games=1,wins=win,special=special,burns=counts.get("burns",0)).items():
        totals[k] = totals.get(k,0)+value


def claim(p, body, uid):
    data = state(p)
    kind = body.get("track")
    if (uid != body.get("accountId") or kind not in ("weekly","badges")
            or body.get("week") != data["week"]):
        raise ValueError("Atnaujink užduočių langą.")
    goal = next((g for g in goals(p)[kind] if g["id"] == body.get("id")), None)
    if not goal or goal["claimed"] or goal["n"] < goal["target"]:
        raise ValueError("Atlygis dar nepasiekiamas arba jau atsiimtas.")
    weekly = kind == "weekly"
    data["claimed" if weekly else "earned"].append(goal["id"])
    if weekly and len(data["claimed"]) == len(WEEKLY):
        totals = data["totals"]
        totals["weeks"] = totals.get("weeks",0)+1
    p["xp"] += goal["xp"]
