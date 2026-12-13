"""Real WebSocket checks of paid hand reveals during another player's turn."""
import asyncio
from test_karma import a, read_type
from aiohttp import web, ClientSession

async def main():
    runner=web.AppRunner(a.app); await runner.setup()
    site=web.TCPSite(runner,'127.0.0.1',0); await site.start()
    url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/ws'
    try:
        async with ClientSession() as session:
            h,b,c=[await session.ws_connect(url) for _ in range(3)]
            await h.send_json(dict(op='create',max=3,name='Host',credits=10,refill=True,equal=True,timer=30))
            code=(await read_type(h,'session'))['code'];await read_type(h,'state')
            for i,w in enumerate((b,c)):
                await w.send_json(dict(op='join',code=code,name=f'Guest{i}',credits=10));await read_type(w,'session');await read_type(w,'state')
                await w.send_json(dict(op='ready',value=True));await read_type(w,'state')
            await h.send_json(dict(op='start'))
            for w in (h,b,c):
                while (await read_type(w,'state'))['phase']!='playing': pass
            room=a.ROOMS[code];room['introUntil']=a.now()-1;deadline=room['endAt'];assert room['turn']==0
            await b.send_json(dict(op='peek',kind='one',target=0));r=await read_type(b,'peek_result')
            assert r['cost']==1 and r['credits']==9 and r['targets'][0]['hand']==room['players'][0]['hand']
            v=await read_type(b,'state');assert 'hand' not in v['players'][0] and room['turn']==0 and room['endAt']==deadline
            print('PASS Online one opponent during opponent turn; private result, exact debit, clock unchanged')
            await b.send_json(dict(op='peek',kind='all'));r=await read_type(b,'peek_result');assert r['credits']==6 and r['cost']==3 and len(r['targets'])==2
            print('PASS Online all opponents during opponent turn')
            room['players'][0]['hand']=[]
            await b.send_json(dict(op='peek',kind='one',target=0));r=await read_type(b,'peek_result');assert r['cost']==0 and r['credits']==6 and not r['targets']
            print('PASS Online empty hand no debit')
            room['rules']['ranked']=True
            await b.send_json(dict(op='peek',kind='one',target=2));r=await read_type(b,'error');assert 'RANKED' in r['message'] and room['players'][1]['credits']==6
            room['rules']['ranked']=False
            print('PASS Ranked restriction remains')
            for w in (h,b,c):await w.close()
    finally:await runner.cleanup()
if __name__=='__main__':asyncio.run(main())
