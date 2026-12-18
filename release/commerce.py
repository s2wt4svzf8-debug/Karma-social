"""KARMA shop. All writes run on the leased single writer. Never await inside a transaction."""
import datetime as dt
from collections import defaultdict, deque
import hmac
import json
import os
import re
import time
from pathlib import Path
import aiohttp
from aiohttp import web
import accounts as ac
import karma_pass as kp

PASS = 'karma.pass.premium'
CAT = {f'karma.{kind}.{units*n}': (kind,units*n,price)
       for kind,units in [('bank',10000),('credits',10)]
       for n,price in enumerate((99,179,249),1)}
CAT[PASS] = ('premium',1,299)
CLIENT = os.getenv('PAYSERA_CLIENT_ID','')
SECRET = os.getenv('PAYSERA_CLIENT_SECRET','')
MODE = os.getenv('KARMA_CHECKOUT','off')
API = 'https://api.paysera.com'
DEFAULT = dict(revision=0,enabled=True,bank=500,credits=1,limit=5)
settings = DEFAULT.copy()
calls = defaultdict(deque)


def throttle(uid):
    now=time.monotonic()
    q=calls[uid]
    while q and q[0]<now-60:
        q.popleft()
    if len(q)>=45:
        return True
    q.append(now)
    if len(calls)>2000:
        for key,queue in list(calls.items()):
            if not queue or queue[-1]<now-60:
                del calls[key]
    return False


def init(db):
    global settings
    if db is None:
        return
    db.executescript(Path(__file__).with_name('commerce.sql').read_text())
    row = db.execute('SELECT revision,enabled,bank,credits,daily_limit FROM karma_reward_settings WHERE slot=1').fetchone()
    settings = dict(zip(DEFAULT,row)) if row else DEFAULT.copy()
    settings['enabled'] = bool(settings['enabled'])


def channel():
    if CLIENT and SECRET and ac.PUBLIC_URL.startswith('https://') and MODE in ('test','live'):
        return MODE
    return 'off'


def audit(uid, action):
    ac.DB.execute('INSERT INTO karma_admin_audit(user_id,created,bank,credits,skin) VALUES(?,?,0,0,?)',
                  (uid,int(time.time()),action))


def configure(uid, b):
    global settings
    if (type(b.get('enabled')) is not bool or
        any(type(b.get(k)) is not int or not 1<=b[k]<=cap for k,cap in [('limit',5),('bank',10000),('credits',10)])):
        raise ValueError('Leidžiama 1–10 000 žetonų, 1–10 kreditų ir 1–5 atlygiai per dieną.')
    if type(b.get('revision')) is not int or b['revision']!=settings['revision']:
        raise ValueError('Nustatymai pasikeitė. Atnaujink duomenis.')
    row={k:b[k] for k in DEFAULT}
    row['revision']+=1
    with ac.DB:
        ac.DB.execute('INSERT INTO karma_reward_settings VALUES(1,?,?,?,?,?) ON CONFLICT(slot) DO UPDATE SET '
                      'revision=excluded.revision,enabled=excluded.enabled,bank=excluded.bank,credits=excluded.credits,daily_limit=excluded.daily_limit',
                      (row['revision'],int(row['enabled']),row['bank'],row['credits'],row['limit']))
        audit(uid,'ads:%s:%s:%s:%s'%(int(row['enabled']),row['bank'],row['credits'],row['limit']))
    settings=row


def summary(uid, days):
    import rewards
    if type(days) is not int or days not in (1,7,30):
        raise ValueError('Netinkamas laikotarpis.')
    start=dt.datetime.now(dt.timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)-dt.timedelta(days=days-1)
    since=int(start.timestamp())
    db=ac.DB
    sales=db.execute("""SELECT channel,state,COUNT(*),SUM(cents) FROM karma_orders
        WHERE COALESCE(settled,created)>=? GROUP BY channel,state""",(since,)).fetchall()
    history=db.execute('SELECT created,bank,credits,skin FROM karma_admin_audit WHERE user_id=? AND created>=? ORDER BY id DESC LIMIT 40',(uid,since)).fetchall()
    orders=db.execute('SELECT created,sku,cents,channel,state,id FROM karma_orders WHERE created>=? ORDER BY created DESC,id DESC LIMIT 30',(since,)).fetchall()
    claims=db.execute('SELECT kind,SUM(count) FROM karma_ad_claims WHERE day>=? GROUP BY kind',(start.date().isoformat(),)).fetchall()
    return dict(settings=settings,mode=channel(),adMode=rewards.MODE,sales=sales,history=history,
                orders=orders,claims=dict(claims),days=days)


