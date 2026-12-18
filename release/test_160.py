"""Loopback only. No live credentials, cloud data or external hosts."""
import asyncio, json, os, secrets, tempfile, time
from aiohttp import ClientSession, web
tmp=tempfile.TemporaryDirectory()
os.environ.update(KARMA_STORAGE="sqlite",KARMA_RANK_DB=tmp.name+"/check.db",
    KARMA_REQUIRE_CLOUD="",KARMA_PUBLIC_URL="",KARMA_ALLOWED_ORIGINS="")
import app as a
import accounts as ac

async def read(ws,kind="state",**match):
    async with asyncio.timeout(5):
        while True:
            x=await ws.receive_json()
            assert not (x["type"]=="error" and kind!="error"),x.get("message")
            if x["type"]==kind and all(x.get(k)==v for k,v in match.items()):return x

def verify(q,room):
    for i,p in enumerate(q["players"]):
        assert ("hand" in p)==(i==q["you"])
        assert ("credits" in p)==(i==q["you"])
        assert all(type(v) is bool for v in p["down"])
        assert not {"token","uid","account"} & p.keys()
    assert q["players"][q["you"]]["hand"]==room["players"][q["you"]]["hand"]
    assert q["moves"]==room["moves"] and q["matchId"]==room["matchId"]
    assert q["turn"]==room["turn"] and q["pile"]==room["pile"]

def account():
    uid=secrets.token_hex(12)
    cookie=secrets.token_urlsafe(32)
    with ac.DB:
        ac.DB.execute("INSERT INTO karma_users(id,profile,bank,credits) VALUES(?,?,25000,10)",
                      (uid,json.dumps(ac.fresh("Tester"))))
        ac.DB.execute("INSERT INTO karma_sessions VALUES(?,?,?)",(ac.digest(cookie),uid,int(time.time())+600))
    return uid,{"Cookie":ac.COOKIE+"="+cookie}

def choose(q):
    me=q["players"][q["you"]]
    top=q["pile"][-1] if q["pile"] else None
    def legal(c):
        return not top or c["r"] in ("2","3","10") or top["r"]=="2" or a.rank(c)>=a.rank(top)
    if me["hand"]:
        cards=[c for c in me["hand"] if legal(c)]
        if not cards:return dict(kind="take")
        ordinary=[c for c in cards if c["r"] not in ("2","3","10")]
        card=min(ordinary or cards,key=a.rank)
        if q["moves"]>=60 and secrets.randbelow(5)==0:card=secrets.choice(cards)
        group=[c["id"] for c in cards if c["r"]==card["r"]]
        if len(group)==2 and (not top or top["r"]!=card["r"]):group=group[:1]
        return dict(kind="play",zone="hand",ids=group)
    if any(me["up"]):
        options=[j for j,c in enumerate(me["up"]) if c]
        j=next((j for j in options if legal(me["up"][j])),options[0])
        return dict(kind="play",zone="up",index=j)
    return dict(kind="play",zone="down",index=me["down"].index(True))

