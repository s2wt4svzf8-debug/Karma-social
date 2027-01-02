"""Authenticated loopback checks. No cloud accounts, payments, ads or external traffic."""
from pathlib import Path
import gzip
from unittest.mock import patch
from test_160 import a, ac, web, account, ClientSession, asyncio, read, choose
import social, seasons, karma_progress as journey


def rewards(bonus=False):
    uid,_ = account()
    game = dict(matchId="weekly",phase="finished",order=[0,1],rules=dict(variant="classic"),
                players=[dict(uid=uid,accountRound=dict(special2=2,burns=1)),dict()])
    ac.settle(game)
    before=ac.user(uid)
    game["accountSettled"]=False
    ac.settle(game)
    assert ac.user(uid)==before
    game.update(matchId="abandoned",accountSettled=False,forfeits=[0])
    ac.settle(game)
    assert ac.user(uid)["goals"]==before["goals"]
    for i in range(9):
        game.update(matchId=f"week-{i}",accountSettled=False,forfeits=[])
        ac.settle(game)
    p=ac.user(uid)["profile"]
    data=journey.goals(p)
    assert all(g["target"]==g["n"] for g in data["weekly"])
    xp=p["xp"]
    for goal in data["weekly"]:
        journey.claim(p,dict(accountId=uid,week=data["week"],track="weekly",id=goal["id"]),uid)
    assert p["xp"]==xp+(820 if bonus else 720) and p["journey"]["totals"]["weeks"]==1
    earned=journey.goals(p)["badges"]
    with patch.object(journey,"period",return_value="2099-01-05"):
        new=journey.goals(p)
        assert not any(x["n"] or x["claimed"] for x in new["weekly"])
        assert new["badges"]==earned
    print("PASS 10 receipts, replay, forfeit, weekly XP, UTC reset and permanent achievements")


async def test():
    import sys
    expected_version=sys.argv[1] if len(sys.argv)>1 else "1.20.0"
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        base="http://127.0.0.1:"+str(site._server.sockets[0].getsockname()[1])
        a.runtime_tasks["ticker"].cancel()
        a.sim_time=a.now()
        a.now=lambda:a.sim_time
        (alice,h1),(bob,h2),(third,h3)=account(),account(),account()
        async with ClientSession() as c:
            async def post(h,op,expected=200,path="social",**body):
                async with c.post(base+"/api/"+path,headers=h,json=dict(op=op,**body)) as res:
                    data=await res.json()
                    assert res.status==expected,(op,res.status,data.get("error"))
                    return data
            async with c.get(base+"/health") as res:assert (await res.json())["version"]==expected_version
            await post({},"state",401)
            await post(h1,"request",id=bob)
            assert (await post(h2,"state",visible=True))["incoming"][0]["id"]==alice
            await post(h2,"accept",id=alice)
            assert (await post(h1,"state",visible=True))["friends"][0]["online"]
            assert "online" not in (await post(h3,"search",q=alice))["results"][0]
            with ac.DB:
                for uid,rp in [(alice,230),(bob,450),(third,800)]:
                    ac.DB.execute("INSERT INTO rank_players(account,points,played,wins) VALUES(?,?,5,3)",(ac.rank_id(uid),rp))
                    for _ in range(5):seasons.record(ac.DB,ac.rank_id(uid),rp//5,True,seasons.current())
            for op in ["friends_board","season"]:
                data=await post(h1,op,friends=True)
                assert [p["id"] for p in data["items"]]==[bob,alice] and data["me"]["position"]==2
            assert (await post(h1,"season"))["me"]["position"]==3
            print("PASS presence privacy, global vs friends, lifetime and monthly ranks")
            x=await c.ws_connect(base+"/ws",headers=h1)
            y=await c.ws_connect(base+"/ws",headers=h2)
            create=dict(op="create",variant="classic",max=2,timer=15,equal=True,refill=True,public=False)
            await x.send_json(dict(create,inviteFriend=third))
            await read(x,"error")
            assert not a.ROOMS
            await x.send_json(dict(create,inviteFriend=bob))
            await read(x,"invited")
            code=(await read(x,"session"))["code"]
            r=a.ROOMS[code]
            snap=await post(h2,"state")
            inv=snap["invites"][0]
            assert inv["capacity"]==2 and snap["friends"][0]["activity"]=="lobby"
            assert "room" not in inv and not r["public"]
            await post(h3,"join_invite",400,id=inv["id"])
            await post(h1,"invite",400,id=bob,room=code)
            assert (await post(h2,"join_invite",id=inv["id"]))["room"]==code
            await post(h2,"join_invite",400,id=inv["id"])
            await y.send_json(dict(op="join",code=code))
            await read(y,"session")
            await y.send_json(dict(op="ready",value=True))
            while True:
                q=await read(x)
                if len(q["players"])==2 and q["players"][1]["ready"]:break
            await x.send_json(dict(op="start"))
            for ws in [x,y]:await read(ws,phase="playing")
            social.PRESENCE.clear()
            assert (await post(h2,"state"))["friends"][0]["activity"]=="playing"
            mid=r["matchId"]
            r.update(introUntil=0)
            while r["phase"]=="playing":
                assert r["moves"]<2000
                a.sim_time+=1
                r.update(specialUntil=0,endAt=a.now()+60)
                i=r["turn"]
                n=r["moves"]
                await [x,y][i].send_json(dict(op="move",expectedMoves=n,matchId=mid,**choose(a.public_view(r,i))))
                for ws in [x,y]:await read(ws,moves=n+1)
            assert not a.settlement_pending(r)
            old=ac.user(alice)
            args=dict(accountId=alice,track="badges",id="debut",week=old["goals"]["week"],xp=99999)
            async def claim(status,**changes):
                return await post(h1,"journey",status,"accounts/change",**{**args,**changes})
            await claim(400,id="regular")
            await claim(400,accountId=bob)
            await claim(400,week="1999-01-04")
            assert (await claim(200))["account"]["profile"]["xp"]==old["profile"]["xp"]+50
            await claim(400)
            assert ac.user(alice)["profile"]["xp"]==old["profile"]["xp"]+50
            for cancel in [False,True,False]:
                await x.send_json(dict(op="rematch",matchId=mid,cancel=cancel))
                for ws in [x,y]:
                    view=await read(ws,phase="finished")
                    assert view["rematchSeats"]==([] if cancel else [0])
            await y.send_json(dict(op="rematch",matchId=mid))
            for ws in [x,y]:
                q=await read(ws,phase="playing")
                assert q["matchId"]!=mid and q["rematchVotes"]==0 and q["code"]==code
            await x.close()
            await y.close()
            print("PASS friend invite, rollback, private lobby, real moves, XP ownership, vote, cancel and rematch")
        rewards(expected_version in ("1.60.0","1.70.0"))
        for asset in ["social.js","social.css","game.js","notifications.js","competitive.js","online.js","index.html"]:
            path=Path("public")/asset
            assert gzip.decompress(Path(str(path)+".gz").read_bytes())==path.read_bytes()
    finally:await runner.cleanup()

if __name__=="__main__":asyncio.run(asyncio.wait_for(test(),35))
