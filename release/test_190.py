"""Loopback HTTP, isolated database and fake Paysera API. No payments or external requests."""
import os,sys
sys.path.insert(0,os.getcwd())
import asyncio, hmac, json, os, secrets, tempfile, time
from aiohttp import ClientSession, web
from unittest.mock import patch
tmp=tempfile.TemporaryDirectory()
os.environ.update(KARMA_STORAGE='sqlite',KARMA_RANK_DB=tmp.name+'/db',KARMA_REQUIRE_CLOUD='',
    KARMA_PUBLIC_URL='',KARMA_ALLOWED_ORIGINS='',KARMA_CHECKOUT='off',KARMA_REWARD_AD_MODE='house',
    PAYSERA_CLIENT_ID='',PAYSERA_CLIENT_SECRET='')
import app, accounts as ac, commerce as shop, rewards as rw, karma_pass as kp

def player():
    uid=secrets.token_hex(12)
    token=secrets.token_urlsafe(32)
    with ac.DB:
        ac.DB.execute('INSERT INTO karma_users(id,profile,bank,credits) VALUES(?,?,25000,10)',(uid,json.dumps(ac.fresh('QA'))))
        ac.DB.execute('INSERT INTO karma_sessions VALUES(?,?,?)',(ac.digest(token),uid,int(time.time())+600))
    return uid,{'Cookie':ac.COOKIE+'='+token}

async def main():
    runner=web.AppRunner(app.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,'127.0.0.1',0)
        await site.start()
        url='http://127.0.0.1:'+str(site._server.sockets[0].getsockname()[1])
        owner,admin=player()
        uid,regular=player()
        with ac.DB:ac.DB.execute('INSERT INTO karma_owner VALUES(1,?)',(owner,))
        season=kp.season()
        profile=ac.user(owner)['profile']
        kp.state(profile).update(xp=100,claimed=['free:1'])
        with ac.DB: ac.write_profile(owner,profile)
        os.environ['KARMA_DISABLE_DISPLAY_ADS']='0'
        shop.settings['enabled']=True
        async with ClientSession() as c:
            async def post(op,expected=200,h=admin,s=season):
                async with c.post(url+'/api/accounts/change',json=dict(op=op,season=s),headers=h) as res:
                    assert res.status==expected,(op,res.status,await res.text())
            async def verify(premium):
                a=ac.user(owner)
                v=kp.state(a['profile'])
                assert v['premium']==premium and v['xp']==100 and v['claimed']==['free:1']
                assert a['wallet']==dict(bank=25000,credits=10)
                assert rw.state(owner)['mode']==('premium' if premium else 'house')
                for name in ['rules','about']:
                    async with c.get(url+'/'+name,headers=dict(admin,Host='karma-online.onrender.com')) as res:
                        assert res.status==200
                        assert ('adsbygoogle.js' in await res.text())== (not premium)
                    async with c.get(url+'/'+name+'?preview=slot',headers=admin) as res:
                        assert res.status==(403 if premium else 200)
                        if not premium:
                            html=await res.text()
                            assert 'id="preview-slot"' in html and '<script' not in html and 'data-ad-slot=' not in html
            await post('pass_admin_pause',401,{})
            await post('pass_admin_pause',403,regular)
            await post('pass_admin',403,regular)
            await post('pass_admin_pause',400,s=season-1)
            async with c.get(url+'/rules?preview=slot',headers=regular) as res:
                assert res.status==403
            await post('pass_admin')
            await verify(True)
            for _ in range(2):await post('pass_admin_pause')
            await verify(False)
            assert kp.state(ac.user(owner)['profile'])['paused']
            try:shop.create(owner,shop.PASS,secrets.token_hex(16),'simulation',season)
            except ValueError:pass
            else:raise AssertionError('duplicate pass')
            await post('pass_admin')
            await verify(True)
            assert 'paused' not in kp.state(ac.user(owner)['profile'])
            assert ac.DB.execute("SELECT COUNT(*) FROM karma_admin_audit WHERE skin='pass-paused'").fetchone()[0]==1
    finally:
        await runner.cleanup()
asyncio.run(main())
import gzip
for path in app.PUBLIC.glob('*'):
    if path.suffix in ('.js','.css','.html') and path.name!='sw.js' and path.with_suffix(path.suffix+'.gz').exists():
        assert gzip.decompress(path.with_suffix(path.suffix+'.gz').read_bytes())==path.read_bytes(),path
print('KARMA 1.9.0: private controls, season, purchases, rewards, ad gating, preview and compression passed')
