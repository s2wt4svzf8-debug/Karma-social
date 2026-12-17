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
            p=await open_page('PanelsQA',390,844)
            reads=[]
            p.on("request",lambda r: reads.append(1) if r.url.endswith('/api/social') else None)
            await p.wait_for_timeout(3300)
            reads.clear()
            await p.evaluate("""()=>{for(let i=0;i<15;i++){
                window.dispatchEvent(new Event('focus'));
                document.dispatchEvent(new Event('visibilitychange'));
            }}""")
            await p.wait_for_timeout(350)
            assert len(reads)==1,reads
            print('PASS focus burst, social requests',len(reads))
            for path,target in [
                (['#knLaunch','#knRead','#knUnread'],'#knList'),
                (['#kpLaunch'],'.kpRow'),
                (['[data-destination=shop]','[data-collection-tab=back]','[data-skin-preview]'],'#skinPreviewClose'),
                (['#settings','[data-kx-open=tutorial]'],'#kxDialog'),
                (['#friendsList'],'#karmaSocialDialog'),
                (['[data-destination=shop]','[data-collection-tab=gifts]','[data-kx-open=codes]'],'#kxDialog'),
                (['[data-destination=ranked]','#kcSeasonOpen'],'#kcContent'),
                (['[data-destination=play]'],'#quickClassic'),
                (['#karmaLanguageButton','[data-karma-language=en]'],'html[lang=en]'),
                (['#karmaLanguageButton','[data-karma-language=ru]'],'html[lang=ru]'),
                (['#karmaLanguageButton','[data-karma-language=lt]'],'html[lang=lt]')]:
                await p.goto(base)
                await p.wait_for_function('window.KarmaAccounts?.ready()')
                try:
                    for selector in path:
                        await p.locator(selector+':visible').first.tap(timeout=3000)
                    await p.locator(target).first.wait_for(timeout=3000)
                    if target=='.kpRow':assert await p.locator(target).count()==30
                    print('PASS',path,flush=True)
                except Exception as e:
                    errors.append((path,str(e)[:190]))
                    print('FAIL',errors[-1],flush=True)
            assert not errors,errors[:5]
        finally:
            await browser.close()
            await runner.cleanup()
if __name__=='__main__':asyncio.run(main())
