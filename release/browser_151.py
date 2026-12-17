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
            async def start(p):
                for selector in ('#quick','#quickClassic','#quickFree'):
                    await p.click(selector)

            for name in ['DealTest',None]:
                p=await open_page(name)
                await p.emulate_media(color_scheme='dark')
                await start(p)
                await p.wait_for_selector('.karmaDealCard',state='attached')
                proof=await p.evaluate("""()=>{
                  const nodes=[...document.querySelectorAll('.karmaDealCard')];
                  const faces=nodes.filter(n=>!n.classList.contains('back'));
                  const first=faces[0], a=first.getAnimations()[0];
                  const time=a.effect.getTiming().delay+290;
                  for(const motion of document.getAnimations()){
                    if(motion.effect.target?.matches('.karmaDealCard,.playing')){
                      motion.pause();motion.currentTime=time;
                    }
                  }
                  return [nodes.length,faces.length,faces.every(n=>n.querySelector('.corner')&&getComputedStyle(n).backgroundColor==='rgb(247, 245, 238)'),nodes.filter(n=>n.classList.contains('back')).every(n=>!n.textContent),getComputedStyle(first).opacity];
                }""")
                print(name,proof,flush=True)
                assert proof==[27,12,True,True,'1']
                await p.screenshot(path='../'+('online' if name else 'guest')+'.png')
                await p.evaluate("document.getAnimations().forEach(a=>{if(a.playState==='paused')a.play()})")
                await p.wait_for_selector('.karmaDealLayer',state='detached')
                await p.wait_for_timeout(200)
                await p.screenshot(path='../'+('online' if name else 'guest')+'end.png')
                assert await p.evaluate("""()=>[...document.querySelectorAll('.screen.on .playing:not(.back):not(.blank)')].filter(n=>n.offsetWidth).every(n=>{
                 const s=getComputedStyle(n);return s.backgroundColor==='rgb(247, 245, 238)'&&s.visibility==='visible'&&s.color===(n.classList.contains('red')?'rgb(211, 50, 80)':'rgb(26, 39, 49)')})""")
                await p.context.close()
            assert not errors,errors[:3]
        finally:
            await browser.close()
            await runner.cleanup()
if __name__=='__main__':asyncio.run(main())
