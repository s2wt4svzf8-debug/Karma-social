"""Loopback tests with isolated SQLite. No external accounts or ad providers."""
import sys,os
sys.path.insert(0,os.getcwd())
import os, time, gzip, json, secrets
from pathlib import Path
from unittest.mock import patch
os.environ.update(KARMA_CHECKOUT='off',PAYSERA_CLIENT_ID='',PAYSERA_CLIENT_SECRET='',KARMA_REWARD_AD_MODE='house')
from test_160 import a, ac, web, account, ClientSession, asyncio
import commerce as shop, karma_ops as ops, rewards as rw, karma_pass as kp

async def run():
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,'127.0.0.1',0)
        await site.start()
        url='http://127.0.0.1:'+str(site._server.sockets[0].getsockname()[1])
        owner,admin=account()
        user,regular=account()
        outsider,other=account()
        with ac.DB:ac.DB.execute('INSERT INTO karma_owner VALUES(1,?)',(owner,))
        with patch.dict(os.environ,KARMA_DISABLE_DISPLAY_ADS='0'):
            async with ClientSession() as c:
                async def post(op,status=200,who=owner,**values):
                    async with c.post(url+'/api/commerce',headers={owner:admin,user:regular,outsider:other}[who],json=dict(op=op,accountId=who,**values)) as res:
                        assert res.status==status,(op,res.status,await res.text())
                        return await res.json()
                async def page(path,auth={},status=200,prod=True):
                    async with c.get(url+'/'+path,headers=dict(auth,Host='karma-online.onrender.com' if prod else 'localhost')) as r:
                        assert r.status==status,(path,r.status)
                        return await r.text()
                assert (await c.get(url+'/health')).status==200
                for op in ('restrict','players','grant','display','overview'):
                    await post(op,403,user)
                assert len((await post('overview'))['ops']['placements'])==len(ops.PAGES)
                for path in ('','privacy','terms','support','privacy-settings'):
                    assert 'adsbygoogle.js' not in await page(path)
                for name in ops.PAGES:
                    for h in [{},regular]:
                        html=await page(name,h)
                        assert html.count('data-ad-slot="8798953199"')==1 and html.count('adsbygoogle.js')==1
                        assert 'CONSENT_API_READY' in html and 'data-adbreak-test' not in html
                    assert 'adsbygoogle.js' not in await page(name,prod=False)
                    html=await page(name+'?preview=slot',admin)
                    assert 'id="preview-slot"' in html and '<script' not in html
                    await page(name+'?preview=slot',regular,403)
                    await post('display',page=name,enabled=False)
                    assert 'adsbygoogle.js' not in await page(name)
                    await post('display',page=name,enabled=True)
                profile=ac.user(user)['profile']
                kp.state(profile)['premium']=True
                with ac.DB:ac.write_profile(user,profile)
                for name in ops.PAGES:
                    assert 'adsbygoogle.js' not in await page(name,regular)
                await post('display',400,page='game',enabled=True)
                assert not (await post('players',q='%'))['players']
                entry=(await post('players',q=user))['players'][0]
                assert entry['id']==user and 'email' not in entry
                data=dict(target=user,reason='test',revision=0)
                await post('grant',400,bank=-100,credits=0,**data)
                await post('grant',400,bank=1,credits=True,**data)
                await post('grant',bank=100,credits=5,**data)
                await post('grant',409,bank=100,credits=5,**data)
                assert ac.user(user)['wallet']==dict(bank=25100,credits=15)
                await post('restrict',403,target=owner,seconds=-1,revision=0,reason='test')
                data['revision']=1
                await post('restrict',seconds=86400,**data)
                await post('receipts',401,user)
                assert ops.blocked(ac.user(user)['profile'])
                assert ac.session(None,user,web.Response()).status==403
                with patch('karma_ops.time.time',return_value=time.time()+90000):
                    assert not ops.blocked(ac.user(user)['profile'])
                data['revision']=2
                await post('restrict',seconds=0,**data)
                assert not ops.blocked(ac.user(user)['profile'])
                await post('receipts',401,user)
                sku='karma.bank.10000'
                oid=secrets.token_hex(16)
                shop.create(owner,sku,oid,'test',None)
                try:shop.create(owner,sku,secrets.token_hex(16),'test',None)
                except ValueError:pass
                else:raise AssertionError('duplicate order')
                assert len((await post('receipts'))['orders'])==1
                assert not (await post('receipts',who=outsider))['orders']
                with patch.object(rw,'MODE','google-test'):
                    assert rw.state(outsider)['mode']=='off'
                with ac.DB:
                    ac.DB.execute('UPDATE karma_users SET bank=? WHERE id=?',(10**9,outsider))
                    try:rw.credit(outsider,(1,1))
                    except ValueError:pass
                    else:raise AssertionError('balance cap')
                    assert ac.user(outsider)['wallet']['credits']==10
                for order in [[0,0],[1],[True,0],[0,2]]:
                    try:ops.validate_result(dict(order=order,players=[{},{}],matchId='X',rules={}))
                    except ValueError:pass
                    else:raise AssertionError('bad result')
                for file in ('game.js','cases.js','pass.js','accounts.js','accounts.css','index.html','online.js','karma-config.js'):
                    p=Path('public',file)
                    assert gzip.decompress(Path(str(p)+'.gz').read_bytes())==p.read_bytes()
                print('PASS 1.10.0 permissions, audit actions, idempotency, session revocation, balances, receipts, result validation, ad pages and Premium')
    finally:await runner.cleanup()

if __name__=='__main__':asyncio.run(run())
