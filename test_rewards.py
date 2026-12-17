"""Deterministic HTTP regression tests. No external ad requests."""
import asyncio, datetime, os, tempfile, time
from pathlib import Path
from aiohttp import web, ClientSession, CookieJar
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
os.environ['KARMA_REWARD_AD_MODE']='off'
import app as a, accounts as ac, rewards as rw

async def main():
    runner=web.AppRunner(a.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
    count=0
    def ok(cond,label):
        nonlocal count
        assert cond,label
        count+=1;print('PASS',label,flush=True)
    original_day=rw.day;today=datetime.date(2026,12,12);rw.day=lambda:today.isoformat()
    try:
        async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as x,ClientSession(cookie_jar=CookieJar(unsafe=True)) as y,ClientSession(cookie_jar=CookieJar(unsafe=True)) as z,ClientSession(cookie_jar=CookieJar(unsafe=True)) as guest:
            async def post(c,path,body,status=200,**kw):
                async with c.post(url+path,json=body,**kw) as r:
                    assert r.status==status,(r.status,await r.text());return await r.json() if r.content_type=='application/json' else None
            async def reward(c,op,status=200,**kw):return await post(c,'/api/rewards',dict(op=op,**kw),status)
            pw='KarmaRewardsPass123!';email='reward@example.invalid'
            uid=(await post(x,'/api/accounts/register',{'name':'Rewards','email':email,'password':pw}))['account']['id']
            await post(y,'/api/accounts/login',{'email':email,'password':pw})
            other=(await post(z,'/api/accounts/register',{'name':'Second','email':'second@example.invalid','password':pw}))['account']['id']
            await reward(guest,'state',401);ok(True,'Unauthenticated requests denied')
            await post(x,'/api/rewards',{'op':'daily'},403,headers={'Origin':'https://evil.invalid'});ok(True,'Cross-origin rejected')
            s=(await reward(x,'state'))['state'];ok(s['index']==0 and not s['claimed'] and s['mode']=='off','Fresh account starts on day 1; ad mode off by default')
            await reward(x,'start',400,kind='bank');ok(True,'Ads disabled by default')
            r=await reward(x,'daily',bank=999999,credits=9999);ok(r['account']['wallet']=={'bank':25500,'credits':10} and r['state']['claimed'],'Daily reward uses server amount only')
            await reward(y,'daily',400);ok((await reward(y,'state'))['state']['claimed'],'Second device cannot collect same day twice')
            ok(not (await reward(z,'state'))['state']['claimed'],'Other user independent')
            rw.MODE='demo'
            await reward(z,'start',400,kind='double');ok(True,'Cannot double without daily claim')
            await reward(x,'start',400,kind='unknown');ok(True,'Unknown ad kind denied')
            r=await reward(x,'start',kind='bank');token=r['token'];await reward(y,'start',400,kind='bank');ok(True,'Only one active ad attempt per account')
            await reward(z,'finish',400,token=token);ok(True,'Token cannot be used by another account')
            await reward(x,'finish',400,token=token);ok(True,'Early completion denied')
            await reward(x,'cancel',token=token);await reward(x,'finish',400,token=token);ok(ac.user(uid)['wallet']['bank']==25500,'Canceled attempt cannot pay')
            async def finish(kind):
                t=(await reward(x,'start',kind=kind))['token']
                with ac.DB:ac.DB.execute('UPDATE karma_ad_attempts SET created=? WHERE token=?',(time.time()-4,t))
                r=await reward(x,'finish',token=t,amount=999999);return t,r
            t,r=await finish('bank');ok(r['account']['wallet']['bank']==26000 and r['state']['counts']['bank']==1,'Completed test bank ad adds 500 and increments counter')
            await reward(y,'finish',400,token=t);ok(True,'Ad replay denied across devices')
            _,r=await finish('double');ok(r['account']['wallet']['bank']==26500 and r['state']['counts']['double']==1,'Double adds exactly original daily amount')
            await reward(x,'start',400,kind='double');ok(True,'Double limit enforced')
            _,r=await finish('credits');ok(r['account']['wallet']['credits']==11,'Credit ad adds one')
            _,r=await finish('credits');await reward(x,'start',400,kind='credits');ok(r['account']['wallet']['credits']==12,'Credit cap enforced')
            _,r=await finish('bank');await reward(x,'start',400,kind='bank');ok(sum(r['state']['counts'].values())==5,'Global 5-ad cap enforced')
            today+=datetime.timedelta(days=2)
            s=(await reward(y,'state'))['state'];ok(s['index']==1 and not s['claimed'] and sum(s['counts'].values())==0,'Missed day preserves progression; ad counters reset')
            t=(await reward(x,'start',kind='bank'))['token'];with_old=time.time()-200
            with ac.DB:ac.DB.execute('UPDATE karma_ad_attempts SET created=?,expires=? WHERE token=?',(with_old,with_old+1,t))
            await reward(x,'finish',400,token=t);ok(True,'Expired attempt denied')
            t=(await reward(x,'start',kind='bank'))['token'];today+=datetime.timedelta(days=1)
            with ac.DB:ac.DB.execute('UPDATE karma_ad_attempts SET created=? WHERE token=?',(time.time()-5,t))
            await reward(x,'finish',400,token=t);await reward(x,'cancel',token=t);ok(True,'Previous UTC day token denied')
            expected=rw.SCHEDULE[1:];old=ac.user(uid)['wallet'].copy()
            for i,(b,c) in enumerate(expected,1):
                r=await reward(y,'daily');assert r['state']['index']==i
                today+=datetime.timedelta(days=1)
            got=ac.user(uid)['wallet'];ok(got['bank']==old['bank']+sum(x[0] for x in expected) and got['credits']==old['credits']+sum(x[1] for x in expected),'Days 2–7 give exact schedule')
            r=await reward(x,'daily');ok(r['state']['index']==0 and r['account']['wallet']['bank']==got['bank']+500,'After day 7 cycle restarts at day 1')
            rw.RATE.clear() # new simulated minute for remaining scenarios
            t=(await reward(x,'start',kind='bank'))['token'];rw.MODE='off'
            with ac.DB:ac.DB.execute('UPDATE karma_ad_attempts SET created=? WHERE token=?',(time.time()-5,t))
            await reward(x,'finish',400,token=t);await reward(x,'cancel',token=t);ok(True,'Changing ad mode invalidates pending claim')
            rw.MODE='demo';today+=datetime.timedelta(days=1)
            rw.QUEUE[ac.rank_id(uid)]={"ws":type("Socket",(),{"closed":False})(),"since":time.time()}
            try:
                await reward(x,'daily',400);await reward(x,'start',400,kind='credits');ok(True,'Rewards cannot be claimed during matchmaking')
            finally:rw.QUEUE.pop(ac.rank_id(uid),None)
            for f in ('rewards.js','rewards.css','reward-ads.js'):
                async with x.get(url+'/'+f) as r:assert r.status==200
            async with x.get(url+'/rewards.py') as r:assert r.status==404
            ok(True,'New frontend assets served, server source not exposed')
            # Reinitializing module preserves database progress.
            rw.init(ac.DB,a.ROOMS,a.RANK_QUEUE);ok((await reward(y,'state'))['state']['index']==1,'Progress persists across module initialization')
            rw.RATE[uid].extend([time.monotonic()]*40);await reward(x,'state',429);ok(True,'API rate limit rejects flooding')
    finally:
        rw.day=original_day;await runner.cleanup()
    print('ALL PASSED',count)

if __name__=='__main__':asyncio.run(main())
