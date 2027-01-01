"""Recovery contract against a disposable loopback app. No production identities."""
from test_160 import a,ac,web,account,ClientSession,asyncio,read,verify
import rewards
from unittest.mock import patch

async def run():
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        root="http://127.0.0.1:%s"%site._server.sockets[0].getsockname()[1]
        async with ClientSession() as c:
            async def peer(h):
                return await c.ws_connect(root+"/ws",headers=h)
            async def hint(h):
                async with c.post(root+"/api/accounts/me",headers=h,json={}) as r:
                    assert r.status==200
                    return (await r.json()).get("activeRoom")
            async def leave(ws):
                await ws.send_json(dict(op="leave"))
                await read(ws,"left")
                await ws.close()
            uid,h=account()
            _,other=account()
            host=await peer(h)
            await host.send_json(dict(op="solo",variant="classic",max=3,stake=100,refill=True,equal=True))
            ticket=await read(host,"session")
            state=await read(host)
            r=a.ROOMS[ticket["code"]]
            assert ac.user(uid)["wallet"]["bank"]==24900
            await host.close()
            info=await hint(h)
            assert info==dict(code=r["code"],matchId=r["matchId"],phase="playing")
            assert not await hint(other) and not await hint({})
            req=dict(op="join",code=info["code"],resumeOnly=True,resumeMatch=info["matchId"])
            for headers in [other,{}]:
                stranger=await peer(headers)
                await stranger.send_json(dict(req,token=ticket["token"]))
                assert not (await read(stranger,"error")).get("activeRoom")
                await stranger.close()
            host=await peer(h)
            await host.send_json(dict(op="solo",max=2,stake=100))
            assert (await read(host,"error"))["activeRoom"]==info
            await host.send_json(req)
            assert (await read(host,"session"))["token"]==ticket["token"]
            recovered=await read(host)
            verify(recovered,r)
            assert all(state[k]==recovered[k] for k in ("deadline","matchId","moves","turn","you"))
            assert ac.user(uid)["wallet"]["bank"]==24900
            replacement=await peer(h)
            await replacement.send_json(req)
            await read(replacement,"session")
            verify(await read(replacement),r)
            await host.close()
            assert r["players"][0]["ws"] is not None
            await leave(replacement)
            assert not await hint(h)
            assert ac.user(uid)["wallet"]["bank"]==24900
            print("PASS automatic account recovery, wrong identity denied, one stake, same deadline, tab handoff")
            host=await peer(h)
            await host.send_json(dict(op="create",max=3,timer=10,variant="classic",refill=True,equal=True))
            code=(await read(host,"session"))["code"]
            r=a.ROOMS[code]
            guests=[]
            for _ in range(2):
                g=await peer({})
                await g.send_json(dict(op="join",code=code))
                t=await read(g,"session")
                await g.send_json(dict(op="ready",value=True))
                await read(g)
                guests.append((g,t))
            while True:
                q=await read(host)
                if len(q["players"])==3 and all(p["ready"] for p in q["players"]):break
            await host.send_json(dict(op="start"))
            q=await read(host,phase="playing")
            await guests[0][0].close()
            guest=await peer({})
            resume=dict(op="join",code=code,resumeMatch=q["matchId"],resumeOnly=True)
            await guest.send_json(resume)
            await read(guest,"error")
            await guest.send_json(dict(resume,token=guests[0][1]["token"]))
            await read(guest,"session")
            verify(await read(guest),r)
            assert len(r["players"])==3
            await leave(host)
            assert r["phase"]=="playing" and r["forfeits"]==[0]
            assert not a.account_busy(uid) and not rewards.in_match(uid) and not await hint(h)
            fresh=await peer(h)
            await fresh.send_json(dict(op="solo",variant="classic",max=2,stake=0))
            new=await read(fresh,"session")
            assert new["code"]!=code
            await leave(guest)
            assert r["phase"]=="finished" and r["accountSettled"]
            assert (await hint(h))["code"]==new["code"]
            await leave(fresh)
            await guests[1][0].close()
            print("PASS guest restore requires seat token, explicit exit frees account during three-player game")
            before=ac.user(uid)
            s=rewards.state(uid)
            rewards.action(uid,"daily",{})
            after=ac.user(uid)
            assert after["wallet"]["bank"]==before["wallet"]["bank"]+500
            with patch.object(rewards,"state",return_value=s):
                try:rewards.action(uid,"daily",{})
                except ValueError:pass
                else:raise AssertionError("Duplicate daily credit")
            assert ac.user(uid)==after
            bad=dict(phase="finished",order=[0,1],forfeits=[1,1],players=[{"uid":uid},{}],
                     rules={"variant":"classic"},matchId="invalid")
            try:ac.settle(bad)
            except ValueError:pass
            else:raise AssertionError("Invalid forfeits")
            assert ac.user(uid)==after
            assert await hint(h) is None
            print("PASS daily claim guarded even on stale state, invalid results do not change balances")
    finally:await runner.cleanup()

if __name__=="__main__":asyncio.run(asyncio.wait_for(run(),25))