def create(uid, sku, oid, method, season):
    import rewards
    if not isinstance(sku,str) or sku not in CAT or not isinstance(oid,str) or not re.fullmatch('[a-f0-9]{32}',oid):
        raise ValueError('Netinkamas užsakymas.')
    if rewards.in_match(uid):
        raise ValueError('Pirmiausia užbaik partiją.')
    now=int(time.time())
    with ac.DB:
        prev=ac.DB.execute('SELECT user_id,sku,channel,state FROM karma_orders WHERE id=?',(oid,)).fetchone()
        if prev:
            if tuple(prev[:3])==(uid,sku,'simulation') and method=='simulation':
                return False
            raise ValueError('Užsakymas jau registruotas. Patikrink jo būseną.')
        if sku==PASS:
            if type(season) is not int or season!=kp.season() or kp.state(ac.user(uid)['profile'])['premium']:
                raise ValueError('Sezonas pasikeitė arba „Premium“ jau aktyvus.')
            if ac.DB.execute("SELECT 1 FROM karma_orders WHERE user_id=? AND sku=? AND season=? AND state='pending' AND created>?",
                             (uid,sku,season,now-3600)).fetchone():
                raise ValueError('Jau yra nebaigtas „Premium“ užsakymas.')
        ac.DB.execute("INSERT INTO karma_orders(id,user_id,sku,cents,season,channel,state,created) VALUES(?,?,?,?,?,?,'pending',?)",
                      (oid,uid,sku,CAT[sku][2],season if sku==PASS else -1,method,now))
    return True


def deliver(oid, method, cents, provider=None):
    with ac.DB:
        row=ac.DB.execute('SELECT user_id,sku,cents,season,channel,provider_id,state FROM karma_orders WHERE id=?',(oid,)).fetchone()
        if not row or row[2]!=cents or row[4]!=method or row[5]!=provider:
            raise ValueError('Užsakymas neatitinka mokėjimo.')
        uid,sku,_,season,_,_,state=row
        if state!='pending':
            if state in ('canceled','failed'):
                ac.DB.execute("UPDATE karma_orders SET state='review',settled=? WHERE id=?",(int(time.time()),oid))
                return 'review'
            return state
        kind,n,_=CAT[sku]
        user=ac.user(uid)
        ok=bool(user) and (method=='live' or ac.is_admin(uid))
        if ok and kind=='premium':
            profile=user['profile']
            ok=season==kp.season() and not kp.state(profile)['premium']
        elif ok:
            ok=user['wallet'][kind]+n<=dict(bank=10**9,credits=10**6)[kind]
        state='paid' if ok else 'review'
        if ac.DB.execute("UPDATE karma_orders SET state=?,settled=?,delivered=? WHERE id=? AND state='pending'",
                         (state,int(time.time()),int(ok),oid)).rowcount!=1:
            raise ValueError('Užsakymo būsena pasikeitė.')
        if ok:
            if kind=='premium':
                kp.activate(profile,dict(season=season))
                ac.write_profile(uid,profile)
            else:
                ac.DB.execute('UPDATE karma_users SET bank=bank+?,credits=credits+? WHERE id=?',
                              (n if kind=='bank' else 0,n if kind=='credits' else 0,uid))
            if method!='live':
                audit(uid,method+':'+sku)
        return state


async def gateway(session, path, token=None, **kw):
    headers={'Authorization':'Bearer '+token} if token else {}
    async with session.request('POST' if kw else 'GET',API+path,headers=headers,allow_redirects=False,**kw) as response:
        if response.status not in (200,201):
            raise RuntimeError()
        data=await response.json()
        if not isinstance(data,dict):
            raise RuntimeError()
        return data


async def checkout(oid, sku, method):
    price=CAT[sku][2]
    base=ac.PUBLIC_URL
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=7)) as session:
        auth=await gateway(session,'/auth/realms/Paysera/protocol/openid-connect/token',
                           data=dict(grant_type='client_credentials',client_id=CLIENT,client_secret=SECRET))
        token=auth['access_token']
        project=await gateway(session,'/checkout-project/integration/v1/project',token)
        expected='enabled' if method=='live' else 'test_mode'
        if project.get('payment_collection_status')!=expected:
            raise RuntimeError()
        ret=base+'/?order='+oid
        purchase=dict(reference=oid,amount=price,currency='EUR')
        order=await gateway(session,'/merchant-order/integration/v1/orders',token,json=dict(
            purchase=purchase,redirect_urls=dict(success_url=ret,cancel_url=ret+'&back=1',failure_url=ret+'&back=1',
                                                callback_url=base+'/api/paysera')))
        key=order['order_id']
        if not isinstance(key,str) or not key or any(order['purchase'].get(k)!=v for k,v in purchase.items()):
            raise RuntimeError()
        with ac.DB:
            ac.DB.execute('UPDATE karma_orders SET provider_id=? WHERE id=?',(key,oid))
        link=await gateway(session,'/checkout-payment-link/integration/v1/payment-links',token,json=dict(
            order_id=key,name='KARMA '+sku,lifetime=3600,experience=dict(language='lt'),purchase=dict(amount=price)))
        url=link['payment_URL']
        if not isinstance(url,str) or not url.startswith(API+'/checkout-payment-link/payment-collection/'):
            raise RuntimeError()
        return url


