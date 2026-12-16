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

            p=await open_page('LagTest')
            await start(p)
            await p.wait_for_function("TrojkeOnline.getRoom()?.phase==='playing' && !document.getElementById('onlineClockWrap').hidden")
            r=a.ROOMS[await p.evaluate("TrojkeOnline.getRoom().code")]
            def cards(ranks,s='♣'):
                return [dict(r=x,s=s,id=x+s) for x in ranks]
            async def fixture(m,actor=None,n=3,rank='3'):
                if actor is None:actor=len(r['players'])-1
                r.update(deck=cards('89J','♦'),pile=cards('456789QKA'[:n]),turn=actor,moves=m,
                    endAt=a.now()+60,introUntil=0,lastCards=[],specialUntil=0)
                r['rules']['refill']=True
                r['players'][0]['hand']=cards('45K','♥')
                r['players'][-1]['hand']=cards(rank+'67','♠')
                await a.broadcast(r)
                await p.wait_for_function("n=>TrojkeOnline.getRoom().moves===n",arg=m)
                await p.wait_for_timeout(120)
            async def act(kind='play',id='3♠'):
                a.take_turn(r,r['turn'],dict(kind=kind,zone='hand',ids=[id]))
                a.special_clock(r)
                r['endAt']=a.now()+60
                await a.broadcast(r)
                await p.wait_for_function("n=>TrojkeOnline.getRoom().moves===n",arg=r['moves'])
            async def count(n):
                observed=await p.evaluate("""()=>[onlineHand.querySelectorAll('button').length,
                    onlineHandGrid.querySelectorAll('button').length,onlineHandLabel.textContent,onlineOpenHand.textContent]""")
                assert observed[:2]==[n,n] and all(str(n) in x for x in observed[2:]),observed
            for m,n in ((20,3),(24,9),(28,0)):
                await fixture(m,n=n)
                await act()
                await p.wait_for_selector('#onlinePile.specialShowing')
                await count(3)
                await p.wait_for_timeout(520)
                await a.broadcast(r)
                await count(3)
                await p.wait_for_selector('#onlinePile.specialShowing',state='detached')
                if n:
                    await count(3)
                    assert await p.locator('.karmaOnlineFlight').count()
                    await a.broadcast(r)
                    await p.wait_for_timeout(90)
                    await count(3)
                await p.wait_for_timeout(610)
                await count(3+n)
                assert not await p.locator('.karmaOnlineFlight').count()
                assert not await p.locator('#onlineHand [data-online-card="3♠"]').count()
                print('PASS three, pile',n,'repeat packets, hand, drawer and counters')
            await fixture(32,actor=0)
            await act('take')
            await count(3)
            await p.wait_for_timeout(550)
            await count(6)
            print('PASS voluntary pickup')
            await fixture(36,actor=0)
            await act(id='K♥')
            await count(2)
            await p.wait_for_timeout(750)
            await count(3)
            assert await p.locator('#onlineHand [data-online-card="J♦"]').count()==1
            print('PASS deck refill follows throw')
            await p.emulate_media(reduced_motion='reduce')
            await fixture(40)
            await act()
            await count(3)
            await p.wait_for_timeout(1810)
            await count(6)
            print('PASS reduced motion')

            assert not errors,errors[:5]
        except Exception:
            print("Browser errors", errors[:5])
            if not p.is_closed():await p.screenshot(path=str(Path(scratch.name)/'failure.png') if not os.getenv('QA_CAPTURE') else '../failure.png')
            raise
        finally:
            await browser.close()
            await runner.cleanup()

if __name__=='__main__':asyncio.run(main())
