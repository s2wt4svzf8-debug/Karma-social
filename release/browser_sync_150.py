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
            async def monitor():
                await p.evaluate("""()=>{
                    window.overlap=[];
                    new MutationObserver(()=>{
                        if(!privateReveal.classList.contains('visible')) return;
                        if(document.querySelector('.karmaOnlineFlight,.motionCard,#onlineHand button,#onlineHandGrid button,#hand button,#handGrid button'))
                            overlap.push('early arrival or animation');
                    }).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['class']});
                }""")
            await monitor()
            for m,slot,count in [(20,0,3),(30,1,9),(40,2,1)]:
                r.update(deck=[],pile=cards('56789JQKA'[-count:]),turn=0,moves=m,
                    endAt=a.now()+60,introUntil=0,lastCards=[],specialUntil=0)
                r['players'][0].update(hand=[],up=[None]*3,down=cards('456','♥'))
                await a.broadcast(r)
                await p.wait_for_function('m=>TrojkeOnline.getRoom().moves===m',arg=m)
                await p.tap(f'#onlineOwnTable [data-slot="{slot}"]')
                await p.wait_for_selector('#privateReveal.visible')
                assert str(slot+4)+'♥' in await p.inner_text('#privateRevealCard')
                assert r['endAt']>=r['specialUntil']+.85
                assert not a.public_view(r,1)['players'][0].get('hand')
                assert str(slot+4)+'♥' not in r['last']
                await a.broadcast(r)
                await p.wait_for_timeout(1100)
                assert await p.is_visible('#privateReveal')
                assert 'A♣' in await p.inner_text('#onlinePile')
                await p.wait_for_selector('#privateReveal',state='hidden')
                assert await p.locator('.karmaOnlineFlight').count()
                assert not await p.locator('#onlineHand button').count()
                await p.wait_for_function('n=>onlineHand.querySelectorAll("button").length===n',arg=count+1)
                assert await p.locator('#onlineHandGrid button').count()==count+1
                assert not await p.evaluate("overlap")
                print("PASS online slot",slot,"private reveal, duplicate state, pickup then hand",count+1)
            # Lose a pickup request. Recovery must synchronize without replaying it.
            r.update(deck=[],pile=cards('78'),turn=0,moves=55,endAt=a.now()+60,introUntil=0,lastCards=[],specialUntil=0)
            r['players'][0].update(hand=cards('45','♥'))
            await a.broadcast(r)
            await p.wait_for_function("TrojkeOnline.getRoom().moves===55")
            await p.evaluate("""()=>{
                const ws=window.original=TrojkeOnline.getSocket(), orig=ws.send.bind(ws);
                window.sentMoves=0;window.restore=()=>ws.send=orig;
                ws.send=data=>{if(JSON.parse(data).op==="move")sentMoves++;else {if(JSON.parse(data).op==="sync_state")window.synced=true;orig(data)}};
            }""")
            await p.tap('#onlinePickupBtn')
            await p.wait_for_function("window.synced && TrojkeOnline.getSocket()===original && TrojkeOnline.getRoom()?.moves===55 && !onlinePickupBtn.disabled",timeout=17000)
            assert await p.evaluate("sentMoves===1") and r['moves']==55
            print("PASS lost pickup request, automatic sync without replay")
            await p.evaluate("restore()")
            r['moves']=56
            await p.tap('#onlinePickupBtn')
            await p.wait_for_function('TrojkeOnline.getRoom()?.moves===56 && !onlinePickupBtn.disabled')
            assert r['moves']==56 and len(r['pile'])==2
            print("PASS stale move sync without an extra pickup")
            await p.context.close()
            p=await open_page()
            await start(p)
            await p.wait_for_selector('#game.on #hand .pickable')
            await p.wait_for_timeout(3900)
            await p.evaluate("""()=>{
                const g=TrojkeDemo.getState(),c=r=>({r,s:'♣',id:r+'♣'});
                Object.assign(g,{deck:[],pile:['7','Q','K'].map(c),turn:0});
                Object.assign(g.players[0],{hand:[],up:[null,null,null],down:['4','5','6'].map(c)});
                TrojkeDemo.render();
            }""")
            await monitor()
            await p.tap('#myTable [data-zone=down][data-index="1"]')
            await p.wait_for_selector('#privateReveal.visible')
            assert '5♣' in await p.inner_text('#privateRevealCard')
            await p.wait_for_timeout(1200)
            assert await p.is_visible('#privateReveal')
            await p.wait_for_selector('#privateReveal',state='hidden')
            await p.wait_for_selector('.motionCard',state='attached',timeout=1200)
            assert not await p.locator('#hand button').count()
            await p.wait_for_function('document.querySelectorAll("#hand button").length===4')
            assert not await p.evaluate("overlap")
            print("PASS offline private view and pickup never overlap")

            assert not errors,errors[:5]
        except Exception:
            print("Browser errors", errors[:5])
            if not p.is_closed():await p.screenshot(path=str(Path(scratch.name)/'failure.png') if not os.getenv('QA_CAPTURE') else '../failure.png')
            raise
        finally:
            await browser.close()
            await runner.cleanup()

if __name__=='__main__':asyncio.run(main())
