"""Local HTTP/WS and deterministic server settlement tests, temporary DB only."""
import asyncio, os, tempfile, json, secrets
from pathlib import Path
from aiohttp import web, ClientSession, CookieJar
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
import app as a, accounts as ac, competitive as c
from test_karma import read_type

async def main():
    runner=web.AppRunner(a.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
    count=0
    def ok(cond,label):
        nonlocal count
        assert cond,label
        count+=1;print('PASS',label,flush=True)
    sessions=[ClientSession(cookie_jar=CookieJar(unsafe=True)) for _ in range(7)]
    async def post(s,path,body,status=200,**kw):
        async with s.post(url+path,json=body,**kw) as r:
            assert r.status==status,(r.status,await r.text());return await r.json() if r.content_type=='application/json' else None
    async def social(s,op,status=200,**kw):return await post(s,'/api/social',dict(op=op,**kw),status)
    async def reg(s,name,ref='',status=200):return await post(s,'/api/accounts/register',dict(name=name,email=name+'@example.invalid',password='KarmaTestPass123!',referral=ref),status)
    try:
        x,y,z,q,t,bad,guest=sessions
        i=(await reg(x,'Inviter'))['account']['id']
        await reg(bad,'BadRef','0'*24,400);ok(not ac.DB.execute("SELECT 1 FROM karma_users WHERE email='badref@example.invalid'").fetchone(),'Invalid referral rolls back account creation')
        j=(await reg(y,'Invitee',i.upper()))['account']['id'];k=(await reg(z,'Opponent1'))['account']['id'];l=(await reg(q,'Opponent2'))['account']['id'];m=(await reg(t,'Opponent3'))['account']['id']
        ok((await social(x,'referrals'))['invited']==1 and (await social(y,'referrals'))['registered'],'Referral accepted once at email registration')
        await social(guest,'leaderboard',401);ok(True,'Unauthenticated leaderboard refused')
        await social(x,'profile',400,id='x');ok(True,'Invalid public player ID refused')
        await post(x,'/api/social',{'op':'leaderboard'},403,headers={'Origin':'https://evil.invalid'});ok(True,'Cross-origin leaderboard blocked')
        empty=await social(x,'leaderboard');ok(empty['items']==[] and empty['me']['position'] is None,'New leaderboard empty, no fictional rows')
        with ac.DB:
            for uid,rp,played,wins in [(i,450,5,3),(j,450,6,4),(k,800,4,4),(l,600,8,2),(m,0,5,0)]:ac.DB.execute('INSERT INTO rank_players VALUES(?,?,?,?)',(ac.rank_id(uid),rp,played,wins))
            ac.DB.execute('INSERT INTO rank_players VALUES(?,?,?,?)',('guest-key',99999,20,20))
        board=await social(x,'leaderboard');ok([p['id'] for p in board['items']]==[l,j,i,m] and board['me']['position']==3,'Rank order and qualification, authenticated users only')
        p=(await social(x,'profile',id=j))['player'];ok(p['rank']=='gold' and p['winRate']==66.7 and not {'email','wallet','password','history','credits'}&p.keys(),'Public profile rank, win rate and privacy')
        with ac.DB:
            for n in range(105):
                uid=secrets.token_hex(12);ac.DB.execute('INSERT INTO karma_users VALUES(?,NULL,NULL,NULL,?,25000,10)',(uid,json.dumps(ac.fresh('Fixture'))));ac.DB.execute('INSERT INTO rank_players VALUES(?,?,?,?)',(ac.rank_id(uid),1000+n,5,4))
        board=await social(x,'leaderboard');ok(len(board['items'])==100 and board['total']==109 and board['me']['position']==108,'TOP 100 with exact position beyond 100')
        def room(ids,order=None,**kw):return dict(matchId=secrets.token_hex(8),phase='finished',accountSettled=True,rankedSettled=True,players=[dict(uid=u) for u in ids],order=order or list(range(len(ids))),rules={'ranked':False,'solo':False},public=True,forfeits=[],**kw)
        rr=room([j,k,l],order=[1,0,2]);c.record(rr);c.record(rr);rr.pop('competitiveRecorded');c.record(rr)
        h=(await social(y,'profile',id=k))['head'];h2=(await social(z,'profile',id=j))['head'];ok(h==[{'mode':'casual','ahead':0,'behind':1}] and h2[0]['ahead']==1,'Head-to-head order and idempotence; symmetric viewpoint')
        ok((await social(y,'profile',id=l))['head'][0]['ahead']==1,'Multiplayer head-to-head counts higher finishing place')
        ok((await social(y,'referrals'))['progress']==1,'Unique eligible match counted')
        # Explicit invalid cases, independent of random ID.
        for mode in ('solo','private','forfeit','guest','inviter'):
            v=room([j,k]);
            if mode=='solo':v['rules']['solo']=True
            if mode=='private':v['public']=False
            if mode=='forfeit':v['forfeits']=[1]
            if mode=='guest':v['players'][1]['uid']=None
            if mode=='inviter':v['players'][1]['uid']=i
            c.record(v)
        ok((await social(y,'referrals'))['progress']==1,'Solo, private, forfeit, guest and inviter games excluded')
        for _ in range(4):c.record(room([j,k]))
        ok((await social(y,'referrals'))['progress']==5 and not (await social(y,'referrals'))['paid'],'Five games alone insufficient with fewer than three opponents')
        r=room([j,m]);c.record(r);c.record(r);r.pop('competitiveRecorded');c.record(r)
        ok(ac.user(i)['wallet']['bank']==27500 and ac.user(j)['wallet']['bank']==27500 and (await social(y,'referrals'))['paid'],'Both rewards paid exactly once after three distinct opponents')
        c.record(room([j,m]));ok(ac.user(i)['wallet']['bank']==27500,'No repeat referral rewards')
        with ac.DB:
            for _ in range(9):ac.DB.execute('INSERT INTO karma_referrals VALUES(?,?,0,0)',(secrets.token_hex(12),i))
        await reg(bad,'LimitRef',i,400);ok(not ac.DB.execute("SELECT 1 FROM karma_users WHERE email='limitref@example.invalid'").fetchone(),'Referral registration cap enforced transactionally')
        rr=room([j,k]);rr['rules']['ranked']=True;c.record(rr);ok({x['mode'] for x in (await social(y,'profile',id=k))['head']}=={'casual','ranked'},'Ranked and casual H2H kept separately')
        c.init(ac.DB);ok((await social(y,'referrals'))['paid'],'Competitive migration is idempotent and preserves rewards')
        # Actual WS join + finish callback, not just direct ledger calls.
        wx=await x.ws_connect(url+'/ws');wz=await z.ws_connect(url+'/ws')
        await wx.send_json({'op':'create','max':2,'timer':30,'public':True});ses=await read_type(wx,'session');await read_type(wx,'state');code=ses['code']
        await wz.send_json({'op':'join','code':code});zs=await read_type(wz,'session');await read_type(wz,'state');await read_type(wx,'state')
        await wz.send_json({'op':'ready','value':True});await read_type(wx,'state');await read_type(wz,'state');await wx.send_json({'op':'start'});state=await read_type(wx,'state');await read_type(wz,'state')
        await wz.close();await asyncio.sleep(.2);wz=await z.ws_connect(url+'/ws');await wz.send_json({'op':'join','code':code,'token':zs['token']});await read_type(wz,'session');res=await read_type(wz,'state');ok(res['matchId']==state['matchId'] and res['players'][1]['connected'],'Reconnect restores same server match')
        async with guest.ws_connect(url+'/ws') as wg:
            await wg.send_json({'op':'join','code':code,'token':'incorrect'});await read_type(wg,'error');ok(True,'Invalid session token denied')
        r=a.ROOMS[code];r['phase']='finished';r['order']=[0,1];await a.broadcast(r);await read_type(wx,'state');await read_type(wz,'state');ok((await social(x,'profile',id=k))['head'][0]['ahead']>=1,'Finish broadcast persists competitive record')
        await wx.close();await wz.close()
        for f in ('competitive.js','competitive.css'):
            async with x.get(url+'/'+f) as resp:ok(resp.status==200,'Serves '+f)
        async with x.get(url+'/competitive.py') as resp:ok(resp.status==404,'Server source not exposed')
    finally:
        for s in sessions:await s.close()
        await runner.cleanup()
    print('ALL PASSED',count)
if __name__=='__main__':asyncio.run(main())
