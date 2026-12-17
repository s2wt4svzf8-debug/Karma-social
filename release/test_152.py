"""Isolated QA for the final build. No live accounts or network services."""
import asyncio,json,time,secrets,tempfile,os
from aiohttp import web,ClientSession,WSMsgType
tmp=tempfile.TemporaryDirectory()
os.environ.update(KARMA_STORAGE='sqlite',KARMA_RANK_DB=tmp.name+'/qa.db',KARMA_REQUIRE_CLOUD='',KARMA_PUBLIC_URL='',KARMA_ALLOWED_ORIGINS='')
import app as a, accounts as ac
def economy():
    count=0
    for n in (2,3,4):
        for stake in range(10,110):
            amounts=[ac.stake_payout(stake,n,k) for k in range(1,n+1)]
            assert sum(amounts)==stake*n and min(amounts)>=0
    for kind,n in [('classic',2),('classic',3),('classic',4),('express',3),('chaos',4),('duo',4),('adventure',2),('showdown',2),('knockout',4)]:
        for i in range(n):
            for lost in (False,True):
                uid=secrets.token_hex(8)
                stake=53 if kind in ('classic','duo','chaos','express') else 0
                with ac.DB:ac.DB.execute("INSERT INTO karma_users(id,profile,bank,credits) VALUES(?,?,?,?)",(uid,json.dumps(ac.fresh()),25000,10))
                if stake:ac.stake_start(uid,uid,stake)
                players=[{} for _ in range(n)]
                players[i]['uid']=uid
                room=dict(phase='finished',matchId=uid,order=list(range(n)),players=players,forfeits=[i] if lost else [],teamWinner=0,
                    rules=dict(solo=True,stake=stake,layout=kind,variant=kind,stage=0))
                ac.settle(room)
                place=(1 if i%2==0 else 4) if kind=='duo' else i+1
                payout=0 if lost else (2*stake if place==1 else 0) if kind=='duo' else ac.stake_payout(stake,n,place)
                u=ac.user(uid)
                assert u['wallet']==dict(bank=25000-stake+payout,credits=10)
                assert u['profile']['xp']==(0 if lost else [70,50,35,20][place-1])
                assert u['profile']['modeStats'][kind]['matches']==1
                room.pop('accountSettled')
                ac.settle(room)
                assert ac.user(uid)==u
                count+=1
    print('PASS 300 payout sums and',count,'settlements including forfeits, XP, balances and replay')
async def run():
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,'127.0.0.1',0)
        await site.start()
        url='http://127.0.0.1:%s'%site._server.sockets[0].getsockname()[1]
        economy()
        async with ClientSession() as c:
            headers={'X-Karma-Event':'script','X-Karma-Version':a.VERSION}
            for h,code in [(headers,204),({**headers,'X-Karma-Event':'arbitrary'},400),({**headers,'Origin':'https://example.invalid'},403)]:
                async with c.post(url+'/api/quality',headers=h) as res:assert res.status==code,res.status
            assert a._quality_counts=={'script':1}
            token=secrets.token_urlsafe(32)
            with ac.DB:
                ac.DB.execute("INSERT INTO karma_users(id,profile,bank,credits) VALUES(?,?,?,?)",('qa',json.dumps(ac.fresh()),25000,10))
                ac.DB.execute("INSERT INTO karma_sessions VALUES(?,?,?)",(ac.digest(token),'qa',int(time.time())+600))
            async with c.ws_connect(url+'/ws',headers={'Cookie':ac.COOKIE+'='+token}) as ws:
                await ws.send_json(dict(op='solo',variant='classic',max=3))
                session=await ws.receive_json()
                await ws.receive_json()
                room=a.ROOMS[session['code']]
                with ac.DB:ac.DB.execute("UPDATE karma_users SET credits=17 WHERE id='qa'")
                await a.broadcast(room)
                state=await ws.receive_json()
                assert state['accountState']['wallet']['credits']==17
                with ac.DB:ac.DB.execute("DELETE FROM karma_sessions WHERE user_id='qa'")
                task=asyncio.create_task(a.broadcast(room))
                packet=await ws.receive(timeout=4)
                assert packet.type==WSMsgType.CLOSE and packet.data==1008
                await task
            print('PASS quality event filtering, refreshed credits, immediate logout before next broadcast')
    finally:await runner.cleanup()
if __name__=='__main__':asyncio.run(run())
