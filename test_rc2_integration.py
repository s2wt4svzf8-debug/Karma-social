"""RC2 full-server bundle, catalog, server case rewards and integer prize regression."""
import asyncio, json, os, re, tempfile
from pathlib import Path
from urllib.parse import urlsplit
from aiohttp import web, ClientSession, CookieJar
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
import app as a, accounts as ac

count=0
def ok(value,label):
    global count
    assert value,label
    count+=1
    print('PASS',label,flush=True)

async def main():
    runner=web.AppRunner(a.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start()
    url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
    try:
        async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as c, ClientSession(cookie_jar=CookieJar(unsafe=True)) as other, ClientSession() as guest:
            h=await (await c.get(url+'/health')).json();ok(h['version']==h['build']==a.VERSION and h['accounts'] and h['ranked'],'Server health, account DB and release version')
            paths=[x.relative_to(a.PUBLIC).as_posix() for x in a.PUBLIC.rglob('*') if x.is_file()]
            sem=asyncio.Semaphore(12)
            async def check(path):
                async with sem, c.get(url+'/'+path) as r:
                    assert r.status==200 and await r.read()==(a.PUBLIC/path).read_bytes(),path
            await asyncio.gather(*(check(path) for path in paths));ok(True,f'All {len(paths)} packaged frontend files served byte-for-byte')
            for path in ('/accounts.py','/app.py','/account_catalog.json','/karma_rank.sqlite3','/.gitignore'):
                async with c.get(url+path) as r:assert r.status==404,path
            ok(True,'Server source and databases not exposed')
            sw=(a.PUBLIC/'sw.js').read_text();cachepaths=re.findall(r'''["'](\./[^"']+)["']''',sw.split('];',1)[0]);assert all((a.PUBLIC/urlsplit(path).path[2:]).is_file() or path=='./' for path in cachepaths);ok(True,f'All {len(cachepaths)} precache references resolve')
            async def req(client,route,data={},status=200):
                async with client.post(url+'/api/accounts/'+route,json=data) as r:
                    assert r.status==status,(route,r.status,await r.text());return await r.json()
            credentials={'email':'rc2@example.invalid','password':'KarmaTestPass123!','name':'RC2Tester'}
            user=(await req(c,'register',credentials))['account'];uid=user['id'];await req(other,'login',credentials)
            await req(guest,'change',{'op':'case_open','id':'classic'},401);ok(True,'Guest cannot claim an account case')
            await req(c,'change',{'op':'case_open','id':'classic','progress':100,'reward':'case-back-moonlit-vault'},400);ok(True,'Forged progress and reward rejected')
            item=ac.CAT['store']['back-linen'];bought=(await req(c,'change',{'op':'buy','id':'back-linen','price':0}))['account'];ok(bought['wallet']['bank']==25000-item['price'] and bought['profile']['cosmetics']['back']=='linen','New cosmetic uses authoritative server price')
            # Settlement fixtures test the actual server settlement code, not untrusted HTTP claims.
            def settle(index, place=1, **rules):
                room=dict(phase='finished',matchId='rc2-'+str(index),rules={'solo':True,'stake':0,'ranked':False,**rules},players=[{'uid':uid}, {'bot':True}],order=[0,1] if place==1 else [1,0]);ac.settle(room);return room
            settle('online',solo=False);settle('ranked',ranked=True);ok(ac.case_progress(ac.user(uid)['profile'])['matches']==0,'Non-solo and Ranked games do not advance free-solo cases')
            for i in range(10):settle(i,place=1 if i<5 else 2)
            ok(ac.case_progress(ac.user(uid)['profile'])['matches']==10 and ac.case_progress(ac.user(uid)['profile'])['wins']==5,'Ten settled free games and five wins counted')
            settle(0);ok(ac.case_progress(ac.user(uid)['profile'])['matches']==10,'Duplicate match cannot advance case progress')
            p=ac.user(uid)['profile'];before=set(p['purchasedSkins']);wallet=ac.user(uid)['wallet'];r=await req(c,'change',{'op':'case_open','id':'classic','reward':'fake'});reward=r['caseReward'];ok(reward['id'] not in before and reward['rarity'] in ac.CASE_RARITIES['classic'] and reward['id'] in r['account']['profile']['purchasedSkins'] and r['account']['wallet']==wallet,'Server selects and persists an unowned case reward without changing wallet')
            await req(other,'change',{'op':'case_open','id':'classic'},400);ok(True,'Duplicate weekly case blocked across devices')
            await req(other,'change',{'op':'equip','type':reward['type'],'value':reward['value']});ok((await req(c,'me'))['account']['profile']['cosmetics'][reward['type']]==reward['value'],'Case reward equips on another device')
            r=await req(other,'change',{'op':'case_open','id':'royal'});ok(r['caseReward']['rarity']=='Epic','Royal case opens after five verified wins')
            # Claim logic at milestones without fabricating a production account result.
            p=ac.user(uid)['profile'];p['caseProgress']['totalWins']=50
            with ac.DB:ac.write_profile(uid,p)
            for name in ('legendary','joker'):
                r=await req(c,'change',{'op':'case_open','id':name});ok(r['caseReward']['rarity'] in ac.CASE_RARITIES[name],name+' milestone reward')
            p=ac.user(uid)['profile'];p['caseProgress']['week']-=1;reset=ac.case_progress(p);ok(reset['matches']==reset['wins']==0 and not reset['classic'] and reset['totalWins']==50,'Weekly reset preserves lifetime progress')
            stakes=list(range(10,1010))+[100000];ok(all(sum(ac.stake_payout(stake,n,p) for p in range(1,n+1))==stake*n for stake in stakes for n in (2,3,4)),f'{len(stakes)*3} prize pools conserve all tokens')
    finally:await runner.cleanup()
asyncio.run(main());print('ALL PASSED',count)
