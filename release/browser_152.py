"""Browser checks with a local browser and temporary SQLite. Run with PYTHONPATH=."""
import asyncio, os, tempfile
from pathlib import Path
from aiohttp import web
from playwright.async_api import async_playwright
from browser_support import chromium_path

scratch = tempfile.TemporaryDirectory()
os.environ.update(KARMA_STORAGE='sqlite', KARMA_REQUIRE_CLOUD='',KARMA_PUBLIC_URL='',
    KARMA_ALLOWED_ORIGINS='',KARMA_RANK_DB=str(Path(scratch.name)/'browser.db'))
import app as a

async def main():
    errors=[]
    runner=web.AppRunner(a.app)
    await runner.setup()
    site=web.TCPSite(runner,'127.0.0.1',0)
    await site.start()
    base='http://127.0.0.1:'+str(site._server.sockets[0].getsockname()[1])
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(executable_path=chromium_path(),args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
        async def open_page(name=None,width=402,height=874,url=base):
            ctx=await browser.new_context(viewport=dict(width=width,height=height),has_touch=True,is_mobile=True,reduced_motion="no-preference")
            if name:
                response=await ctx.request.post(base+'/api/accounts/register',data=dict(name=name,email=name+'@example.invalid',password='Karma142Test!'))
                assert response.ok
            p=await ctx.new_page()
            p.set_default_timeout(8000)
            p.on('pageerror',lambda e: errors.append(str(e)))
            p.on('console',lambda m: errors.append(m.text) if m.type=='error' else None)
            await p.goto(url)
            await p.wait_for_function('window.KarmaAccounts?.ready()')
            assert await p.evaluate("KarmaAccounts.active()") == bool(name)
            return p
        try:
            events=[]
            for width,height in [(375,812),(320,680),(430,932)]:
                p=await open_page('MenuQA'+str(width),width,height)
                p.on('request',lambda r: events.append(r.headers.get('x-karma-event')) if r.url.endswith('/api/quality') else None)
                p.on("response",lambda r: errors.append(r.url) if r.status==429 else None)
                ids=await p.locator('#menu button:visible:enabled[id]').evaluate_all('(nodes)=>nodes.map(n=>n.id)')
                assert len(ids)>=11
                for name in ids:
                    await p.goto(base)
                    await p.wait_for_function('window.KarmaAccounts?.ready()')
                    b=p.locator('#'+name)
                    before=await p.locator('body').inner_text()
                    await b.tap(timeout=3000)
                    await p.wait_for_timeout(240)
                    after=await p.locator('body').inner_text()
                    assert before!=after or await b.get_attribute('aria-expanded')=='true',name
                    wide=await p.evaluate("""()=>[...document.querySelectorAll('dialog[open],.screen.on,#modal.visible')].filter(n=>n.clientWidth&&n.scrollWidth>n.clientWidth+3).map(n=>[n.id,n.scrollWidth,n.clientWidth])""")
                    assert not wide,(name,wide)
                    print('PASS',width,name,flush=True)
                for dest,attr in [('shop','collection'),('profile','profile')]:
                    await p.goto(base)
                    await p.wait_for_function('window.KarmaAccounts?.ready()')
                    await p.tap('[data-destination='+dest+']')
                    sel='.collectionTabs' if dest=='shop' else '.profileTabs'
                    buttons=p.locator(sel+' [data-'+attr+'-tab]')
                    await buttons.first.wait_for()
                    tabs=await buttons.evaluate_all('(ns)=>ns.map(n=>n.getAttribute("data-'+attr+'-tab"))')
                    assert len(tabs)>=6,tabs
                    for tab in tabs:
                        item=p.locator(sel+' [data-'+attr+'-tab="'+tab+'"]')
                        await item.tap(timeout=3000)
                        await p.wait_for_timeout(90)
                        assert await item.evaluate('n=>n.classList.contains("current")'),(dest,tab)
                        assert await p.locator('#modalBody').evaluate('n=>n.scrollWidth<=n.clientWidth+3'),(width,tab)
                    print('PASS',width,dest,tabs,flush=True)
                    await p.tap('[data-destination=menu]')
                    await p.wait_for_selector('#modal.visible',state='hidden')
                if width!=430:await p.context.close()
            assert not errors,errors[:5]
            assert not events,events
            await p.evaluate("()=>{for(let i=0;i<3;i++)window.dispatchEvent(new Event('karma-move-wait'))}")
            await p.wait_for_timeout(200)
            assert events==['move_wait'],events
            print('PASS diagnostic event deduplication')
        finally:
            await browser.close()
            await runner.cleanup()
if __name__=='__main__':asyncio.run(main())
