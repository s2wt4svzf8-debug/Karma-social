import asyncio, json, os, tempfile, time
from pathlib import Path
from aiohttp import web, ClientSession, CookieJar
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
import app as a
import accounts as ac
import karma_pass as kp
async def main():
 runner=web.AppRunner(a.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
 count=0
 def ok(cond,label):
  nonlocal count
  assert cond,label;count+=1;print('PASS',label,flush=True)
 async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as one,ClientSession(cookie_jar=CookieJar(unsafe=True)) as guest:
  async def post(client,route,body={},status=200):
   async with client.post(url+'/api/accounts/'+route,json=body) as r:
    assert r.status==status,(route,r.status,await r.text());return await r.json()
  u=(await post(one,'register',{'name':'PassTester','email':'pass@example.invalid','password':'KarmaPassTest123!'}))['account'];uid=u['id'];season=kp.season();base={'season':season,'track':'free','level':1}
  async def change(b,status=200,client=one):return await post(client,'change',b,status)
  await change({'op':'pass_claim',**base},401,guest);ok(True,'Unauthenticated claim blocked')
  await change({'op':'pass_claim',**base,'xp':3000},400);ok(True,'Client XP ignored, locked claim blocked')
  await change({'op':'pass_admin','season':season},403);ok(True,'Non-admin premium activation blocked')
  await change({'op':'avatar','value':'A09'},400);ok(True,'Exclusive avatar locked')
  await change({'op':'equip','type':'back','value':'legacy'},400);ok(True,'Exclusive back locked')
  await change({'op':'buy','id':'pass-back-legacy'},400);ok(True,'Pass items cannot be purchased from shop')
  def room(mid,ranked=False,forfeit=False,place=1):
   return {'matchId':mid,'phase':'finished','order':[0,1] if place==1 else [1,0],'rules':{'ranked':ranked,'solo':not ranked},'players':[{'uid':uid},{}],'forfeits':[0] if forfeit else []}
  r=room('first');ac.settle(r);ok(ac.user(uid)['profile']['pass']['xp']==100,'Real settlement awards 100 pass XP')
  r['accountSettled']=False;ac.settle(r);ok(ac.user(uid)['profile']['pass']['xp']==100,'Duplicate settlement cannot award twice')
  ac.settle(room('ranked',ranked=True));ok(ac.user(uid)['profile']['pass']['xp']==220,'Ranked settlement awards separate 120 pass XP')
  ac.settle(room('forfeit',forfeit=True,place=2));ok(ac.user(uid)['profile']['pass']['xp']==220,'Forfeit no pass XP')
  await change({'op':'pass_claim',**base,'track':'premium'},400);ok(True,'Premium claim blocked without entitlement')
  a1=(await change({'op':'pass_claim',**base}))['account'];ok(a1['wallet']['bank']==25500,'Currency credited once')
  await change({'op':'pass_claim',**base},400);ok(ac.user(uid)['wallet']['bank']==25500,'Duplicate reward cannot pay twice')
  await change({'op':'pass_claim',**base,'season':season-1},400);ok(True,'Old season claim rejected')
  os.environ['KARMA_ADMIN_IDS']=uid
  a1=(await change({'op':'pass_admin','season':season}))['account'];ok(a1['profile']['pass']['premium'],'Authorized admin activates premium')
  a1=(await change({'op':'pass_claim',**base,'track':'premium'}))['account'];ok(a1['wallet']['bank']==27000,'Retroactive premium claim works')
  for i in range(28):ac.settle(room('fixture'+str(i)))
  ok(ac.user(uid)['profile']['pass']['xp']==3000,'Progress capped at 30 tiers')
  for track,level in [('premium',5),('free',10),('premium',15),('free',20),('free',30),('premium',30)]:await change({'op':'pass_claim','track':track,'level':level,'season':season})
  p=ac.user(uid)['profile'];ok(all(x in p['purchasedSkins'] for x in ('pass-back-legacy','pass-frame-legacy','pass-table-legacy')),'All exclusive cosmetics granted')
  ok(p['passAvatars']==['A09'] and set(p['passTitles'])=={'pass-legacy','pass-royal'},'Avatar and titles granted')
  for t,v in [('back','legacy'),('frame','legacy'),('table','legacy'),('title','pass-royal')]:await change({'op':'equip','type':t,'value':v})
  await change({'op':'avatar','value':'A09'});ok(ac.user(uid)['profile']['avatar']=='A09','Exclusive avatar equip works')
  p=ac.user(uid)['profile'];p['pass']['season']=season-1;ac.write_profile(uid,p);ac.DB.commit();ac.settle(room('newseason'));p=ac.user(uid)['profile'];ok(p['pass']['xp']==100 and not p['pass']['premium'] and p['pass']['claimed']==[],'New season resets progress and entitlement');ok('pass-back-legacy' in p['purchasedSkins'],'Earned cosmetics persist across seasons')
 await runner.cleanup();print('ALL PASSED',count)
if __name__=='__main__':asyncio.run(main())
