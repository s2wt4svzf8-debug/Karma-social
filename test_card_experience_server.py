import os,tempfile,asyncio
from pathlib import Path
os.environ['KARMA_RANK_DB']=str(Path(tempfile.mkdtemp())/'test.sqlite3')
import app as a
from aiohttp import web,ClientSession
async def main():
 runner=web.AppRunner(a.app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();url=f'http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}'
 try:
  async with ClientSession() as c:
   for file in ('card-experience.js','card-experience.css'):
    async with c.get(f'{url}/{file}?v=1.1.0-rc2') as res:
     assert res.status==200 and len(await res.read())>100;print('PASS Served',file)
   r={'phase':'playing','players':[{'bot':False}],'turn':0,'rules':{'timer':10},'moves':0};a.opening_clock(r);assert abs(r['endAt']-r['introUntil']-10)<.02;print('PASS Opening grace preserves all 10 seconds')
   assert 3.6<r['introUntil']-a.now()<=3.8;print('PASS Shared opening window')
   r['moves']=1;a.clock(r);assert 9.9<r['endAt']-a.now()<=10;print('PASS Subsequent turns unchanged')
 finally:await runner.cleanup()
asyncio.run(main());print('ALL PASSED 5')
