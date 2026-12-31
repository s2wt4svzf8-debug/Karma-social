"""Timer boundaries and socket ownership, local SQLite only."""
from test_160 import a, web, asyncio, ClientSession, read
from unittest.mock import patch
from pathlib import Path
import gzip

def boundaries():
    with patch.object(a,"now",return_value=100) as t:
        for seconds in (10,15,20,30):
            r=dict(phase="playing",players=[{},{}],turn=1,moves=3,matchId="test",
                   rules=dict(timer=seconds),soundEvents=["draw"])
            msg=dict(matchId="test",expectedMoves=3)
            t.return_value=100
            a.clock(r)
            cap=r["endAt"]
            assert cap==100+seconds+1.1
            r["specialUntil"]=100.5
            assert not a.start_decision(r,1,msg)
            t.return_value=100.61
            assert not a.start_decision(r,0,msg)
            for bad in (dict(expectedMoves=2),dict(expectedMoves=True),dict(matchId='old')):
                assert not a.start_decision(r,1,{**msg,**bad})
            q=a.start_decision(r,1,msg)
            assert q["deadline"]-q["now"]==seconds*1000
            t.return_value=105
            assert not a.start_decision(r,1,msg) and r["endAt"]==100.61+seconds
            a.clock(r)
            limit=r["endAt"]
            t.return_value=108
            a.start_decision(r,1,msg)
            assert r["endAt"]==limit
            r["players"][1]["bot"]=True
            a.clock(r)
            assert not r["turnPending"] and r["endAt"]==108.9
    for name in ('online.js','game.js','index.html','karma-config.js'):
        path=Path('public')/name
        assert gzip.decompress(Path(str(path)+'.gz').read_bytes())==path.read_bytes()
    assert "karma-v1301" in Path("public/sw.js").read_text()
    print("PASS 10/15/20/30s, stale, duplicate, wrong seat, special hold, hard limit and bot delay")

async def run():
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        url="http://127.0.0.1:"+str(site._server.sockets[0].getsockname()[1])
        async with ClientSession() as c:
            peers=[await c.ws_connect(url+'/ws') for _ in range(2)]
            x,y=peers
            await x.send_json(dict(op="create",max=2,variant="classic",timer=10,refill=True,equal=True))
            code=(await read(x,"session"))["code"]
            await y.send_json(dict(op="join",code=code))
            await read(y,"session")
            await y.send_json(dict(op="ready",value=True))
            while True:
                players=(await read(x))["players"]
                if len(players)==2 and all(p["ready"] for p in players):
                    break
            await x.send_json(dict(op="start"))
            for peer in peers:await read(peer,phase="playing")
            r=a.ROOMS[code]
            r["introUntil"]=0
            a.clock(r)
            msg=dict(op="turn_ready",expectedMoves=0,matchId=r["matchId"])
            await y.send_json(msg)
            await y.send_json(dict(op="sync_state",syncId=1))
            assert (await read(y,syncId=1))["turnPending"]
            await x.send_json(msg)
            first=await read(x,"turn_clock")
            assert first==await read(y,"turn_clock")
            assert first['deadline']-first['now']==10000
            await x.send_json(msg)
            await x.send_json(dict(op="sync_state",syncId=2))
            q=await read(x,syncId=2)
            assert not q["turnPending"] and q["deadline"]==first["deadline"]
            print("PASS two sockets, shared deadline, one approval per turn, no reset on sync")
    finally:
        await runner.cleanup()

if __name__=="__main__":
    boundaries()
    asyncio.run(asyncio.wait_for(run(),12))
