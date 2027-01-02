"""Loopback cups, tied ranks and private account progression. No live services."""
from test_160 import a, ac, account, web, asyncio, ClientSession, read
import seasons, karma_progress, datetime
from pathlib import Path
import gzip

def standings():
    uid, _ = account()
    peer, _ = account()
    players = [dict(uid=u, account=ac.rank_id(u)) for u in (uid,peer)]
    r=dict(players=players, order=[0,1], phase="finished", rules=dict(ranked=True), autoMatch=True)
    for i in range(12):
        r.update(matchId="weekly-"+str(i),forfeits=[1] if i==0 else [])
        for retry in range(2):
            r.update(rankedSettled=False)
            a.settle_ranked(r)
            assert r["rankedSettled"]
    board=seasons.cup_board(uid)
    assert board["me"]["points"]==60 and board["me"]["played"]==10
    assert board["items"][1]["points"]==0 and board["items"][1]["played"]==10
    with ac.DB:
        for u in [uid,peer]:
            seasons.record_cup(ac.DB,seasons.cup_week(True),ac.rank_id(u),4,2,False)
        seasons.record(ac.DB,ac.rank_id(uid),400,True,"2024-01")
        for _ in range(4):seasons.record(ac.DB,ac.rank_id(uid),0,False,"2024-01")
    prev=seasons.cup_board(uid,True)
    assert [(p["points"],p["position"]) for p in prev["items"]]==[(4,1),(4,1)]
    monthly=seasons.board(uid)
    assert monthly["unclaimed"]==["2024-01"] and monthly["me"]["rankPlayed"]==12
    seasons.claim(uid,"2024-01")
    assert not seasons.open_prizes(uid)
    assert seasons.cup_week()-seasons.cup_week(True)==datetime.timedelta(days=7)
    print("PASS Ranked duplicate receipts, first 10 of 12, weekly reset, ties and monthly reward")

def goals():
    uid,_=account()
    p=ac.user(uid)["profile"]
    for _ in range(50):karma_progress.record(p,{},1,dict(special2=1,burns=1))
    data=karma_progress.goals(p)
    before=p["xp"]
    for key in ["clear5","games","special","online","wins","veteran","clearer"]:
        args=dict(accountId=uid,week=data["week"],track="badges" if key in ("veteran","clearer") else "weekly",id=key)
        karma_progress.claim(p,args,uid)
        try:karma_progress.claim(p,args,uid)
        except ValueError:pass
        else:raise AssertionError("duplicate claim")
    assert p["xp"]-before==1270 and p["journey"]["totals"]["weeks"]==1
    print("PASS bonus mission, week credit once, two new milestones and repeat claims")

async def play(c,url,k,solo,quit=False):
    n=4 if k=="duo" else 2
    users=[account() for _ in range(1 if solo else n)]
    peers=[]
    score=[0,0]
    for rnd in range(4):
        if not rnd or solo:
            peers=[await c.ws_connect(url,headers=h) for uid,h in users]
            await peers[0].send_json(dict(op="solo" if solo else "create",variant=k,event=k,
                max=3,stake=0,cupScore=[2,2],equal=False,refill=False))
            ticket=await read(peers[0],"session")
            code=ticket["code"]
            r=a.ROOMS[code]
            for ws in peers[1:]:
                await ws.send_json(dict(op="join",code=code))
                await read(ws,"session")
                await ws.send_json(dict(op="ready",value=True))
            if not solo:
                while True:
                    q=await read(peers[0])
                    if len(q["players"])==n and all(p["ready"] for p in q["players"]):break
                await peers[0].send_json(dict(op="start"))
        else:
            for ws in peers:await ws.send_json(dict(op="rematch",matchId=mid))
        for ws in peers:
            q=await read(ws,phase="playing")
            assert q["rules"]["cupScore"]==score and q["rules"]["equal"]
            assert q["rules"]["refill"]==(k!="express") and len(q["players"])==n
        mid=r["matchId"]
        if quit:
            await peers[0].send_json(dict(op="leave"))
            await read(peers[0],"left")
            assert r["phase"]=="finished" and r["rules"]["cupScore"]==[0,2]
            if solo: assert ac.user(users[0][0])["profile"]["cups"][k]["status"]=="lost"
            print("PASS forfeit",k,solo)
            break
        if not rnd:
            await peers[0].close()
            peers[0]=await c.ws_connect(url,headers=users[0][1])
            await peers[0].send_json(dict(op="join",code=code,token=ticket["token"]))
            await read(peers[0],"session")
            assert (await read(peers[0],phase="playing"))["matchId"]==mid
        r.update(introUntil=0)
        while r["phase"]=="playing":
            assert r["moves"]<4000
            a.sim_time+=1
            r.update(specialUntil=0,endAt=a.now()+60)
            a.bot_turn(r)
        side=r["teamWinner"] if n==4 else r["order"][0]
        score[side]+=1
        for retry in range(2):
            r.update(accountSettled=False,competitiveRecorded=False)
            await a.broadcast(r)
            for i,ws in enumerate(peers):
                q=await read(ws,phase="finished")
                assert not q["savingResult"] and q["rules"]["cupScore"]==score
                p=ac.user(users[i][0])["profile"]
                assert p.get("cupTitles",{}).get(k,0)==int(score[i%2]==2)
                if solo:assert p["cups"][k]["score"]==score
                else:assert k not in p.get("cups",{})
        if max(score)==2:
            if not solo:
                for ws in peers:await ws.send_json(dict(op="rematch",matchId=mid))
                for ws in peers:assert (await read(ws,phase="playing"))["rules"]["cupScore"]==[0,0]
            print("PASS",k,"bots" if solo else "private",score,"reconnect, replay, title and reset")
            break
        if solo:await peers[0].close()
    else:raise AssertionError("series never ended")
    for ws in peers:await ws.close()

