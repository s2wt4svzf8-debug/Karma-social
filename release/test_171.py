"""Loopback HTTP on disposable SQLite. Test compressed transfer and actual SQL calls."""
import os, asyncio, gzip
from pathlib import Path
os.environ['KARMA_MAIL_ENABLED']='0'
from test_170 import app, ac, player, web, ClientSession

async def main():
    runner=web.AppRunner(app.app)
    await runner.setup()
    try:
        site=web.TCPSite(runner,'127.0.0.1',0)
        await site.start()
        url='http://127.0.0.1:'+str(site._server.sockets[0].getsockname()[1])
        uid,auth=player()
        with ac.DB:ac.DB.execute('INSERT INTO karma_owner VALUES(1,?)',(uid,))
        async with ClientSession(auto_decompress=False) as c:
            raw=wire=0
            for name in ['index.html','game.js','accounts.css','online.js','accounts.js']:
                file=Path('public')/name
                path='/' if name=='index.html' else '/'+name+'?v='+app.VERSION
                async with c.get(url+path,headers={'Accept-Encoding':'gzip'}) as r:
                    content=await r.read()
                    assert r.status==200 and r.headers.get('Content-Encoding')=='gzip',(path,r.status,r.headers)
                    assert 'Accept-Encoding' in r.headers.get('Vary','')
                    assert gzip.decompress(content)==file.read_bytes()
                    assert ('immutable' in r.headers.get('Cache-Control',''))==(path!='/')
                    raw+=file.stat().st_size
                    wire+=len(content)
            assert wire<raw*.5
            print('PASS 5 compressed HTTP assets',raw,'->',wire,'bytes')
            for name in ['sw.js','game.js','online.js?v=old']:
                async with c.get(url+'/'+name,headers={'Accept-Encoding':'identity'}) as r:
                    assert r.status==200 and 'immutable' not in r.headers.get('Cache-Control','')
                    assert await r.read()==(Path('public')/name.split('?')[0]).read_bytes()
            async def post(path,status=200,**body):
                sql=[]
                ac.DB.set_trace_callback(sql.append)
                try:
                    async with c.post(url+'/api/'+path,headers=auth,json=body) as r:
                        assert r.status==status,(path,r.status,await r.text())
                        return await r.json(),len([s for s in sql if s.strip().upper().startswith('SELECT')])
                finally:ac.DB.set_trace_callback(None)
            me,n=await post('accounts/me')
            assert n==1 and me['admin'] and me['account']==ac.user(uid),n
            data,n=await post('rewards',op='state',compact=True)
            assert n==2 and set(data)=={'state'} and data['state']['counts']==dict(bank=0,credits=0,double=0),n
            data,_=await post('accounts/codes',op='state',compact=True,accountId=uid)
            assert set(data)=={'state'}
            await post('accounts/codes',401,op='state',accountId='other')
            with ac.DB:ac.DB.execute('UPDATE karma_sessions SET expires=0 WHERE user_id=?',(uid,))
            me,_=await post('accounts/me')
            assert not me.get('account') and not me.get('admin') and not me.get('privateActions')
            await post('rewards',401,op='state')
            print('PASS owner, compact reads, 1 account SELECT, 2 reward SELECTs, expiry')
    finally:await runner.cleanup()
if __name__=='__main__':asyncio.run(main())
