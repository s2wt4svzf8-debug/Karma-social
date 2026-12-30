"""Loopback HTTP on a new temporary DB. No access to live accounts."""
from test_160 import ac,a as app,web,account as player,ClientSession,asyncio,time
import rewards as rw
import redeem
from unittest.mock import patch
from pathlib import Path
import gzip

async def main():
    runner=web.AppRunner(app.app)
    await runner.setup()
    owner,admin=player()
    uid,user=player()
    other,_=player()
    with ac.DB:
        ac.DB.execute('INSERT INTO karma_owner VALUES(1,?)',(owner,))
        ac.DB.execute('INSERT INTO karma_referrals VALUES(?,?,1,0)',(other,uid))
        ac.DB.execute('INSERT INTO karma_referrals VALUES(?,?,0,0)',(uid,owner))
    try:
        site=web.TCPSite(runner,'127.0.0.1',0)
        await site.start()
        url='http://127.0.0.1:'+str(site._server.sockets[0].getsockname()[1])+'/api/'
        async with ClientSession() as c:
            async def post(payload,h=user,path='accounts/codes',status=200):
                async with c.post(url+path,json=payload,headers=h) as res:
                    assert res.status==status,(res.status,await res.text())
                    return await res.json()
            body=dict(op='state',accountId=uid,compact=True)
            await post(body,admin,status=401)
            assert not (await post(body))['state']['admin']
            await post(dict(op='create',code='TEST194',accountId=uid))
            result=await post(body)
            assert list(result)==['state']
            s=result['state']
            assert s['code']=='TEST194' and s['rewarded']==s['invited']==1 and s['registered'] and not s['paid']
            assert s['items']==s['promos']==[]
            s=(await post(dict(body,accountId=owner),admin))['state']
            assert s['items'] and s['admin'] and s['invited']==1 and not s['registered']
            for key,expected in [(uid,1),(owner,2)]:
                queries=[]
                ac.DB.set_trace_callback(queries.append)
                try:redeem.state(key)
                finally:ac.DB.set_trace_callback(None)
                assert len(queries)==expected,queries
            today=(await post(body,path='rewards'))['state']
            assert abs(today['serverNow']-time.time()*1000)<5000 and not today['claimed']
            assert (await post(dict(body,op='daily'),path='rewards'))['state']['claimed']
            await post(dict(body,op='daily'),path='rewards',status=400)
            with patch.object(rw,'day',return_value='2099-12-31'):
                tomorrow=(await post(body,path='rewards'))['state']
                assert not tomorrow['claimed'] and tomorrow['index']==1
        for name in ['index.html','player.js','rewards.js','rewards.css','player.css','online.js','card-experience.js','workshop.js','social.js','karma-config.js']:
            path=Path('public',name)
            assert path.read_bytes()==gzip.decompress(Path(str(path)+'.gz').read_bytes())
        print('PASS codes, isolation, 1/2 reads, rewards, rollover, gzip')
    finally:
        await runner.cleanup()

if __name__=='__main__':asyncio.run(main())
