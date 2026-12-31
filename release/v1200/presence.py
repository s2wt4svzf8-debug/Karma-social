def activity():
    """Only accepted friends receive presence. Never share a room code or seat."""
    live = {}
    for r in ROOMS.values():
        if r["phase"] not in ("lobby", "playing"):
            continue
        for p in r["players"]:
            ws = p.get("ws")
            if p.get("uid") and ws is not None and not ws.closed:
                live[p["uid"]] = r["phase"]
    return live


def friends_board(uid, season):
    import competitive
    if season and season != seasons.current():
        if not isinstance(season,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}",season) or season >= seasons.current():
            raise ValueError("Sezonas nerastas.")
    ids = [uid] + [other for other, _, accepted in related(uid) if accepted]
    source = "karma_season_rank" if season else "rank_players"
    match = " AND r.season=?" if season else ""
    rows = ac.DB.execute(
        "SELECT u.id,u.profile,r.points,r.played,r.wins FROM karma_users u LEFT JOIN "
        + source + " r ON r.account='acct:'||u.id" + match
        + " WHERE u.id IN (" + ",".join("?" for _ in ids) + ")",
        tuple(([season] if season else []) + ids))
    players = [competitive.profile_summary(i,raw,(rp or 0,n or 0,w or 0))
               for i,raw,rp,n,w in rows]
    ordered = sorted((p for p in players if p["rankPlayed"]>=5),
                     key=lambda p:(-p["rp"],-p["rankWins"],p["id"]))
    for pos,p in enumerate(ordered,1):
        p["position"]=pos
    return dict(items=ordered, total=len(ordered), me=next(p for p in players if p["id"]==uid))


def invite(uid, other, code):
    if not uid or not comp.valid_id(other) or relationship(uid,other) != "friend":
        raise ValueError("Kviesti galima tik draugą.")
    if not isinstance(code,str) or not valid_room(code,uid):
        raise ValueError("Šiame kambaryje kviesti negalima.")
    if any(p.get("uid") == other for p in ROOMS[code]["players"]):
        raise ValueError("Draugas jau kambaryje.")
    db = ac.DB
    t = int(time.time())
    db.execute("DELETE FROM karma_invites WHERE expires<=?", (t,))
    if db.execute("SELECT 1 FROM karma_invites WHERE sender=? AND recipient=? AND room=?",
                  (uid, other, code)).fetchone():
        raise ValueError("Pakvietimas jau išsiųstas.")
    if db.execute("SELECT COUNT(*) FROM karma_invites WHERE sender=?", (uid,)).fetchone()[0] >= 20:
        raise ValueError("Per daug aktyvių pakvietimų.")
    db.execute("INSERT INTO karma_invites VALUES(?,?,?,?,?)",
               (secrets.token_hex(12),uid,other,code,t+120))
