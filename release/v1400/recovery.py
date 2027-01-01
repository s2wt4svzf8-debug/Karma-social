def occupies(r, uid):
    """Reservations hold a place before join. A departed seat stays in the score sheet only."""
    if not uid:
        return False
    for i, seat in enumerate(r["players"]):
        if seat.get("uid") == uid:
            return not seat.get("left") and i not in r.get("forfeits", ())
    return r["phase"] == "lobby" and accounts.rank_id(uid) in r.get("autoAccounts", ())


def resume_hint(uid):
    if not uid:
        return None
    for r in ROOMS.values():
        if r["phase"] not in ("lobby", "playing") or not occupies(r, uid):
            continue
        if any(p.get("uid")==uid and not p.get("bot") for p in r["players"]):
            return {"code": r["code"], "matchId": r.get("matchId"), "phase": r["phase"]}
    return None


def account_busy(uid, exclude=None):
    if not uid:
        return False
    return any(r is not exclude and (
        (r["phase"] in ("lobby", "playing") and occupies(r,uid)) or
        (settlement_pending(r) and any(p.get("uid")==uid for p in r["players"]))
    ) for r in ROOMS.values())


accounts.resume_hint = resume_hint
rewards.occupies = occupies
