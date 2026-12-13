import asyncio,os,tempfile
from pathlib import Path
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
os.environ.pop('KARMA_ADMIN_IDS',None)
from aiohttp import web, ClientSession, CookieJar
import app,accounts as ac
async def main():
 runner=web.AppRunner(app.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
 count=0
 def ok(v,label):
  nonlocal count
  assert v,label;count+=1;print('PASS',label,flush=True)
 async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as a,ClientSession(cookie_jar=CookieJar(unsafe=True)) as b,ClientSession(cookie_jar=CookieJar(unsafe=True)) as guest:
  async def req(c,route,body={},status=200,**kw):
   async with c.post(url+'/api/accounts/'+route,json=body,**kw) as r:
    assert r.status==status,(route,r.status,await r.text());return await r.json() if r.content_type=='application/json' else None
  aa=(await req(a,'register',dict(email='owner@example.invalid',password='KarmaTestPass123!',name='Owner')))['account'];bb=(await req(b,'register',dict(email='player@example.invalid',password='KarmaTestPass123!',name='Player')))['account']
  ok(not (await req(a,'me'))['admin'],'Default admin disabled')
  await req(a,'admin-grant',{'bank':1},403);ok(True,'No grant without configuration')
  os.environ['KARMA_ADMIN_IDS']=aa['id'].upper()
  me=await req(a,'me');ok(me['admin'] and len(me['adminItems'])==len(ac.CAT['store']),'Allowlisted session receives catalog')
  ok(not (await req(b,'me'))['admin'] and not (await req(guest,'me'))['admin'],'Other users and guests cannot see admin capability')
  await req(b,'admin-grant',{'bank':1000,'uid':aa['id']},403);await req(guest,'admin-grant',{'credits':1},403);ok(True,'No unauthorized grants even with known admin ID')
  await req(a,'admin-grant',{'bank':1},403,headers={'Origin':'https://example.invalid'});ok(True,'Cross-origin grant rejected')
  for bad in [{'bank':-1},{'credits':True},{'bank':1.5},{'bank':1000001},{'skin':'fake'},{'credits':10001},{}]:await req(a,'admin-grant',bad,400)
  ok(True,'Invalid and out-of-range grants rejected')
  u=(await req(a,'admin-grant',{'bank':1500,'credits':3,'skin':'back-jade-dragon','uid':bb['id']}))['account'];ok(u['wallet']=={'bank':26500,'credits':13} and 'back-jade-dragon' in u['profile']['purchasedSkins'],'Self grant adds exact amounts and cosmetic')
  ok((await req(b,'me'))['account']['wallet']==bb['wallet'],'Cannot modify another account')
  u=(await req(a,'change',{'op':'equip','type':'back','value':'jade-dragon'}))['account'];ok(u['profile']['cosmetics']['back']=='jade-dragon','Granted skin equips')
  u=(await req(a,'admin-grant',{'skin':'all'}))['account'];ok(set(u['profile']['purchasedSkins'])==set(ac.CAT['store']) and len(u['profile']['purchasedSkins'])==len(ac.CAT['store']),'All shop cosmetics granted without duplicates')
  ok(ac.DB.execute('SELECT count(*) FROM karma_admin_audit').fetchone()[0]==2,'Audit contains two successful grants')
  os.environ.pop('KARMA_ADMIN_IDS');await req(a,'admin-grant',{'bank':1},403);ok(True,'Revoked admin access enforced')
 await runner.cleanup();print('ALL PASSED',count)
asyncio.run(main())