async def match(client,url,variant,seats,solo=False):
    ranked=variant=="ranked"
    count=1 if solo else seats
    users=[account() for _ in range(count)]
    async def connect(i):return await client.ws_connect(url,headers=users[i][1])
    peers=[await connect(i) for i in range(count)]
    tickets=[]
    stake=100 if solo and variant not in ("adventure","showdown","knockout") else 0
    if ranked:
        for ws in peers:await ws.send_json(dict(op="queue_join",size=seats))
        code=(await read(peers[0],"match_found"))["code"]
    for i,ws in enumerate(peers):
        if not i and not ranked:
            await ws.send_json(dict(op="solo" if solo else "create",variant=variant,max=seats,
                stage=0,chaos=["reverse","freeze","shuffle","switch"],stake=stake,refill=True,equal=True))
        else:
            await ws.send_json(dict(op="join",code=code))
        ticket=await read(ws,"session")
        tickets.append(ticket)
        code=ticket["code"]
        r=a.ROOMS[code]
        if i and not ranked:await ws.send_json(dict(op="ready",value=True))
    if not solo and not ranked:
        while True:
            lobby=await read(peers[0])
            if len(lobby["players"])==seats and all(p["ready"] for p in lobby["players"]):break
        await peers[0].close()
        while r["players"][0]["ws"] is not None:await asyncio.sleep(.001)
        assert r["phase"]=="lobby" and len(r["players"])==seats
        peers[0]=await connect(0)
        await peers[0].send_json(dict(op="join",code=code,token=tickets[0]["token"]))
        await read(peers[0],"session")
        assert (await read(peers[0]))["players"][0]["host"]
        await peers[0].send_json(dict(op="start"))
    views=[await read(ws,phase="playing") for ws in peers]
    assert r["rules"].get("ranked")==ranked
    if not ranked:assert r["rules"]["variant"]==variant
    for v in views:verify(v,r)
    r.update(introUntil=0,endAt=a.now()+60)
    match_id=r["matchId"]
    if count>1:
        await peers[1].send_json(dict(op="move",expectedMoves=0,matchId=match_id,**choose(views[1])))
        assert (await read(peers[1],"error"))["op"]=="move" and r["moves"]==0
    peek=dict(op="peek",kind="one",target=1,requestId="p1",matchId=match_id)
    await peers[0].send_json(peek)
    cost=0
    if ranked:
        assert (await read(peers[0],"error"))["op"]=="peek"
    else:
        response=await read(peers[0],"peek_result")
        cost=int(bool(r["players"][1]["hand"]))
        assert response["requestId"]=="p1" and response["cost"]==cost
        if cost:await read(peers[0])
    # Send the first move and disconnect before reading its confirmation.
    first=dict(op="move",expectedMoves=0,matchId=match_id,**choose(views[0]))
    await peers[0].send_json(first)
    for ws in peers[1:]:await read(ws,moves=1)
    while r["moves"]!=1:await asyncio.sleep(.001)
    await peers[0].close()
    peers[0]=await connect(0)
    await peers[0].send_json(dict(op="join",code=code,token=tickets[0]["token"]))
    await read(peers[0],"session")
    verify(await read(peers[0],moves=1),r)
    await peers[0].send_json(first)
    assert (await read(peers[0],"error"))["op"]=="move"
    verify(await read(peers[0],moves=1),r)
    await peers[0].send_json(peek)
    assert (await read(peers[0],"error"))["op"]=="peek"
    assert ac.user(users[0][0])["wallet"]==dict(bank=25000-stake,credits=10-cost)
    # Drive a complete match on a synthetic server clock. Read only the
    # acting client's private state when choosing each human move.
    while r["phase"]=="playing":
        assert r["moves"]<3000
        a.sim_time+=1
        r.update(specialUntil=0,endAt=a.now()+60)
        i=r["turn"]
        expected=r["moves"]+1
        if i>=count:
            r["endAt"]=a.now()-.01
            await a.tick_room(r,a.now())
        else:
            view=a.public_view(r,i)
            await peers[i].send_json(dict(op="move",expectedMoves=r["moves"],matchId=match_id,**choose(view)))
        for ws in peers:
            q=await read(ws,moves=expected)
            verify(q,r)
    assert not a.settlement_pending(r)
    assert sorted(r["order"])==list(range(len(r["players"])))
    before=[ac.user(uid) for uid,_ in users]
    if stake:
        delta=r["bankResults"][0]
        assert before[0]["wallet"]["bank"]==25000+delta
        assert ac.DB.execute("SELECT COUNT(*) FROM karma_stakes WHERE match_id=?",(match_id,)).fetchone()[0]==0
    assert ac.DB.execute("SELECT COUNT(*) FROM karma_matches WHERE match_id=?",(match_id,)).fetchone()[0]==count
    if ranked:assert ac.DB.execute("SELECT COUNT(*) FROM ranked_results WHERE match_id=?",(match_id,)).fetchone()[0]==count
    # Retry finalization without in-memory flags. Durable receipts must win.
    r.update(accountSettled=False,rankedSettled=False,competitiveRecorded=False)
    await a.broadcast(r)
    if stake:assert r["bankResults"][0]==delta
    assert [ac.user(uid) for uid,_ in users]==before
    for ws in peers:
        await read(ws,phase="finished")
        await ws.close()
    print("PASS",variant,"solo" if solo else "online",count,"clients",r["moves"],"moves",flush=True)

