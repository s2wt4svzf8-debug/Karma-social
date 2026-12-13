"""Deterministic integration tests for the KARMA online game. Run: python test_karma.py"""
import asyncio, importlib.util, os, tempfile, secrets, time, json
from pathlib import Path
from aiohttp import web, ClientSession

os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'rank.sqlite3')
spec=importlib.util.spec_from_file_location('karma_app',Path(__file__).with_name('app.py'))
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)

def key():return secrets.token_hex(32)
async def read_type(ws,kind,timeout=3):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        msg=await ws.receive(timeout=deadline-time.monotonic())
        if msg.type.name!='TEXT':raise AssertionError(f'Unexpected WS {msg.type} {msg.data}')
        d=json.loads(msg.data)
        if d['type']==kind:return d
    raise AssertionError(f'Missing {kind}')

async def all_state(ws):return await read_type(ws,'state')

async def main():
    runner=web.AppRunner(a.app);await runner.setup()
    site=web.TCPSite(runner,'127.0.0.1',0);await site.start()
    port=site._server.sockets[0].getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    counts={'passed':0,'failed':0}
    def ok(x,label):
        assert x,label
        counts['passed']+=1
        print('PASS',label)
    async with ClientSession() as session:
        h=await (await session.get(url+'/health')).json()
        ok(h['ok'] and h['version']==a.VERSION and h['ranked'],'Health + SQLite')
        if a.PUBLIC.is_dir():
            home=await (await session.get(url+'/')).text()
            css=await (await session.get(url+'/gesture.css')).text()
            js=await (await session.get(url+'/karma-config.js')).text()
            denied=await session.get(url+'/app.py')
            ok(a.VERSION in home and 'karmaDragGhost' in css and 'location.origin' in js and denied.status==404,'Bundled matching web UI, same-origin configuration and no server-source exposure')
        ws=await session.ws_connect(url+'/ws')
        await ws.send_json({'op':'create','ranked':True,'name':'Cheat','accountKey':key()})
        error=await read_type(ws,'error')
        ok('RANKED' in error['message'] and not a.ROOMS,'Ranked room creation bypass blocked')
        for bad in ('oops', True, -1, None):
            await ws.send_json({'op':'create','max':2,'credits':bad})
            await read_type(ws,'error')
            assert not a.ROOMS,'Malformed credit value left a ghost room'
        ok(not a.ROOMS,'Malformed credit inputs leave no ghost rooms')
        ak=key();bk=key()
        await ws.send_json({'op':'queue_join','accountKey':ak,'size':2})
        await read_type(ws,'queue_status')
        await ws.send_json({'op':'queue_join','accountKey':bk,'size':2})
        error=await read_type(ws,'error')
        ok(len(a.RANK_QUEUE)==1 and 'Jau ieškai' in error['message'],'One socket cannot queue multiple accounts')
        await ws.send_json({'op':'create','max':2})
        error=await read_type(ws,'error')
        ok('paiešką' in error['message'],'Queue socket cannot create casual room')
        await ws.send_json({'op':'queue_cancel'})
        await read_type(ws,'queue_status')
        ok(not a.RANK_QUEUE,'Queue cancellation removes socket')
        await ws.close()

        # Public lobby privacy / easy join / no accidental ranked.
        wa,wb=await asyncio.gather(session.ws_connect(url+'/ws'),session.ws_connect(url+'/ws'))
        await wa.send_json({'op':'create','public':True,'name':'HOST','max':2,'timer':10,'equal':True,'refill':True})
        sid=await read_type(wa,'session');lobby=await all_state(wa)
        ok(not lobby['rules']['ranked'] and lobby['phase']=='lobby','Casual room created')
        await wb.send_json({'op':'rooms_list'})
        lst=await read_type(wb,'rooms_list')
        ok(any(r['code']==sid['code'] for r in lst['rooms']),'Public room listed')
        await wb.send_json({'op':'join','code':sid['code'],'name':'GUEST'})
        await read_type(wb,'session');guest=await all_state(wb)
        ok(guest['players'][0]['handCount']==0,'Join lobby, no cards dealt early')
        await wa.send_json({'op':'start'})
        err=await read_type(wa,'error')
        ok('pasiruošusių' in err['message'],'Host cannot start before guest ready')
        await wb.send_json({'op':'ready','value':True})
        await all_state(wb);await all_state(wa)
        await wa.send_json({'op':'start'})
        state=await all_state(wa)
        ok(state['phase']=='playing' and state['deckCount']==34,'Casual game deals a 52-card deck')
        # Even a fast client must wait for the other players' opening deal.
        await wa.send_json(dict(op='move',kind='play',zone='hand',ids=[state['players'][0]['hand'][0]['id']],expectedMoves=0,matchId=state['matchId']))
        err=await read_type(wa,'error')
        ok('dalinamos' in err['message'] and not a.ROOMS[sid['code']]['moves'],'First turn locked on server while dealing')
        a.ROOMS[sid['code']]['introUntil']=a.now()-1
        if state['pile']==[]:
            await wa.send_json({'op':'move','kind':'take'})
            err=await read_type(wa,'error')
            ok('tuščia' in err['message'],'Taking empty pile is rejected')
        other=await all_state(wb)
        # Only own private hand is visible.
        ok('hand' not in state['players'][1] and 'hand' not in other['players'][0], 'Hidden hands stay private')
        ok(state['version']==a.VERSION and other['version']==a.VERSION and lst['version']==a.VERSION,'Version advertised consistently')
        card=state['players'][0]['hand'][0]
        action={'op':'move','kind':'play','zone':'hand','ids':[card['id']],'expectedMoves':state['moves'],'matchId':state['matchId']}
        await wa.send_json(action)
        changed_a=await all_state(wa);changed_b=await all_state(wb)
        ok(changed_a['moves']==changed_b['moves']==1 and changed_a['pile']==changed_b['pile'] and changed_a['turn']==changed_b['turn'],'Two real WebSocket clients receive identical authoritative move')
        await wa.send_json(action);await read_type(wa,'error')
        ok(a.ROOMS[sid['code']]['moves']==1,'Duplicate gesture request cannot repeat a move')
        await wa.close();await wb.close()

        for seats in (2,3,4):
            wss=[await session.ws_connect(url+'/ws') for _ in range(seats)]
            accounts=[key() for _ in range(seats)]
            for i,w in enumerate(wss):
                await w.send_json({'op':'queue_join','accountKey':accounts[i],'size':seats,'name':f'P{i}'})
            found=[await read_type(w,'match_found') for w in wss]
            code=found[0]['code']
            ok(all(m['code']==code for m in found) and a.ROOMS[code]['rules']['ranked'],f'{seats} players automatically matched')
            outsider=await session.ws_connect(url+'/ws')
            await outsider.send_json({'op':'join','code':code,'accountKey':accounts[0]})
            err=await read_type(outsider,'error')
            ok('pakviestas' in err['message'],f'{seats} player private ranked invite cannot be spoofed')
            await outsider.close()
            sessions=[]
            for i,w in enumerate(wss):
                await w.send_json({'op':'join','code':code,'accountKey':accounts[i]})
                sessions.append(await read_type(w,'session'))
            for w in wss:
                d=await read_type(w,'state')
                while d['phase']=='lobby':d=await read_type(w,'state')
                ok(d['phase']=='playing' and d['deckCount']==52-seats*9,f'{seats} player ranked game starts automatically')
            game=a.ROOMS[code]
            if seats==2:
                # Network drop then token-based reconnect must work even though
                # original matchmaking invitation was bound to the old socket.
                first_hand=[c['id'] for c in game['players'][0]['hand']]
                await wss[0].close()
                recovered=await session.ws_connect(url+'/ws')
                await recovered.send_json({'op':'join','code':code,'accountKey':accounts[0],'token':sessions[0]['token']})
                await read_type(recovered,'session')
                view=await read_type(recovered,'state')
                ok([c['id'] for c in view['players'][0]['hand']]==first_hand,'Token reconnect restores own cards in ranked match')
                wss[0]=recovered
            # one full match result, with single-write guarantee
            game['order']=list(range(seats));game['phase']='finished'
            await a.broadcast(game)
            ok(game['rankedSettled'] and len(game['ratingResults'])==seats,f'{seats} player rating settlement')
            before=[a.rating_data(account)['played'] for account in accounts]
            await a.broadcast(game)
            after=[a.rating_data(account)['played'] for account in accounts]
            ok(before==after==[1]*seats,f'{seats} player rating settlement is idempotent')
            for w in wss:await w.close()
        # Expired lobby: no ghost rooms/no RP payout.
        a.MATCH_JOIN_TIMEOUT=0.05
        ws1,ws2=await asyncio.gather(session.ws_connect(url+'/ws'),session.ws_connect(url+'/ws'))
        await ws1.send_json({'op':'queue_join','accountKey':key(),'size':2})
        await ws2.send_json({'op':'queue_join','accountKey':key(),'size':2})
        found=await read_type(ws1,'match_found')
        await read_type(ws2,'match_found')
        await read_type(ws1,'match_cancelled',timeout=3)
        ok(found['code'] not in a.ROOMS,'Unjoined ranked lobby expires without RP')
        await ws1.close();await ws2.close()
        # A live lobby reconnect must not be deleted by the old socket's finally handler.
        original=await session.ws_connect(url+'/ws')
        await original.send_json({'op':'create','max':2,'credits':10})
        initial=await read_type(original,'session');await all_state(original)
        fresh=await session.ws_connect(url+'/ws')
        await fresh.send_json({'op':'join','code':initial['code'],'token':initial['token']})
        await read_type(fresh,'session');recovered=await all_state(fresh)
        ok(len(recovered['players'])==1 and recovered['players'][0]['host'],'Live lobby reconnect retains host seat')
        await fresh.send_json({'op':'leave'});await read_type(fresh,'left')
        await fresh.close();await original.close()
        # Rule integrity: cards unique across physical zones, even after moves.
        game={'code':'TST','rules':{'max':3,'timer':10,'refill':True,'equal':True,'ranked':False},'players':[
            {'name':f'B{i}','out':False,'ready':True,'ws':None,'host':i==0,'hand':[],'up':[],'down':[]} for i in range(3)]}
        a.deal(game);a.clock(game)
        def audit_cards():
            cards=game['deck']+game['pile']+game['burned']
            for p in game['players']:cards+=p['hand']+list(filter(None,p['up']))+list(filter(None,p['down']))
            return len(cards)==52 and len(set(c['id'] for c in cards))==52
        ok(audit_cards(),'52-card conservation after dealing')
        for iteration in range(450):
            if game['phase']!='playing':break
            i=game['turn'];p=game['players'][i]
            if p['hand']:
                legal=next((c for c in p['hand'] if a.valid(game,c)),None)
                action={'kind':'play','zone':'hand','ids':[legal['id']]} if legal else {'kind':'take'} if game['pile'] else None
            else:
                zone='up' if any(p['up']) else 'down';card=next(((j,c) for j,c in enumerate(p[zone]) if c),None)
                action={'kind':'play','zone':zone,'index':card[0]} if card else None
            if action:a.take_turn(game,i,action)
            else:a.timer_expire(game)
            assert audit_cards(),f'Cards duplicate/lost after move {iteration}'
        ok(audit_cards() and game['moves']>=10,'Card conservation across full simulated gameplay')
        # Special card rules + disconnect forfeits. These use tiny controlled game states.
        def card(r,s='♠'):return {'id':r+s,'r':r,'s':s}
        def fixture(hands,pile):
            r={'code':'RULE','phase':'playing','rules':{'max':3,'timer':10,'refill':True,'equal':True,'ranked':False},'deck':[],
               'pile':pile,'burned':[],'players':[], 'order':[],'forfeits':[], 'turn':0,'moves':0,'lastCards':[],'last':'','endAt':0}
            for i,h in enumerate(hands):
                r['players'].append({'name':f'T{i}','hand':h,'up':[card('A','♥'),None,None], 'down':[None,None,None], 'out':False})
            return r
        t=fixture([[card('3')],[card('7')],[card('5')]], [card('9')])
        a.take_turn(t,0,{'kind':'play','zone':'hand','ids':['3♠']})
        ok(t['turn']==2 and len(t['players'][1]['hand'])==2 and not t['pile'] and len(t['burned'])==1,'Three skips next player, transfers prior pile')
        t=fixture([[card('10')],[card('7')],[card('5')]], [card('9')])
        a.take_turn(t,0,{'kind':'play','zone':'hand','ids':['10♠']})
        ok(not t['pile'] and len(t['burned'])==2,'Ten burns entire pile')
        t=fixture([[card('K')],[card('7')],[card('5')]], [card('K','♥'),card('K','♦'),card('K','♣')])
        a.take_turn(t,0,{'kind':'play','zone':'hand','ids':['K♠']})
        ok(not t['pile'] and len(t['burned'])==4,'Fourth matching rank burns whole pile')
        t=fixture([[card('K')],[card('7')],[card('5')]], [card('9')])
        try:a.take_turn(t,0,{'kind':'play','zone':'hand','ids':['K♠','K♠']})
        except ValueError:pass
        else:raise AssertionError('Duplicated card ID accepted')
        ok(len(t['players'][0]['hand'])==1,'Invalid move leaves game state unchanged')
        import copy
        t['lastCards']=[card('9')];before=copy.deepcopy(t)
        for action in ({'kind':'play','zone':'hand','ids':['missing']},{'kind':'play','zone':'hand','ids':[{}]},{'kind':'play','zone':'up','index':True},{'kind':'unknown'}):
            try:a.take_turn(t,0,action)
            except ValueError:pass
            else:raise AssertionError('Malformed move accepted')
            assert t==before,'Rejected move changed game state'
        ok(t==before,'Rejected moves preserve all state including last cards')
        t=fixture([[card('K')],[card('7')],[card('5')]], [])
        a.forfeit_player(t,0)
        a.forfeit_player(t,1)
        ok(t['phase']=='finished' and t['order']==[2,1,0], 'Early forfeits take losing placements in correct order')
        t=fixture([[card('K')],[card('7')],[card('5')]],[]);t['matchId']='current';before=copy.deepcopy(t)
        for extra in ({'expectedMoves':1},{'expectedMoves':True},{'matchId':'previous'}):
            try:a.take_turn(t,0,{'kind':'play','zone':'hand','ids':['K♠'],**extra})
            except ValueError:pass
            else:raise AssertionError('Stale move accepted')
            assert t==before
        ok(t==before,'Stale sequence and previous match ID rejected without mutation')
        print('ALL PASSED',counts['passed'])
    await runner.cleanup()

if __name__=='__main__':asyncio.run(main())
