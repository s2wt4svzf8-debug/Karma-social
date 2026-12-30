"""Online regression and stress harness. Disposable SQLite and loopback only."""
import asyncio, time, sys
from aiohttp import TCPConnector
from test_160 import a, ac, web, ClientSession, account, read, choose, verify

async def main(stress):
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        url="http://127.0.0.1:%s/ws"%site._server.sockets[0].getsockname()[1]
        sizes=[2]*10+[3]*12+[4]*11 if stress else [2,3,4]
        async with ClientSession(connector=TCPConnector(limit=125)) as client:
            async def create(n):
                auth=[account() for i in range(n)]
                peers=[await client.ws_connect(url,headers=h) for _,h in auth]
                tickets=[]
                for i,ws in enumerate(peers):
                    if i:await ws.send_json(dict(op="join",code=code))
                    else:await ws.send_json(dict(op="create",max=n,variant="classic",timer=30,equal=True,refill=True))
                    tickets.append(await read(ws,"session"))
                    code=tickets[0]["code"]
                    if i:await ws.send_json(dict(op="ready",value=True))
                while True:
                    q=await read(peers[0])
                    if len(q["players"])==n and all(p["ready"] for p in q["players"]):break
                await peers[0].send_json(dict(op="start"))
                room=a.ROOMS[code]
                views=[await read(ws,phase="playing") for ws in peers]
                for i,q in enumerate(views):
                    assert q["you"]==i
                    verify(q,room)
                # Skip visual holds only inside this disposable test.
                room.update(introUntil=0,endAt=a.now()+60)
                return peers,room,auth,tickets,views
            tables=await asyncio.gather(*(create(n) for n in sizes))
            delays=[]
            reads=[]
            sizes_wire=[0,0]
            async def move(table):
                peers,r,auth,tickets,views=table
                r.update(specialUntil=0,endAt=a.now()+60)
                i=r["turn"]
                expected=r["moves"]+1
                cmd=dict(op="move",matchId=r["matchId"],expectedMoves=expected-1,**choose(views[i]))
                t=time.perf_counter()
                await peers[i].send_json(cmd)
                for seat,ws in enumerate(peers):
                    q=await read(ws,moves=expected)
                    assert q["you"]==seat and q["deckCount"]==len(r["deck"])
                    verify(q,r)
                    views[seat]=q
                delays.append((time.perf_counter()-t)*1000)
            async def reconnect(table):
                peers,r,auth,tickets,views=table
                seat=len(peers)-1
                await peers[seat].close()
                for ws in peers[:-1]:
                    while (await read(ws))["players"][seat]["connected"]:pass
                ws=peers[seat]=await client.ws_connect(url,headers=auth[seat][1])
                await ws.send_json(dict(op="join",code=r["code"],token=tickets[seat]["token"]))
                await read(ws,"session")
                for i,ws in enumerate(peers):
                    q=await read(ws,moves=r["moves"])
                    assert q["you"]==i and q["players"][seat]["connected"]
                    verify(q,r)
                    views[i]=q
            steps=24 if stress else 4
            db_lag=.002 if "--db-delay" in sys.argv else 0
            for j in range(steps):
                if j==steps//2:await asyncio.gather(*(reconnect(t) for t in tables))
                def trace(s):
                    if "FROM karma_sessions s JOIN karma_users" in s:
                        reads.append(1)
                        if db_lag:time.sleep(db_lag)
                ac.DB.set_trace_callback(trace)
                try:await asyncio.gather(*(move(t) for t in tables))
                finally:ac.DB.set_trace_callback(None)
            delays.sort()
            print("clients",sum(sizes),"rooms",len(sizes),"moves",len(delays),"views",steps*sum(sizes),
                  "reconnected",len(tables),"session reads",len(reads),
                  "all-seat ms p50/p95/max",*(round(delays[int((len(delays)-1)*f)],2) for f in (.5,.95,1)),flush=True)
            if a.VERSION in ("1.9.2","1.9.3","1.9.4","1.9.5","1.9.5.1"):
                assert len(reads)==len(delays)
            if hasattr(a,"_state_json"):
                import json
                for _,_,_,_,views in tables:
                    for q in views:
                        encoded=a._state_json(q)
                        assert json.loads(encoded)==q
                        sizes_wire[0]+=len(json.dumps(q).encode())
                        sizes_wire[1]+=len(encoded.encode())
                print("state bytes for 100 seats" if stress else "state bytes",*sizes_wire)
            # Delay one recipient's transport and time the last healthy peer.
            peers,r,auth,tickets,views=tables[-1]
            slow,fast=[i for i in range(4) if i!=r["turn"]][:2]
            original=a._deliver
            blocked=asyncio.Event()
            resumed=asyncio.Event()
            async def lag(ws,payload):
                if ws is r["players"][slow]["ws"]:
                    blocked.set()
                    await asyncio.sleep(.2)
                    resumed.set()
                await original(ws,payload)
            a._deliver=lag
            try:
                cmd=dict(op="move",matchId=r["matchId"],expectedMoves=r["moves"],**choose(views[r["turn"]]))
                r.update(specialUntil=0,endAt=a.now()+60)
                await peers[r["turn"]].send_json(cmd)
                await asyncio.wait_for(blocked.wait(),3)
                t=time.perf_counter()
                q=await read(peers[fast],moves=cmd["expectedMoves"]+1)
                elapsed=(time.perf_counter()-t)*1000
                verify(q,r)
                print("healthy peer behind 200ms stall:",round(elapsed,2),"ms",flush=True)
                if a.VERSION in ("1.9.2","1.9.3","1.9.4","1.9.5","1.9.5.1") and sys.version_info>=(3,12):assert not resumed.is_set()
                for i,ws in enumerate(peers):
                    if i!=fast:verify(await read(ws,moves=q["moves"]),r)
            finally:a._deliver=original
            await asyncio.gather(*(ws.close() for p,*_ in tables for ws in p))
    finally:await runner.cleanup()

if __name__=="__main__":asyncio.run(asyncio.wait_for(main("--stress" in sys.argv),60))