async def isolation():
    class Slow:
        closed=False
        async def send_json(self,_):await asyncio.Event().wait()
        async def close(self,**kw):self.closed=True
    sock=Slow()
    timeout=a.SEND_TIMEOUT
    a.SEND_TIMEOUT=.03
    old=a.tick_room
    ok=asyncio.Event()
    async def step(room,t):
        if room["code"]=="slow":await a._deliver(sock,{})
        elif room["code"]=="fast":ok.set()
    try:
        for key in ("slow","fast"):a.ROOMS[key]=dict(code=key,phase="playing")
        a.tick_room=step
        a.schedule_room_ticks()
        await asyncio.wait_for(ok.wait(),1)
        assert not sock.closed
        await asyncio.gather(*list(a._room_jobs.values()))
        async with asyncio.timeout(1):
            while not sock.closed:await asyncio.sleep(.001)
    finally:
        a.tick_room=old
        a.SEND_TIMEOUT=timeout
        for key in ("slow","fast"):a.ROOMS.pop(key,None)
    print("PASS blocked peer isolation, bounded retirement")

async def lifecycle(client,url):
    # Expire only the absent seat, elect a connected host, then release on leave.
    host=await client.ws_connect(url,headers=account()[1])
    other=await client.ws_connect(url,headers=account()[1])
    await host.send_json(dict(op="create",public=True,max=3))
    code=(await read(host,"session"))["code"]
    r=a.ROOMS[code]
    await other.send_json(dict(op="join",code=code))
    await read(other,"session")
    await read(other)
    await host.close()
    await read(other)
    assert r["players"][0]["ws"] is None
    t=r["players"][0]["disconnectedAt"]
    await a.tick_room(r,t+a.LOBBY_GRACE_SECONDS-.01)
    assert len(r["players"])==2 and all(x["code"]!=code for x in a.public_room_list())
    await a.tick_room(r,t+a.LOBBY_GRACE_SECONDS)
    restored=await read(other)
    assert len(restored["players"])==1 and restored["you"]==0 and restored["players"][0]["host"]
    await other.send_json(dict(op="leave"))
    await read(other,"left")
    assert code not in a.ROOMS
    await other.close()
    print("PASS waiting-room grace period, host transfer and explicit leave")
    # Revocation before and during a broadcast both invalidate the saved balance.
    class Peer:
        closed=False
    from types import SimpleNamespace
    seats=[]
    for j in range(3):
        uid,h=account()
        w=Peer()
        w.karma_uid=uid
        w.karma_auth_request=SimpleNamespace(cookies={ac.COOKIE:h["Cookie"].split("=",1)[1]})
        seats.append((j,dict(uid=uid,ws=w)))
    with ac.DB:ac.DB.execute("DELETE FROM karma_sessions WHERE user_id=?",(seats[1][1]["uid"],))
    queries=[]
    ac.DB.set_trace_callback(queries.append)
    values=a.peer_balances(seats)
    ac.DB.set_trace_callback(None)
    assert len(queries)==1 and [values[p["ws"]][0] for _,p in seats]==[10,None,10]
    await asyncio.sleep(0)
    assert not values
    print("PASS one lookup for three peers, expired login excluded, no cross-turn cache")

