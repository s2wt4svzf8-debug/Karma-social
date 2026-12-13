import asyncio,os,tempfile,secrets
from pathlib import Path
from aiohttp import web,ClientSession,CookieJar
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
import app,accounts as ac,competitive as co
async def main():
 runner=web.AppRunner(app.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
 sessions=[ClientSession(cookie_jar=CookieJar(unsafe=True)) for _ in range(5)]
 n=0
 def ok(v,label):
  nonlocal n
  assert v,label;n+=1;print('PASS',label)
 async def post(s,route,b,expected=200):
  async with s.post(url+'/api/accounts/'+route,json=b) as r:
   assert r.status==expected,(b,r.status,await r.text());return await r.json()
 async def call(s,op,expected=200,**kw):return await post(s,'codes',dict(op=op,**kw),expected)
 async def reg(s,name,ref=''):return (await post(s,'register',dict(name=name,email=name+'@example.invalid',password='KarmaTestPass123!',referral=ref)))['account']['id']
 try:
  x,y,z,q,guest=sessions;i=await reg(x,'Creator');j=await reg(y,'Newbie');await call(guest,'state',401);ok(True,'login required')
  ok((await call(x,'create',code='Edvinas'))['state']['code']=='EDVINAS','custom alias normalized')
  await call(y,'create',409,code='edvinas');ok(True,'unique namespace')
  await call(x,'create',409,code='SECOND');ok(True,'one alias per owner')
  await call(x,'redeem',400,code='EDVINAS');ok(True,'own code rejected')
  await call(y,'redeem',code='edvinas');ok(co.referral_state(i)['invited']==1,'redeem links existing account before play')
  await call(y,'redeem',400,code='EDVINAS');ok(True,'duplicate referral blocked')
  k=await reg(z,'Signup','EDVINAS');ok(co.referral_state(i)['invited']==2,'registration accepts custom alias')
  def room(ids):return dict(matchId=secrets.token_hex(8),phase='finished',accountSettled=True,players=[dict(uid=u) for u in ids],order=list(range(len(ids))),rules={'ranked':False,'solo':False},public=True,forfeits=[])
  others=[secrets.token_hex(12) for _ in range(3)]
  for o in others:
   with ac.DB:ac.DB.execute('INSERT INTO karma_users VALUES(?,NULL,NULL,NULL,?,25000,10)',(o,__import__('json').dumps(ac.fresh())))
  for o in [others[0],others[1],others[2],others[0]]:co.record(room([j,o]))
  ok(ac.user(i)['wallet']['bank']==25000,'no reward before qualifying');r=room([j,others[1]]);co.record(r);co.record(r);ok(ac.user(i)['wallet']['bank']==27500 and ac.user(j)['wallet']['bank']==27500,'both paid exactly once');ok((await call(x,'state'))['state']['rewarded']==1,'creator counter')
  await call(y,'promo',403,code='GIFT',bank=1000,credits=2,days=1,uses=1);ok(True,'admin gate');os.environ['KARMA_ADMIN_IDS']=i
  await call(x,'promo',code='GIFT',bank=1000,credits=2,skin='frame-prism',days=1,uses=1);ok(True,'admin creates promo')
  a=(await call(z,'redeem',code='gift'))['account'];ok(a['wallet']=={'bank':26000,'credits':12} and 'frame-prism' in a['profile']['purchasedSkins'],'promo wallet and owned frame')
  await call(y,'redeem',400,code='gift');ok(True,'global cap enforced');await call(z,'redeem',400,code='gift');ok(True,'repeat denied')
  await call(x,'promo',code='AVATAR26',skin='avatar:A09',days=1,uses=2);a=(await call(z,'redeem',code='AVATAR26'))['account'];ok('A09' in a['profile']['passAvatars'],'avatar reward');await post(z,'change',{'op':'avatar','value':'A09'});ok(ac.user(k)['profile']['avatar']=='A09','gift avatar equip');await call(x,'promo',code='TITLE26',skin='title:pass-royal',days=1,uses=2);await call(z,'redeem',code='TITLE26');await post(z,'change',{'op':'equip','type':'title','value':'pass-royal'});ok(ac.user(k)['profile']['cosmetics']['title']=='pass-royal','gift title equip');
  await call(x,'promo',code='EXPIRED',bank=100,credits=0,days=1,uses=2);with_db=ac.DB;with_db.execute('UPDATE karma_codes SET expires=0 WHERE code=?',('EXPIRED',));with_db.commit();await call(y,'redeem',400,code='EXPIRED');ok(True,'expiration enforced')
  await call(y,'tutorial',400,answers=[0]);ok(True,'incorrect tutorial blocked');a=(await call(y,'tutorial',answers=[0,1,1,0,2,1]))['account'];ok(a['wallet']['bank']==28500,'tutorial grant');a=(await call(y,'tutorial',answers=[0,1,1,0,2,1]))['account'];ok(a['wallet']['bank']==28500,'tutorial idempotent')
  for f in ('player.js','player.css','pass.js','pass.css','pass-catalog.js','notifications.js','notifications.css'):
   async with x.get(url+'/'+f) as r:ok(r.status==200,'server serves '+f)
 finally:
  for s in sessions:await s.close()
  await runner.cleanup()
 print('ALL PASSED',n)
if __name__=='__main__':asyncio.run(main())
