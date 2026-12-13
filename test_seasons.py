"""Season migration, actual authenticated API, month rollover and foley metadata."""
import asyncio, os, tempfile, secrets
from pathlib import Path
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
from aiohttp import web, ClientSession, CookieJar
import app as a, accounts as ac, seasons as s

async def main():
    runner=web.AppRunner(a.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
    count=0
    def ok(cond,label):
        nonlocal count
        assert cond,label;count+=1;print('PASS',label,flush=True)
    async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as c, ClientSession(cookie_jar=CookieJar(unsafe=True)) as d, ClientSession() as guest:
        async def post(client,path,body,status=200):
            async with client.post(url+path,json=body) as r:
                assert r.status==status,(r.status,await r.text());return await r.json()
        async def reg(client,name):return (await post(client,'/api/accounts/register',dict(name=name,email=name+'@example.invalid',password='KarmaTestPass123!')))['account']['id']
        async def season(client=c,op='season',status=200,**kw):return await post(client,'/api/social',dict(op=op,**kw),status)
        u,v=await reg(c,'SeasonOne'),await reg(d,'SeasonTwo');x,y=ac.rank_id(u),ac.rank_id(v)
        s.current=lambda:'2026-12'
        with ac.DB:ac.DB.execute('INSERT INTO rank_players VALUES(?,?,?,?)',(x,800,40,30))
        r=await season();ok(r['me']['rp']==0 and r['total']==0,'Lifetime RP does not seed seasonal RP')
        await season(guest,status=401);ok(True,'Unauthenticated request rejected')
        await season(op='season_claim',season='2026-12',status=400);ok(True,'Active season cannot be claimed')
        await post(c,'/api/accounts/change',{'op':'equip','type':'title','value':'season-gold'},400);ok(True,'Locked seasonal title rejected')
        def finish(winner=0):
            room=dict(matchId=secrets.token_hex(8),phase='finished',players=[{'account':x},{'account':y}],order=[winner,1-winner],rules={'ranked':True});a.settle_ranked(room);return room
        room=finish();room['rankedSettled']=False;a.settle_ranked(room)
        r=await season();ok(r['me']['rp']==22 and r['me']['rankPlayed']==1,'Ranked result atomic and idempotent');ok(a.rating_for(x)['points']==822,'Lifetime rating preserved')
        for _ in range(18):finish()
        r=await season();ok(r['me']['rp']==418 and r['me']['position']==1 and r['total']==2,'Season qualification and real ordering')
        s.current=lambda:'2027-01'
        r=await season();ok(r['me']['rp']==0 and r['past']==['2026-12'],'Month rollover starts from zero, retains archive')
        r=await season(season='2026-12');ok(r['eligible'] and not r['claimed'] and r['me']['rp']==418,'Ended season eligible')
        await season(d,op='season_claim',season='2026-12',status=400);ok(True,'Unqualified player cannot claim')
        r=await season(op='season_claim',season='2026-12');ok(r['account']['wallet']['bank']==30000 and 'season-gold' in r['account']['profile']['seasonTitles'],'Reward credited server-side')
        await season(op='season_claim',season='2026-12',status=400);ok(ac.user(u)['wallet']['bank']==30000,'Duplicate reward blocked')
        await post(c,'/api/accounts/change',{'op':'equip','type':'title','value':'season-gold'});ok(ac.user(u)['profile']['cosmetics']['title']=='season-gold','Season title equippable')
        await season(season='2028-01',status=400);await season(op='season_claim',status=400);ok(True,'Unknown season and missing claim rejected')
        finish();ok((await season())['me']['rp']==22 and (await season(season='2026-12'))['me']['rp']==418,'New match updates only current month')
    await runner.cleanup();print('ALL PASSED',count)
if __name__=='__main__':asyncio.run(main())
