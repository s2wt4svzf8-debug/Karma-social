"""Loopback HTTP, isolated database and fake Paysera API. No payments or external requests."""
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
        async with ClientSession() as c:
            async def post(op,expected=200,who=owner,**kw):
                h=admin if who==owner else regular if who==uid else {}
                async with c.post(url+'/api/commerce',json=dict(accountId=who,op=op,**kw),headers=h) as res:
                    assert res.status==expected,(op,res.status,await res.text())
                    return await res.json()
            await post('overview',401,None)
            for op in ('overview','configure','simulate','checkout'):
                await post(op,403,uid)
            await post('checkout',403)
            await post('configure',400,bank=-1,credits=4,revision=0,limit=1,enabled=True)
            await post('simulate',400,sku='fake',id='0'*32)
            print('PASS owner isolation, disabled checkout and validation')
            token=rw.action(uid,'start',dict(kind='bank'))['token']
            config=dict(bank=850,credits=2,revision=0,limit=2,enabled=True)
            await post('configure',**config)
            await post('configure',400,**config)
            shop.init(ac.DB)
            with ac.DB:ac.DB.execute('UPDATE karma_ad_attempts SET created=created-10 WHERE token=?',(token,))
            assert rw.action(uid,'finish',dict(token=token))['reward']['bank']==500
            assert rw.action(uid,'receipt',dict(token=token))['reward']['bank']==500
            assert rw.state(uid)['amounts']['bank']==850
            print('PASS persistent settings, stale update rejected, frozen reward and receipt')
            for sku in shop.CAT:
                oid=secrets.token_hex(16)
                for _ in range(2):
                    assert (await post('simulate',id=oid,sku=sku,season=kp.season()))['state']=='paid'
            await post('receipt',404,uid,id=oid)
            assert ac.user(owner)['wallet']==dict(bank=85000,credits=70)
            assert rw.state(owner)['mode']=='premium'
            for k in ('credits','bank'):
                t=rw.action(owner,'start',dict(kind=k))['token']
                rw.action(owner,'finish',dict(token=t))
                try:rw.action(owner,'finish',dict(token=t))
                except ValueError:pass
                else:raise AssertionError()
            assert ac.user(owner)['wallet']==dict(bank=85850,credits=72)
            try:rw.action(owner,'start',dict(kind='bank'))
            except ValueError:pass
            else:raise AssertionError()
            assert shop.summary(owner,7)['sales']==[('simulation','paid',7,1353)]
            print('PASS all seven products twice, distinct test sales, ad-free Premium with limits')
            ac.LIMITS.clear()
            shop.CLIENT='qa';shop.SECRET=secrets.token_hex(32);ac.PUBLIC_URL='https://qa.invalid'
            provider=secrets.token_hex(16)
            async def gateway(session,path,token=None,**kw):
                if path.endswith('/token'):return dict(access_token='test')
                assert token=='test'
                if path.endswith('/project'):return dict(payment_collection_status='enabled')
                if path.endswith('/orders'):
                    assert kw['json']['purchase']==dict(amount=99,currency='EUR',reference=oid)
                    return dict(order_id=provider,purchase=kw['json']['purchase'])
                assert path.endswith('/payment-links') and kw['json']['order_id']==provider
                return dict(payment_URL=shop.API+'/checkout-payment-link/payment-collection/v1/payment-links/test')
            oid=secrets.token_hex(16)
            sku='karma.bank.10000'
            with patch.object(shop,'gateway',gateway):
                shop.MODE='test'
                await post('checkout',403,uid,id=oid,sku=sku,mode='test',cents=99)
                await post('checkout',503,owner,id='a'*32,sku=sku,mode='test',cents=99)
                shop.MODE='live'
                await post('checkout',400,uid,id=oid,sku=sku,mode='live',cents=1)
                r=await post('checkout',200,uid,id=oid,sku=sku,mode='live',cents=99)
                assert r['url'].startswith(shop.API)
                assert (await post('receipt',200,uid,id=oid))['state']=='pending'
            assert ac.user(uid)['wallet']['bank']==25500
            async def callback(expected=204,sign=True,typ='order',**updates):
                order=dict(merchant_order_id=oid,paysera_order_id=provider,status='paid',amount=99,amount_paid=99,currency='EUR')
                order.update(updates)
                raw=json.dumps(dict(order=order,event=dict(type=typ,name='amount_paid_updated'))).encode()
                sig=hmac.digest(shop.SECRET.encode(),raw,'sha256').hex()
                async with c.post(url+'/api/paysera',data=raw,headers={'X-Paysera-Signature':sig if sign else '0'*64}) as resp:
                    assert resp.status==expected,(resp.status,await resp.text())
            await callback(401,False)
            await callback(400,currency='USD')
            await callback(400,amount_paid=98)
            await callback(400,paysera_order_id='wrong')
            await callback(status='pending_payment')
            assert ac.user(uid)['wallet']['bank']==25500
            await asyncio.gather(*(callback() for _ in range(5)))
            assert ac.user(uid)['wallet']['bank']==35500
            assert ('live','paid',1,99) in shop.summary(owner,1)['sales']
            await callback(typ='refund')
            await callback()
            assert (await post('receipt',200,uid,id=oid))['state']=='refund_review'
            assert ac.user(uid)['wallet']['bank']==35500
            with ac.DB:ac.DB.execute('DELETE FROM karma_owner')
            await post('overview',403)
            print('PASS mock checkout, project mode, signed callback, currency, amount, parallel retries, refund review and role revocation')
    finally:
        await runner.cleanup()
if __name__=='__main__':asyncio.run(main())
