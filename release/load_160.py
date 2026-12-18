"""One reproducible in-process 100-table load check, exclusively on loopback."""
import asyncio,time
from aiohttp import ClientSession, TCPConnector, web
from release.test_160 import a,account,read,verify,choose

async def main():
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        url="http://127.0.0.1:%s/ws"%site._server.sockets[0].getsockname()[1]
        async with ClientSession(connector=TCPConnector(limit=340)) as client:
            limit=asyncio.Semaphore(12)
            async def setup(j):
                async with limit:
                    n=2+j%3
                    mode=("classic","express","chaos","duo")[j%4]
                    if mode=="duo":n=4
                    ws=[await client.ws_connect(url,headers=account()[1]) for _ in range(n)]
                    await ws[0].send_json(dict(op="create",max=n,variant=mode,refill=True,
                                                equal=True,chaos=["reverse","freeze"]))
                    code=(await read(ws[0],"session"))["code"]
                    for peer in ws[1:]:
                        await peer.send_json(dict(op="join",code=code))
                        await read(peer,"session")
                        await peer.send_json(dict(op="ready",value=True))
                    while True:
                        s=await read(ws[0])
                        if len(s["players"])==n and all(p["ready"] for p in s["players"]):break
                    await ws[0].send_json(dict(op="start"))
                    states=[await read(peer,phase="playing") for peer in ws]
                    r=a.ROOMS[code]
                    r.update(introUntil=0,endAt=a.now()+60)
                    return ws,r,states
            tables=await asyncio.gather(*(setup(j) for j in range(100)))
            async def move(peers,r,states):
                who=r["turn"]
                r.update(specialUntil=0,endAt=a.now()+60)
                body=dict(op="move",matchId=r["matchId"],expectedMoves=r["moves"],**choose(states[who]))
                begin=time.perf_counter()
                await peers[who].send_json(body)
                for j,peer in enumerate(peers):
                    states[j]=await read(peer,moves=body["expectedMoves"]+1)
                    verify(states[j],r)
                return (time.perf_counter()-begin)*1000
            elapsed=[]
            for _ in range(3):
                elapsed+=await asyncio.gather(*(move(*t) for t in tables))
            elapsed.sort()
            print("PASS",len(tables),"tables",sum(len(t[0]) for t in tables),"clients",
                  len(elapsed),"confirmed moves, round trip to all seats p50/p95/max ms",
                  *(round(elapsed[i],1) for i in (149,284,-1)),flush=True)
            await asyncio.gather(*(p.close() for peers,_,_ in tables for p in peers))
    finally:await runner.cleanup()

if __name__=="__main__":asyncio.run(asyncio.wait_for(main(),60))
