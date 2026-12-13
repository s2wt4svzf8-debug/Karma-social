import asyncio, os, tempfile, time
from pathlib import Path
from aiohttp import web, ClientSession, CookieJar
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
import app as a, accounts as ac, social
from test_karma import read_type

async def main():
    runner=web.AppRunner(a.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
    count=0
    def ok(cond,label):
        nonlocal count
        assert cond,label
        count+=1;print('PASS',label,flush=True)
    async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as x,ClientSession(cookie_jar=CookieJar(unsafe=True)) as y,ClientSession(cookie_jar=CookieJar(unsafe=True)) as z,ClientSession(cookie_jar=CookieJar(unsafe=True)) as other:
        async def post(c,path,body,status=200,**kw):
            async with c.post(url+path,json=body,**kw) as r:
                assert r.status==status,(r.status,await r.text());return await r.json() if r.content_type=='application/json' else None
        async def socialop(c,op,status=200,**kw):return await post(c,'/api/social',dict(op=op,**kw),status)
        async def reg(c,n):return (await post(c,'/api/accounts/register',{'name':n,'email':n+'@example.invalid','password':'KarmaTestPass123!'}))['account']['id']
        i,j,k=await reg(x,'Edvinas'),await reg(y,'Draugas'),await reg(z,'Kitas')
        await socialop(other,'state',401);ok(True,'Guest denied')
        ok((await socialop(x,'state'))['gift']['claimed'] is False,'Notification gift pending')
        await post(x,'/api/rewards',{'op':'daily'});ok((await socialop(x,'state'))['gift']['claimed'] is True,'Notification gift claimed')
        result=(await socialop(x,'search',q='DRAUG'))['results'];ok(len(result)==1 and result[0]['id']==j and not {'email','wallet','online'} & result[0].keys(),'Search finds nickname, no private fields or nonfriend presence')
        ok((await socialop(x,'search',q='#'+j.upper()))['results'][0]['id']==j,'Exact KARMA ID search')
        await socialop(x,'request',400,id=i);ok(True,'Self friendship denied')
        await socialop(x,'request',id=j);await socialop(x,'request',400,id=j);ok(True,'Duplicate request denied')
        await socialop(x,'accept',400,id=j);ok(True,'Sender cannot accept own request')
        ok((await socialop(y,'state',visible=True))['incoming'][0]['id']==i,'Recipient sees pending request')
        await socialop(y,'accept',id=i);ok((await socialop(x,'state',visible=True))['friends'][0]['id']==j,'Mutual friendship accepted')
        ok((await socialop(y,'state',visible=True))['friends'][0]['online'],'Friend presence shared')
        social.PRESENCE[i]=time.monotonic()-70;ok(not (await socialop(y,'state'))['friends'][0]['online'],'Presence expires')
        await post(other,'/api/accounts/login',{'email':'Edvinas@example.invalid','password':'KarmaTestPass123!'})
        ok((await socialop(other,'state'))['friends'][0]['id']==j,'Friends persist across independent device login')
        with ac.DB:
            ac.DB.execute('INSERT INTO rank_players VALUES(?,?,?,?)',(ac.rank_id(i),130,5,3));ac.DB.execute('INSERT INTO rank_players VALUES(?,?,?,?)',(ac.rank_id(j),230,6,4))
        ok([p['id'] for p in (await socialop(x,'leaderboard'))['items']]==[j,i] and 'ranking' not in (await socialop(x,'state')),'Global leaderboard uses actual RP; friend ranking removed')
        await socialop(x,'invite',400,id=j,room='AAAAAA');ok(True,'Nonexistent room denied')
        wx=await x.ws_connect(url+'/ws');wy=await y.ws_connect(url+'/ws')
        await wx.send_json({'op':'create','max':2,'timer':10,'refill':True,'equal':True});ss=await read_type(wx,'session');await read_type(wx,'state');code=ss['code']
        await socialop(z,'invite',400,id=j,room=code);await socialop(y,'invite',400,id=i,room=code);ok(True,'Nonfriend or nonmember cannot send invite')
        await socialop(x,'invite',id=j,room=code);await socialop(x,'invite',400,id=j,room=code);ok(True,'Friend invite sent, duplicate blocked')
        inv=(await socialop(y,'state'))['invites'][0];await socialop(z,'join_invite',400,id=inv['id']);ok(True,'Invite cannot be used by another account')
        await socialop(y,'decline_invite',id=inv['id']);ok(not (await socialop(y,'state'))['invites'],'Declined invite removed')
        await socialop(x,'invite',id=j,room=code);inv=(await socialop(y,'state'))['invites'][0]
        with ac.DB:ac.DB.execute('UPDATE karma_invites SET expires=0 WHERE id=?',(inv['id'],))
        await socialop(y,'join_invite',400,id=inv['id']);ok(True,'Expired invite rejected')
        await socialop(x,'invite',id=j,room=code);inv=(await socialop(y,'state'))['invites'][0];join=await socialop(y,'join_invite',id=inv['id']);ok(join['room']==code,'Accepted invitation returns matching room')
        await wy.send_json({'op':'join','code':join['room']});await read_type(wy,'session');await read_type(wy,'state');await read_type(wx,'state');ok(len(a.ROOMS[code]['players'])==2,'Actual websocket join succeeds')
        await wx.send_json({'op':'reaction','reaction':'gg'});await read_type(wx,'error');ok(True,'Reactions denied in lobby')
        await wy.send_json({'op':'ready','value':True});await read_type(wx,'state');await read_type(wy,'state');await wx.send_json({'op':'start'});await read_type(wx,'state');await read_type(wy,'state')
        await wx.send_json({'op':'reaction','reaction':'<script>'});await read_type(wx,'error');ok(True,'Arbitrary reaction rejected')
        await wx.send_json({'op':'reaction','reaction':'gg'});p=await read_type(wx,'reaction');q=await read_type(wy,'reaction');ok(p==q and p['player']=='Edvinas','Reaction broadcasts to actual room clients')
        await wx.send_json({'op':'reaction','reaction':'wow'});await read_type(wx,'error');ok(True,'Reaction cooldown')
        rm=a.ROOMS[code]
        for rid in ('luck','move','thanks','think','fire'):
            rm['players'][0]['reactionAt']=0
            await wx.send_json({'op':'reaction','reaction':rid});p=await read_type(wx,'reaction');q=await read_type(wy,'reaction');ok(p==q and p['reaction']==rid,'New reaction reaches both clients: '+rid)
        rm['phase']='finished';rm['order']=[0,1];await a.broadcast(rm);await read_type(wx,'state');await read_type(wy,'state');old=rm['matchId']
        await wx.send_json({'op':'rematch','matchId':old});v=await read_type(wx,'state');await read_type(wy,'state');ok(v['phase']=='finished' and v['rematchVotes']==1 and v['rematchVoted'],'One rematch vote does not start game')
        await wy.send_json({'op':'rematch','matchId':old});v=await read_type(wx,'state');await read_type(wy,'state');ok(v['phase']=='playing' and v['matchId']!=old and v['rematchVotes']==0,'Unanimous rematch starts fresh game')
        await wx.send_json({'op':'rematch','matchId':old});await read_type(wx,'error');ok(True,'Stale rematch vote rejected')
        await socialop(y,'remove',id=i);ok(not (await socialop(x,'state'))['friends'],'Remove friendship on both accounts')
        await wx.close();await wy.close()
        await socialop(x,'request',id=k);await socialop(x,'remove',id=k);ok(not (await socialop(z,'state'))['incoming'],'Cancel outgoing request')
        async with x.get(url+'/social.js') as r:ok(r.status==200,'Social JS served by full server')
    await runner.cleanup();print('ALL PASSED',count)
if __name__=='__main__':asyncio.run(main())
