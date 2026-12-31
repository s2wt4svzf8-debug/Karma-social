"""Loopback-only verification for the complete guide matrix and private diagnostics."""
from pathlib import Path
import os, gzip, asyncio, runpy
os.environ['KARMA_REWARD_AD_MODE']='house'
from test_160 import a,ac,web,account,ClientSession
import karma_ops
from unittest.mock import patch

async def run():
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,'127.0.0.1',0)
        await site.start()
        base='http://127.0.0.1:'+str(site._server.sockets[0].getsockname()[1])
        owner,admin=account()
        user,regular=account()
        with ac.DB:ac.DB.execute('INSERT INTO karma_owner VALUES(1,?)',(owner,))
        async with ClientSession() as c:
            async def get(url,auth={},status=200):
                async with c.get(base+url,headers=dict(auth,Host='karma-online.onrender.com')) as r:
                    assert r.status==status,(r.status,url)
                    if status==200:
                        assert 'no-store' in r.headers.get('Cache-Control','')
                        return await r.json()
            assert (await get('/api/guest-offer'))['mode']=='house'
            assert (await get('/api/guest-offer',regular))['mode']=='off'
            await get('/api/owner-diagnostics',{},403)
            await get('/api/owner-diagnostics',regular,403)
            report=await get('/api/owner-diagnostics',admin)
            assert report['version']==a.VERSION and len(report['slots'])==7
            assert set(report['slots'].values())=={'ok'}
            assert not ({'email','account','token','players','profile'} & report.keys())
            with patch.dict(os.environ,KARMA_DISABLE_DISPLAY_ADS='1'):
                assert set((await get('/api/owner-diagnostics',admin))['slots'].values())=={'off'}
            with patch.dict(a.commerce.settings,enabled=False):
                assert (await get('/api/guest-offer'))['mode']=='off'
            with ac.DB:ac.DB.execute('DELETE FROM karma_owner WHERE user_id=?',(owner,))
            await get('/api/owner-diagnostics',admin,403)
        for p in Path('public').glob('*.gz'):
            assert gzip.decompress(p.read_bytes())==p.with_suffix('').read_bytes(),p
        print("PASS diagnostics isolation, role revocation, house controls and compressed resources")
    finally:await runner.cleanup()

if __name__=='__main__':
    asyncio.run(asyncio.wait_for(run(),15))
