"""Loopback only. Disposable accounts, transactions, socket and worker checks."""
from test_160 import a, ac, web, account, ClientSession, asyncio, read, verify
from pathlib import Path
import gzip

async def run():
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        url="http://127.0.0.1:"+str(site._server.sockets[0].getsockname()[1])
        a.runtime_tasks["ticker"].cancel()
        owner,admin=account()
        user,regular=account()
        with ac.DB:ac.DB.execute("INSERT INTO karma_owner VALUES(1,?)",(owner,))
        async with ClientSession() as c:
            assert (await (await c.get(url+"/health")).json())["version"]=="1.30.0"
            async def post(payload,h=admin,status=200,op="admin-grant"):
                async with c.post(url+"/api/accounts/"+op,json=payload,headers=h) as res:
                    assert res.status==status,(op,res.status,await res.text())
                    return await res.json()
            grant=dict(accountId=owner,requestId="7"*32,bank=450,credits=3,xp=20)
            await post(grant,regular,403)
            await post(dict(grant,accountId=user),admin,409)
            await post(dict(grant,requestId=""),admin,409)
            await post(dict(op="name",accountId=owner,value="Changed"),regular,400,"change")
            receipts=await asyncio.gather(post(grant),post(grant))
            assert sum(bool(r.get("replayed")) for r in receipts)==1
            await post(dict(grant,bank=999),admin,409)
            wallet=ac.user(owner)
            assert wallet["wallet"]==dict(bank=25450,credits=13) and wallet["profile"]["xp"]==20
            assert ac.DB.execute("SELECT COUNT(*) FROM karma_admin_audit WHERE user_id=?",(owner,)).fetchone()[0]==1
            print("PASS grant retry, changed parameters, owner check, session mismatch and single receipt")
            ws=await c.ws_connect(url+"/ws",headers=regular)
            await ws.send_json(dict(op="solo",variant="classic",max=2,stake=0,refill=True,equal=True))
            ticket=await read(ws,"session")
            room=a.ROOMS[ticket["code"]]
            await read(ws,phase="playing")
            room.update(endAt=a.now()+60,introUntil=0)
            a.schedule_room_ticks()
            assert room["code"] not in a._room_jobs
            reads=[]
            ac.DB.set_trace_callback(lambda s:reads.append(s) if s.startswith("SELECT") else None)
            await ws.send_json(dict(op="sync_state",syncId=11))
            snapshot=await read(ws,syncId=11)
            ac.DB.set_trace_callback(None)
            verify(snapshot,room)
            assert len(reads)==1 and "karma_sessions" in reads[0],len(reads)
            with ac.DB:ac.DB.execute("UPDATE karma_users SET credits=19 WHERE id=?",(user,))
            await ws.send_json(dict(op="sync_state"))
            assert (await read(ws))["accountState"]["wallet"]["credits"]==19
            with ac.DB:ac.DB.execute("DELETE FROM karma_sessions WHERE user_id=?",(user,))
            await ws.send_json(dict(op="sync_state",syncId=12))
            assert (await ws.receive()).data==1008
            await ws.close()
            room["endAt"]=a.now()-1
            a.schedule_room_ticks()
            assert room["code"] in a._room_jobs
            await asyncio.gather(*a._room_jobs.values())
            print("PASS one sync query, balance refresh, revoked session, idle skip, due tick")
        for f in ["index.html","game.js","gesture.js","online.js","i18n.js","accounts.js","experience.js","cases.js","karma-config.js"]:
            p=Path("public")/f
            assert gzip.decompress(Path(str(p)+".gz").read_bytes())==p.read_bytes(),p
        assert "karma-v1300" in Path("public/sw.js").read_text()
        print("PASS version and compressed static resources")
    finally:await runner.cleanup()

if __name__=="__main__":asyncio.run(asyncio.wait_for(run(),20))