async def social(c,base):
    (uid,h),(other,h2)=account(),account()
    async def post(headers,op,status=200,**body):
        async with c.post(base+"/api/social",headers=headers,json=dict(op=op,**body)) as res:
            data=await res.json()
            assert res.status==status,(op,res.status,data.get("error"))
            return data
    assert (await post(h,"cup"))["me"]["played"]==0
    assert (await post(h,"cup",previous=True))["previous"]
    assert (await post(h,"profile",id=other))["modes"]==[]
    await post(h,"request",id=other)
    await post(h2,"accept",id=uid)
    ws=await c.ws_connect(base+"/ws",headers=h)
    await ws.send_json(dict(op="create",variant="express",event="express",inviteFriend=other))
    await read(ws,"invited")
    await read(ws,"session")
    ticket=(await post(h,"state"))["friends"][0]["sentInvite"]["id"]
    await post(h2,"withdraw_invite",400,id=ticket)
    await post(h,"withdraw_invite",id=ticket)
    assert not (await post(h2,"state"))["invites"]
    await ws.close()
    print("PASS cup API, profiles and invitation withdrawal by sender only")

def knockout():
    uid,_=account()
    for n in [4,3,2]:
        m,rules=a.mode_rules(dict(variant="knockout"),4,uid,True)
        assert m==n
        room=dict(rules=dict(rules,solo=True),players=[dict(uid=uid)]+[dict(bot=True) for _ in range(n-1)],
                  order=list(range(n)),phase="finished",matchId="knockout-"+str(n))
        for _ in range(2):
            room["accountSettled"]=False
            ac.settle(room)
    p=ac.user(uid)["profile"]
    assert p["series"]["knockout"]["status"]=="won" and p["seriesTitles"]["knockout"]==1
    print("PASS Knockout 4 to 3 to 2, one title")

async def main():
    for path in Path("public").glob("*.gz"):
        if path.with_suffix("").suffix in (".html",".css",".js"):
            assert gzip.decompress(path.read_bytes())==path.with_suffix("").read_bytes(),path
    assert a.VERSION==(__import__("sys").argv[1] if len(__import__("sys").argv)>1 else "1.60.0")
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        base="http://127.0.0.1:%s"%site._server.sockets[0].getsockname()[1]
        a.runtime_tasks["ticker"].cancel()
        a.sim_time=a.now()
        a.now=lambda:a.sim_time
        standings()
        goals()
        knockout()
        async with ClientSession() as c:
            await social(c,base)
            for k in ("express","chaos","duo"):
                for solo in (False,True):
                    await play(c,base+"/ws",k,solo)
                    await play(c,base+"/ws",k,solo,True)
    finally:await runner.cleanup()

if __name__=="__main__":asyncio.run(asyncio.wait_for(main(),60))
