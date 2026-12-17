"""Private in-process test using disposable SQLite accounts, never the deployed DB."""
import asyncio, json, os, secrets, tempfile, time
from pathlib import Path
from aiohttp import web, ClientSession
tmp=tempfile.TemporaryDirectory()
os.environ.update(KARMA_STORAGE="sqlite",KARMA_RANK_DB=tmp.name+"/qa.sqlite3",KARMA_REQUIRE_CLOUD="",KARMA_PUBLIC_URL="",KARMA_ALLOWED_ORIGINS="")
import app as a, accounts as ac

def full_games():
    for mode,n in [('classic',3),('express',2),('duo',4),('chaos',4),('adventure',2),('showdown',2),('knockout',4)]:
        for j in range(5):
            layout=mode if mode in ('express','duo','chaos') else 'classic'
            r=dict(code='QA',phase='lobby',rules=dict(max=n,timer=10,refill=layout!='express',equal=True,solo=False,variant=mode,layout=layout,difficulty=1,chaos=['switch','shuffle','reverse','freeze'] if mode=='chaos' else []),players=[dict(name='QA'+str(i),avatar='🃏',ws=None,token=str(i),bot=True,host=i==0) for i in range(n)])
            a.deal(r)
            for _ in range(4000):
                cards=r['deck']+r['pile']+r['burned']+[c for p in r['players'] for k in ('hand','up','down') for c in p[k] if c]
                assert len(cards)==len({c['id'] for c in cards})==52
                if r['phase']=='finished':break
                a.bot_turn(r)
            assert r['phase']=='finished' and sorted(r['order'])==list(range(n)),mode
        print("PASS 5 full rounds",mode,flush=True)

async def test_cases():
    runner=web.AppRunner(a.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        base="http://127.0.0.1:%d/api/accounts/"%site._server.sockets[0].getsockname()[1]
        tokens=[secrets.token_urlsafe(32) for i in range(2)]
        with ac.DB:
            for i,t in enumerate(tokens):
                uid="owner" if i==0 else "player"
                p=ac.fresh("QA"+str(i))
                p['fullWardrobe']=i==0
                ac.DB.execute("INSERT INTO karma_users(id,profile,bank,credits) VALUES(?,?,?,?)",(uid,json.dumps(p),25000,10))
                ac.DB.execute("INSERT INTO karma_sessions VALUES(?,?,?)",(ac.digest(t),uid,int(time.time())+600))
            ac.DB.execute("INSERT INTO karma_owner(slot,user_id) VALUES(1,?)",('owner',))
        async with ClientSession() as client:
            async def post(i,route,body,status=200):
                r=await client.post(base+route,headers={'Cookie':ac.COOKIE+'='+tokens[i]},json=body)
                assert r.status==status,(r.status,await r.text())
                return await r.json()
            html=(await post(0,'me',{}))['privateActions']
            assert 'privateActions' not in await post(1,'me',{})
            assert 'data-owner-chest' not in Path('public/index.html').read_text()
            before=ac.user('owner')
            for tier in ['legendary','joker','classic','royal']:
                assert 'data-owner-chest="'+tier+'"' in html
                body=dict(op='case_admin_open',id=tier)
                await post(1,'change',body,403)
                await post(0,'change',dict(op='case_open',id=tier),400)
                first=(await post(0,'change',body))['caseReward']
                assert not first.get('duplicate') and first['rarity'] in ac.CASE_RARITIES[tier]
            p=ac.user('owner')['profile']
            p['purchasedSkins']=list(dict.fromkeys([*ac.CAT['store'],*ac.CAT['case_items']]))
            with ac.DB:ac.write_profile('owner',p)
            for tier in ['legendary','joker','classic','royal']:
                for _ in range(2):
                    data=await post(0,'change',dict(op='case_admin_open',id=tier))
                    assert data['caseReward']['duplicate'] and data['caseReward']['id'] in p['purchasedSkins']
                    assert data['account']['profile']==p
            after=ac.user('owner')
            assert after['wallet']==before['wallet'] and ac.case_progress(p)==ac.case_progress(before['profile'])
            assert ac.DB.execute("SELECT COUNT(*) FROM karma_admin_audit WHERE skin LIKE 'case:%'").fetchone()[0]==12
            await post(0,'change',dict(op='case_admin_open',id='invalid'),400)
            print("PASS 4 owner chest tiers, 12 audited opens, repeat ownership, access control, no progress or wallet changes",flush=True)
    finally:await runner.cleanup()

if __name__=='__main__':
    full_games()
    asyncio.run(test_cases())
