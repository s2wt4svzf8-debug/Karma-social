"""Stability regression: bot choices/conservation, settlement retries, strict ranked gate."""
import asyncio, os, tempfile, secrets, sqlite3, json
from pathlib import Path
from aiohttp import web, ClientSession
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
import app as a, accounts as ac, competitive as co
n=0
def ok(cond,label):
 global n
 assert cond,label;n+=1;print('PASS',label,flush=True)
def room(seats=2,refill=True,equal=True):
 r=dict(code='TEST27',phase='lobby',rules=dict(max=seats,ranked=False,solo=False,timer=10,refill=refill,equal=equal),players=[dict(name=f'Bot {i}',avatar='🃏',bot=True,host=i==0,ws=None,token=secrets.token_hex(8)) for i in range(seats)],created=a.now())
 a.deal(r);return r
# 120 full simulated games, all four rule combinations and all supported seat counts.
for seats in (2,3,4):
 for refill in (False,True):
  for equal in (False,True):
   maxmoves=0
   for trial in range(10):
    r=room(seats,refill,equal)
    for i in range(3000):
     if r['phase']=='finished':break
     assert not r['players'][r['turn']]['out']
     a.bot_turn(r)
     cards=r['deck']+r['pile']+r['burned']+[c for p in r['players'] for zone in ('hand','up','down') for c in p[zone] if c]
     assert len(cards)==52 and len({c['id'] for c in cards})==52,'Card lost or duplicated'
    assert r['phase']=='finished' and sorted(r['order'])==list(range(seats)),(seats,refill,equal,i)
    maxmoves=max(maxmoves,r['moves'])
   ok(True,f'10 complete bot games: {seats} seats, refill={refill}, equal={equal}; max {maxmoves} moves, all 52 cards conserved')
# Deterministic preference: don't waste 2 when ordinary 4 is valid.
r=room();p=r['players'][0];p['hand']=[dict(id='2♠',r='2',s='♠'),dict(id='4♠',r='4',s='♠')];r['pile']=[];a.bot_turn(r);ok(r['lastCards'][0]['r']=='4','Ordinary card preferred over special 2')
async def main():
 runner=web.AppRunner(a.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
 try:
  async with ClientSession() as session:
   h=await (await session.get(url+'/health')).json();ok(h['version']==h['build']=='1.1.0-rc2','Version consistent')
   a.REQUIRE_RANKED_ACCOUNT=True
   async with session.ws_connect(url+'/ws') as ws:
    await ws.send_json(dict(op='queue_join',size=2,accountKey=secrets.token_hex(32)));msg=await ws.receive_json();ok(msg['type']=='error' and not a.RANK_QUEUE,'Public release strict Ranked blocks guest queue')
    await ws.send_json(dict(op='rank_info',accountKey=secrets.token_hex(32)));msg=await ws.receive_json();ok(not msg['authorized'],'Strict mode blocks guest rating identity')
   a.REQUIRE_RANKED_ACCOUNT=False
   async with session.ws_connect(url+'/ws') as ws:
    await ws.send_json(dict(op='queue_join',size=2,accountKey=secrets.token_hex(32)));msg=await ws.receive_json();ok(msg['type']=='queue_status','Legacy preview queue remains available')
  uid=secrets.token_hex(12)
  with ac.DB:ac.DB.execute('INSERT INTO karma_users VALUES(?,NULL,NULL,NULL,?,25000,10)',(uid,json.dumps(ac.fresh())))
  r=room();r['players'][0]['uid']=uid;r['phase']='finished';r['order']=[0,1];r['rules']['solo']=True
  original=ac.settle
  def fail_once(_):raise sqlite3.OperationalError('simulated transient failure')
  ac.settle=fail_once
  try:await a.broadcast(r)
  finally:ac.settle=original
  ok(a.settlement_pending(r) and ac.user(uid)['profile']['stats']['matches']==0,'Failed save remains pending without award')
  r['settlementAttemptAt']=0;a.ROOMS[r['code']]=r
  for _ in range(20):
   if not a.settlement_pending(r):break
   await asyncio.sleep(.2)
  ok(not a.settlement_pending(r) and ac.user(uid)['profile']['stats']['matches']==1,'Ticker retries failed save and settles once')
  await a.broadcast(r);ok(ac.user(uid)['profile']['stats']['matches']==1,'Repeated broadcast cannot duplicate match')
 finally:await runner.cleanup()
asyncio.run(main());print('ALL PASSED',n)