def money():
    uid,_=account()
    mid=secrets.token_hex(8)
    ac.stake_start(uid,mid,100)
    r=dict(matchId=mid,phase="finished",order=[0,1],rules=dict(variant="classic",solo=True,stake=110),
           players=[dict(uid=uid),dict(bot=True)])
    old=ac.user(uid)
    try:ac.settle(r)
    except ValueError:pass
    else:raise AssertionError("Mismatched stake")
    assert ac.user(uid)==old and not r.get("accountSettled")
    r["rules"]["stake"]=100
    ac.settle(r)
    after=ac.user(uid)
    assert after["wallet"]["bank"]==25100 and after["profile"]["xp"]==70
    ac.settle(r)
    assert ac.user(uid)==after
    # Crash recovery: settled receipts cannot also be refunded.
    with ac.DB:ac.DB.execute("INSERT INTO karma_stakes VALUES(?,?,?)",(mid,uid,100))
    ac.stake_start(uid,secrets.token_hex(8),200)
    ac.init(ac.DB)
    ac.init(ac.DB)
    assert ac.user(uid)==after
    print("PASS reservation mismatch, payout and XP once, restart refund once")

async def boundary(client,url):
    _,h=account()
    host=await client.ws_connect(url,headers=h)
    uid,h2=account()
    peer=await client.ws_connect(url,headers=h2)
    await host.send_json(dict(op="create",max=2))
    code=(await read(host,"session"))["code"]
    room=a.ROOMS[code]
    await peer.send_json(dict(op="join",code=code))
    ticket=await read(peer,"session")
    await read(peer)
    await peer.send_json(dict(op="ready",value="false"))
    assert (await read(peer,"error"))["op"]=="ready" and not room["players"][1]["ready"]
    await peer.send_json(dict(op="ready",value=True))
    await read(peer)
    await host.send_json(dict(op="start"))
    await read(host,phase="playing")
    await read(peer,phase="playing")
    room.update(introUntil=0,endAt=a.now()+60)
    # Zero-cost response IDs cannot be re-used after the player draws.
    p=room["players"][0]
    hand=p["hand"]
    p["hand"]=[]
    peek=dict(op="peek",kind="one",target=0,requestId="zero",matchId=room["matchId"])
    await peer.send_json(peek)
    reply=await read(peer,"peek_result")
    assert reply["cost"]==0 and reply["targets"]==[]
    p["hand"]=hand
    await peer.send_json(peek)
    assert (await read(peer,"error"))["op"]=="peek"
    assert ac.user(uid)["wallet"]["credits"]==10
    await peer.close()
    await read(host)
    a.sim_time+=a.RECONNECT_GRACE_SECONDS
    peer=await client.ws_connect(url,headers=h2)
    await peer.send_json(dict(op="join",code=code,token=ticket["token"]))
    await read(peer,"session")
    q=await read(peer,phase="finished")
    assert q["forfeited"] and room["forfeits"]==[1]
    await a.tick_room(room,a.now())
    assert ac.user(uid)["profile"]["stats"]["forfeits"]==1
    assert ac.user(uid)["profile"]["xp"]==0
    await host.close()
    await peer.close()
    print("PASS strict ready state, zero-cost peek replay, 90s reconnect boundary and single forfeit")

async def main():
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        url="http://127.0.0.1:%s/ws"%site._server.sockets[0].getsockname()[1]
        a.runtime_tasks["ticker"].cancel()
        a.sim_time=a.now()
        a.now=lambda:a.sim_time
        money()
        await isolation()
        async with ClientSession() as c:
            await lifecycle(c,url)
            await boundary(c,url)
            for name in ("classic","express","chaos","duo","ranked"):
                for n in ([4] if name=="duo" else [2,3,4]):
                    await match(c,url,name,n)
            for name in ac.MODE_KEYS:await match(c,url,name,4 if name=="duo" else 3,True)
    finally:await runner.cleanup()

if __name__=="__main__":asyncio.run(asyncio.wait_for(main(),75))