async def webhook(request):
    raw=await request.read()
    sign=request.headers.get('X-Paysera-Signature','')
    if not SECRET or not re.fullmatch('[a-fA-F0-9]{64}',sign) or not hmac.compare_digest(
            hmac.digest(SECRET.encode(),raw,'sha256').hex(),sign.lower()):
        raise web.HTTPUnauthorized()
    try:
        body=json.loads(raw)
        event=body['event']
        order=body['order']
        oid=order['merchant_order_id']
        key=order['paysera_order_id']
        if not isinstance(key,str) or not key or not isinstance(oid,str):
            raise ValueError()
        row=ac.DB.execute('SELECT channel,cents FROM karma_orders WHERE id=? AND provider_id=?',(oid,key)).fetchone()
        if not row or row[0] not in ('test','live'):
            raise ValueError()
        if event['type']=='refund':
            with ac.DB:
                ac.DB.execute("UPDATE karma_orders SET state='refund_review' WHERE id=?",(oid,))
        elif event['type']=='order' and order.get('status')=='canceled':
            with ac.DB:
                ac.DB.execute("UPDATE karma_orders SET state='canceled' WHERE id=? AND state='pending'",(oid,))
        elif event['type']=='order' and event['name']=='amount_paid_updated' and order.get('status')=='paid':
            if (order['currency']!='EUR' or type(order['amount']) is not int or type(order['amount_paid']) is not int
                or order['amount']!=row[1] or order['amount_paid']!=row[1] or order.get('tip_amount')):
                raise ValueError()
            deliver(oid,row[0],row[1],key)
    except (ValueError,TypeError,KeyError,AttributeError):
        raise web.HTTPBadRequest()
    return web.Response(status=204)


async def handler(request):
    ac.guard(request)
    uid=ac.identity(request)
    if not uid:
        return ac.fail('Prisijunk prie KARMA paskyros.',401)
    if request.content_type!='application/json':
        raise web.HTTPUnsupportedMediaType()
    try:
        b=await request.json()
        if not isinstance(b,dict) or b.get('accountId')!=uid or ac.identity(request)!=uid:
            return ac.fail('Paskyra pasikeitė.',403)
        op=b.get('op')
        oid=b.get('id')
        sku=b.get('sku')
        method=channel()
        if throttle(uid):
            return ac.fail('Bandyk vėliau.',429)
        if op=='receipt' and isinstance(oid,str):
            row=ac.DB.execute('SELECT state,sku,channel FROM karma_orders WHERE user_id=? AND id=?',(uid,oid)).fetchone()
            return ac.respond(dict(state=row[0],sku=row[1],mode=row[2],account=ac.user(uid))) if row else ac.fail('Nerasta.',404)
        if op=='checkout':
            if method=='off' or (method=='test' and not ac.is_admin(uid)) or b.get('mode')!=method:
                return ac.fail('Mokėjimai neįjungti.',403)
            if not ac.limit(request):
                return ac.fail('Bandyk vėliau.',429)
            if not isinstance(sku,str) or sku not in CAT or b.get('cents')!=CAT[sku][2]:
                raise ValueError('Kaina pasikeitė.')
            if sku==PASS and (kp.C['epoch']/1000+(kp.season()+1)*kp.C['duration']*86400-time.time())<3700:
                return ac.fail('Sezonas baigiasi. Palauk naujo sezono.',409)
            create(uid,sku,oid,method,b.get('season'))
            try:
                url=await checkout(oid,sku,method)
            except (aiohttp.ClientError,TimeoutError,KeyError,ValueError,RuntimeError,TypeError,AttributeError):
                with ac.DB:
                    ac.DB.execute("UPDATE karma_orders SET state='failed' WHERE id=? AND state='pending'",(oid,))
                return ac.fail('„Paysera“ nepasiekiama. Užsakymas nepradėtas.',503)
            if ac.identity(request)!=uid or (method=='test' and not ac.is_admin(uid)):
                return ac.fail('Paskyra pasikeitė.',403)
            return ac.respond(dict(url=url))
        if not ac.is_admin(uid):
            return ac.fail('Prieiga negalima.',403)
        if op=='overview':
            return ac.respond(summary(uid,b.get('days',7)))
        if op=='configure':
            configure(uid,b)
            return ac.respond(dict(settings=settings))
        if op=='simulate':
            create(uid,sku,oid,'simulation',b.get('season'))
            deliver(oid,'simulation',CAT[sku][2])
            return ac.respond(dict(account=ac.user(uid),state=ac.DB.execute('SELECT state FROM karma_orders WHERE id=?',(oid,)).fetchone()[0]))
    except (ValueError,TypeError,KeyError) as err:
        if type(err) is ValueError and str(err).startswith(('Sezonas','Jau yra','Pirmiausia','Nustatymai','Leidžiama','Užsakymas jau')):
            return ac.fail(str(err))
        return ac.fail('Patikrink paketą, sezoną, nustatymus ir užsakymo būseną.')
    return ac.fail('Netinkama užklausa.')
