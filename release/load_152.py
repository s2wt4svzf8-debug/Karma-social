import os,asyncio,secrets,time,json,sys,tempfile
from aiohttp import web,ClientSession,TCPConnector
tmp=tempfile.TemporaryDirectory()
os.environ.update(KARMA_STORAGE="sqlite",KARMA_RANK_DB=tmp.name+"/qa.sqlite3",KARMA_REQUIRE_CLOUD="",KARMA_PUBLIC_URL="",KARMA_ALLOWED_ORIGINS="")
import app as a,accounts as ac
modes=['classic','duo','express','chaos','adventure','showdown','knockout']
async def main(n):
 runner=web.AppRunner(a.app)
 await runner.setup()
 try:
  site=web.TCPSite(runner,"127.0.0.1",0)
  await site.start()
  url="http://127.0.0.1:%d/ws"%site._server.sockets[0].getsockname()[1]
  tokens=[secrets.token_urlsafe(32) for i in range(n)]
  with ac.DB:
   for i,t in enumerate(tokens):
    uid=secrets.token_hex(8)
    ac.DB.execute("INSERT INTO karma_users(id,profile,bank,credits) VALUES(?,?,?,?)",(uid,json.dumps(ac.fresh("QA"+str(i))),25000,10))
    ac.DB.execute("INSERT INTO karma_sessions VALUES(?,?,?)",(ac.digest(t),uid,int(time.time())+600))
  async with ClientSession(connector=TCPConnector(limit=n+5)) as client:
   async def play(i):
    mode=modes[i%7]
    ws=await client.ws_connect(url,headers={"Cookie":ac.COOKIE+"="+tokens[i]})
    await ws.send_json(dict(op="solo",variant=mode,stage=0,chaos=["shuffle"],max=2+i%3,refill=True,equal=True))
    session=await ws.receive_json()
    assert session["type"]=="session",(mode,session)
    s=await ws.receive_json()
    assert s["rules"]["variant"]==mode and s["moves"]==0
    return ws,s
   peers=await asyncio.gather(*(play(i) for i in range(n)))
   async def move(ws,s):
    r=a.ROOMS[s["code"]]
    r['introUntil']=0
    r['endAt']=a.now()+60
    p=s["players"][0]
    body=dict(zone='hand',ids=[p["hand"][0]["id"]]) if p['hand'] else dict(zone='up',index=0)
    start=time.perf_counter()
    await ws.send_json(dict(op="move",kind="play",matchId=s["matchId"],expectedMoves=0,**body))
    q=await ws.receive_json()
    assert q.get("moves")==1 and q["players"][0].get("hand") is not None and all('hand' not in other for other in q["players"][1:]),(s["rules"],q.get('message'))
    return (time.perf_counter()-start)*1000
   times=sorted(await asyncio.gather(*(move(*p) for p in peers)))
   print('clients',n,'confirmed',len(times),'p50/p95 ms',round(times[n//2],1),round(times[int(.95*n)],1))
   await asyncio.gather(*(w.close() for w,s in peers))
 finally:await runner.cleanup()
asyncio.run(asyncio.wait_for(main(int(sys.argv[1])),30))
