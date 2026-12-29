"""Exercise the actual page renderer and entitlement gate, without contacting any ad network."""
import ast, gzip, os, sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from aiohttp import web
import asyncio

public=Path("public")
src=Path("app.py").read_text()
tree=ast.parse(src)
tree.body=[node for node in tree.body if getattr(node,'name','') in {'karma_display_eligible','public_information'}]
accounts=SimpleNamespace(COOKIE="session",identity=lambda req: req.cookies['session'])
accounts.DB=SimpleNamespace(execute=lambda sql,params: SimpleNamespace(fetchone=lambda: ('{"premium":'+('true' if params[0]=='premium' else 'false')+'}',)))
ctx=dict(accounts=accounts,web=web,PUBLIC=public,os=os)
exec(compile(tree,'routes','exec'),ctx)
async def verify():
    for name in ('rules','about','privacy','terms','support','privacy-settings'):
        for session in (None,'regular','premium','error'):
            host='karma-online.onrender.com'
            req=SimpleNamespace(match_info={'name':name},host=host,cookies={'session':session} if session else {})
            with patch.dict(sys.modules,karma_pass=SimpleNamespace(state=lambda p:p)),patch.dict(os.environ,KARMA_DISABLE_DISPLAY_ADS="0"):
                with patch.object(accounts,'identity',side_effect=RuntimeError() if session=='error' else None,return_value=session):
                    res=await ctx['public_information'](req)
                path=Path(res._path)
                data=path.read_text()
                live=name in ('rules','about') and session in (None,'regular')
                assert data.count('data-ad-slot="8798953199"')==int(live)
                assert data.count('pagead2.googlesyndication.com')==int(live)
                assert data.count('.push({})')==int(live)
                if name in ('rules','about'):
                    assert 'no-store' in res.headers['Cache-Control']
                if live:
                    assert data.index('data-ad-slot')>data.index('<article')
                    assert 'data-adbreak-test' not in data and 'data-adtest' not in data
                if path.with_suffix('.html.gz').exists():
                    assert gzip.decompress(path.with_suffix('.html.gz').read_bytes())==data.encode()
                req.host='preview.invalid'
                assert not ctx['karma_display_eligible'](req)
                req.host=host
                os.environ["KARMA_DISABLE_DISPLAY_ADS"]="1"
                assert not ctx['karma_display_eligible'](req)
asyncio.run(verify())
assert 'adsbygoogle.js' not in (public/'index.html').read_text()
assert 'pub-4055430116277748' in (public/'ads.txt').read_text()
assert '1.8.0' in src
print('KARMA 1.8.0: 24 page/session combinations, host, kill switch and gzip checks passed')
