"""Local integration tests with real HTTP, independent cookie jars and WebSockets."""
import asyncio, json, os, tempfile, time, sqlite3
from pathlib import Path
from aiohttp import web, ClientSession, CookieJar
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
import app as a
import accounts as ac
from test_karma import read_type

async def main():
    runner=web.AppRunner(a.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
    count=0
    def ok(cond,label):
        nonlocal count
        assert cond,label
        count+=1;print('PASS',label,flush=True)
    async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as one,ClientSession(cookie_jar=CookieJar(unsafe=True)) as two,ClientSession(cookie_jar=CookieJar(unsafe=True)) as guest:
        async def post(client,route,body={},status=200,**kw):
            async with client.post(url+'/api/accounts/'+route,json=body,**kw) as r:
                assert r.status==status,(route,r.status,await r.text());return await r.json() if r.content_type=='application/json' else None
        cred={'email':'test@example.invalid','password':'KarmaTestPass123!','name':'TestPlayer'}
        u=(await post(one,'register',cred))['account'];uid=u['id'];ok(u['wallet']=={'bank':25000,'credits':10},'Registration has one starting balance')
        cookie=next(iter(one.cookie_jar));ok(bool(cookie['httponly']) and cookie['samesite']=='Lax','HttpOnly and SameSite cookie')
        row=ac.DB.execute('SELECT password FROM karma_users WHERE id=?',(uid,)).fetchone()[0];ok(cred['password'] not in row and ':' in row,'Password stored as salted scrypt hash')
        await post(two,'register',cred,status=409);ok(True,'Duplicate registration rejected')
        await post(two,'login',{**cred,'password':'InvalidPass123!'},status=401);ok(True,'Wrong password rejected')
        u2=(await post(two,'login',cred))['account'];ok(u2['id']==uid,'Independent device logs into same account')
        ok((await post(guest,'me'))['account'] is None,'Guest cannot read private account')
        await post(guest,'change',{'op':'buy','id':'back-ruby'},status=401);ok(True,'Guest cannot spend account credits')
        await post(one,'change',{'op':'name','value':'<script>'},status=400);ok(True,'Invalid profile input rejected')
        await post(one,'change',{'op':'avatar','value':'A08'},status=400);ok(True,'Locked avatar cannot be selected')
        await post(one,'change',{'op':'wallet','bank':999999,'credits':999999},status=400);ok(True,'Client balance mutation rejected')
        await post(one,'change',{'op':'name','value':'NewPlayer'});await post(one,'change',{'op':'avatar','value':'A01'});ok((await post(two,'me'))['account']['profile']['name']=='NewPlayer','Nickname and avatar persist between devices')
        buy=(await post(one,'change',{'op':'buy','id':'back-ruby','price':0,'credits':99999}))['account'];ok(buy['wallet']['credits']==7 and buy['profile']['cosmetics']['back']=='ruby','Server uses catalog price, not client price')
        await post(two,'change',{'op':'buy','id':'back-ruby'},status=400);ok(True,'Duplicate cosmetic purchase blocked')
        await post(two,'change',{'op':'buy','id':'back-celestial'},status=400);ok((await post(two,'me'))['account']['wallet']['credits']==7,'Insufficient credit rejected atomically')
        await post(one,'change',{'op':'claim','id':'wins'},status=400);ok(True,'Unfinished quest cannot be claimed')
        await post(one,'change',{'op':'name','value':'Bad Origin'},status=403,headers={'Origin':'https://example.invalid'});ok(True,'Cross-origin mutation blocked')
        w=await one.ws_connect(url+'/ws');w2=await two.ws_connect(url+'/ws')
        await w.send_json({'op':'rank_info','accountKey':'z'*64,'accountRequired':True});r=await read_type(w,'rank_info');ok(r['authorized'],'Account rank bound to session')
        await w.send_json({'op':'solo','max':2,'stake':100,'refill':True,'equal':True,'credits':99999,'name':'Fake'});ses=await read_type(w,'session');state=await read_type(w,'state');room=a.ROOMS[ses['code']];ok(state['rules']['solo'] and state['players'][1]['bot'] and state['players'][0]['name']=='NewPlayer' and state['players'][0]['credits']==7 and state['accountState']['wallet']['bank']==24900,'Solo match uses server account, bot, and stake')
        await w2.send_json({'op':'solo','max':2,'stake':100});await read_type(w2,'error');ok(True,'Second device cannot open concurrent match')
        room['introUntil']=a.now()-1
        await w.send_json({'op':'peek','kind':'one','target':1});pr=await read_type(w,'peek_result');ok(pr['credits']==6 and (await post(two,'me'))['account']['wallet']['credits']==6,'Peek deducts actual account credits across devices')
        # Real bot turn using the same legal move engine.
        room['turn']=1;before_moves=room['moves'];a.bot_turn(room);ok(room['moves']==before_moves+1,'Bot makes an authoritative legal move')
        # Deterministic near-finish fixture; perform the actual winning card through websocket.
        p=room['players'][0];p['hand']=[{'id':'A♠','r':'A','s':'♠'}];p['up']=[None]*3;p['down']=[None]*3;room['deck']=[];room['pile']=[];room['turn']=0;a.clock(room)
        await w.send_json({'op':'move','kind':'play','zone':'hand','ids':['A♠'],'matchId':room['matchId'],'expectedMoves':room['moves']});done=await read_type(w,'state')
        while done['phase']!='finished':done=await read_type(w,'state')
        persisted=(await post(two,'me'))['account'];ok(done['accountXP']==70 and persisted['profile']['xp']==70 and persisted['wallet']['bank']==25100 and 'first' in persisted['profile']['unlocked'],'Winning move awards server XP, achievement and stake payout')
        ac.settle(room);ok((await post(two,'me'))['account']['wallet']['bank']==25100,'Duplicate settlement cannot pay twice')
        claimed=(await post(two,'change',{'op':'claim','id':'wins'}))['account'];ok(claimed['profile']['xp']==170,'Daily quest progress and XP stored server-side')
        await post(one,'change',{'op':'claim','id':'wins'},status=400);ok(True,'Quest reward cannot be claimed on another device twice')
        await w.send_json({'op':'leave'});await read_type(w,'left');await w.close();await w2.close()
        # Two distinct authenticated users play online, casual and ranked. Fixture forces end without lengthy game.
        u3=(await post(guest,'register',{'email':'second@example.invalid','password':'AnotherPass123!','name':'Rival'}))['account'];ok(u3['id']!=uid and u3['wallet']['credits']==10,'Independent account starts separate balance')
        wa=await one.ws_connect(url+'/ws');wb=await guest.ws_connect(url+'/ws')
        await wa.send_json({'op':'create','max':2,'timer':10,'refill':True,'equal':True});ss=await read_type(wa,'session');await read_type(wa,'state')
        await wb.send_json({'op':'join','code':ss['code']});await read_type(wb,'session');await read_type(wb,'state');await read_type(wa,'state')
        await wb.send_json({'op':'ready','value':True});await read_type(wa,'state');await read_type(wb,'state');await wa.send_json({'op':'start'});await read_type(wa,'state');await read_type(wb,'state')
        rm=a.ROOMS[ss['code']];rm['phase']='finished';rm['order']=[1,0];await a.broadcast(rm);aa=await read_type(wa,'state');bb=await read_type(wb,'state');ok(aa['accountState']['id']==uid and bb['accountState']['id']==u3['id'] and aa['accountXP']==50 and bb['accountXP']==70,'Casual online rewards belong only to each player')
        await wa.send_json({'op':'leave'});await read_type(wa,'left');await wb.send_json({'op':'leave'});await read_type(wb,'left')
        await wa.send_json({'op':'queue_join','size':2,'accountKey':'a'*64});await read_type(wa,'queue_status');await wb.send_json({'op':'queue_join','size':2,'accountKey':'a'*64});await read_type(wb,'queue_status');ma=await read_type(wa,'match_found');mb=await read_type(wb,'match_found');ok(ma['code']==mb['code'],'Ranked pairs stable distinct account IDs, not browser key')
        for ws in (wa,wb):await ws.send_json({'op':'join','code':ma['code']});await read_type(ws,'session');await read_type(ws,'state')
        rm=a.ROOMS[ma['code']];oldxp=(await post(one,'me'))['account']['profile']['xp'];rm['phase']='finished';rm['order']=[0,1];await a.broadcast(rm)
        await wa.send_json({'op':'rank_info','accountKey':'z'*64});ra=await read_type(wa,'rank_info');ok(ra['played']==1 and (await post(one,'me'))['account']['profile']['xp']==oldxp,'Ranked changes RP only, not casual XP')
        await wa.close();await wb.close()
        await post(one,'logout');ok((await post(one,'me'))['account'] is None and (await post(two,'me'))['account']['id']==uid,'Logout revokes only the current session')
        ok((await post(two,'me'))['providers']==[], 'Unconfigured social providers are not simulated')
        async with two.get(url+'/api/accounts/oauth/apple') as r:ok(r.status==503,'Unconfigured Apple OAuth refuses safely')
        # Persistent storage plus refund of unsettled match after restart.
        ac.stake_start(uid,'restart-fixture',100);before=ac.user(uid)['wallet']['bank'];ac.init(ac.DB);ok(ac.user(uid)['wallet']['bank']==before+100,'Unsettled stake refunded on restart')
        with sqlite3.connect(a.RANK_DB_PATH) as reopened:
            raw=reopened.execute('SELECT profile,bank,credits FROM karma_users WHERE id=?',(uid,)).fetchone();ok(json.loads(raw[0])['name']=='NewPlayer' and raw[1]==before+100 and raw[2]==6,'Account profile and wallet persisted to on-disk database')
    await runner.cleanup();print('ALL PASSED',count,flush=True)
if __name__=='__main__':asyncio.run(main())
