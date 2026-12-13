"""Collection regression: actual authenticated HTTP, legacy purchases, title and daily offer authorization."""
import asyncio, os, tempfile, time
from pathlib import Path
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
from aiohttp import web, ClientSession, CookieJar
import app, accounts as ac, competitive

async def main():
    runner=web.AppRunner(app.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
    count=0
    def ok(cond,label):
        nonlocal count
        assert cond,label
        count+=1;print('PASS',label,flush=True)
    async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as c, ClientSession(cookie_jar=CookieJar(unsafe=True)) as other:
        async def req(client,route,body={},status=200):
            async with client.post(url+'/api/accounts/'+route,json=body) as r:
                assert r.status==status,(route,r.status,await r.text());return await r.json()
        async def change(body,status=200,client=c):return await req(client,'change',body,status)
        creds={'email':'collection@example.invalid','password':'KarmaTestPass123!','name':'Collector'}
        p=(await req(c,'register',creds))['account'];uid=p['id'];ok(p['wallet']=={'bank':25000,'credits':10},'Unchanged starting balance')
        await req(other,'login',creds)
        await change({'op':'equip','type':'title','value':'legend'},400);ok(True,'Locked title rejected')
        await change({'op':'equip','type':'frame','value':'filigree'},400);ok(True,'Unowned frame rejected')
        await change({'op':'buy','id':'back-solaris','price':0},400);ok((await req(c,'me'))['account']['wallet']['bank']==25000,'Insufficient bank cannot be overridden')
        p=(await change({'op':'buy','id':'back-tide','price':1,'currency':'credits'}))['account'];ok(p['wallet']=={'bank':20000,'credits':10} and p['profile']['cosmetics']['back']=='tide','Authoritative bank price, auto-equip')
        await change({'op':'buy','id':'back-tide'},400);ok((await req(other,'me'))['account']['wallet']['bank']==20000,'Duplicate purchase rejected across devices')
        p=(await change({'op':'buy','id':'back-ruby'}))['account'];ok(p['wallet']=={'bank':20000,'credits':7},'Reduced credit price, authoritative debit')
        day=ac.offer_day();ids=ac.offer_ids(day);ok(len(set(ids))==2 and ids!=ac.offer_ids(day+1),'Two rotating offers')
        offer=ids[0];not_offer=next(i for i in ac.CAT['offer_ids'] if i not in ids and i!='back-tide');
        await change({'op':'buy','id':not_offer,'offerDay':day},400);ok(True,'Non-offer discount refused')
        await change({'op':'buy','id':not_offer,'offerDay':day-1},400);ok(True,'Expired offer refused')
        await change({'op':'buy','id':not_offer,'offerDay':str(day)},400);ok(True,'Invalid quote type refused')
        ac.DB.execute('UPDATE karma_users SET bank=200000 WHERE id=?',(uid,));ac.DB.commit()
        offer=next((i for i in ids if i!='back-tide'),ids[1]);item=ac.CAT['store'][offer]
        p=(await change({'op':'buy','id':offer,'offerDay':day}))['account'];ok(p['wallet']['bank']==200000-item['price']*7//10,'30 percent exact discounted debit')
        p=(await change({'op':'buy','id':'frame-filigree'}))['account'] if offer!='frame-filigree' else p
        p=(await change({'op':'equip','type':'frame','value':'filigree'}))['account'];ok(p['profile']['cosmetics']['frame']=='filigree','Purchased frame equips')
        # Simulate old profile and earned achievements from a completed match; no client profile mutation.
        prof=p['profile'];prof['cosmetics'].pop('title',None);prof['stats']['wins']=1;ac.achievements(prof)
        with ac.DB:ac.write_profile(uid,prof)
        p=(await change({'op':'equip','type':'title','value':'joker'}))['account'];ok(p['profile']['cosmetics']['title']=='joker','Achievement title equips on migrated profile')
        ok(competitive.public_profile(uid)['title']=='THE JOKER' and competitive.public_profile(uid)['frame']=='filigree','Public cosmetic profile')
        p=(await req(other,'me'))['account'];ok(p['profile']['cosmetics']['title']=='joker' and 'frame-filigree' in p['profile']['purchasedSkins'],'Saved title and collection on second device')
        await change({'op':'equip','type':'title','value':'none'});ok(competitive.public_profile(uid)['title']=='','Title removable')
        await change({'op':'equip','type':'title','value':'bogus'},400);ok(True,'Unknown title rejected')
    await runner.cleanup();print('ALL PASSED',count)
if __name__=='__main__':asyncio.run(main())
