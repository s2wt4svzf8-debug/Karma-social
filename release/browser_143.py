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

            async def drag(p,card,pile):
                async def center(el):
                    rect=await el.bounding_box()
                    return rect['x']+rect['width']/2,rect['y']+rect['height']/2
                x,y=await center(card)
                tx,ty=await center(p.locator(pile))
                await p.mouse.move(x,y)
                await p.mouse.down()
                await p.mouse.move(x,y-90,steps=4)
                await p.mouse.move(tx,ty+24,steps=5)
                await p.mouse.up()

            p=await open_page('LagTest')
            await start(p)
            await p.wait_for_function("TrojkeOnline.getRoom()?.phase==='playing' && !document.getElementById('onlineClockWrap').hidden")
            r=a.ROOMS[await p.evaluate("TrojkeOnline.getRoom().code")]
            async def fixture(m):
                r.update(deck=[],pile=[],turn=0,moves=m,endAt=a.now()+60,introUntil=0,lastCards=[],specialUntil=0)
                r['players'][0].update(hand=[dict(r=x,s='♣',id=x+'♣') for x in ('4','5','6')])
                await a.broadcast(r)
                await p.wait_for_function("n=>TrojkeOnline.getRoom().moves===n",arg=m)
                await p.wait_for_timeout(300)
            await fixture(20)
            await p.evaluate("""()=>{
                const ws=TrojkeOnline.getSocket(), orig=ws.send.bind(ws);
                window.held=[];
                ws.send=data=>{if(JSON.parse(data).op==='move')held.push(data);else orig(data)};
                window.sendHeld=()=>orig(held.shift());
                window.restore=()=>ws.send=orig;
                const start=Element.prototype.animate;
                window.flights=[];
                Element.prototype.animate=function(frames,args){
                    if (this.matches('.karmaPendingThrow,.karmaOnlineFlight,.motionCard'))
                        flights.push([args.duration,this.className,frames[0].transform]);
                    return start.call(this,frames,args);
                };
            }""")
            await drag(p,p.locator('#onlineHand button').last,'#onlinePile')
            trace=await p.evaluate('flights')
            print("Online drag",trace)
            assert len(trace)==1 and 68<=trace[0][0]<=146
            assert await p.evaluate("held.length===1 && TrojkeOnline.getRoom().moves===20 && document.querySelectorAll('#onlineHand [data-throw-source]').length===1")
            await p.wait_for_timeout(450)
            assert await p.evaluate("""()=>{
                const n=document.querySelector('#onlinePile .karmaPendingThrow'),r=n.getBoundingClientRect();
                return n.textContent.includes('6') && !n.getAnimations().length &&
                  document.elementsFromPoint(r.x+r.width/2,r.y+r.height/2).some(x=>x.id==='onlinePile');
            }""")
            await p.evaluate('sendHeld()')
            await p.wait_for_function("TrojkeOnline.getRoom().moves===21")
            assert await p.evaluate("""flights.length===1 && !document.querySelector('.karmaPendingThrow,[data-throw-source]')
                && document.querySelectorAll('#onlineHand button').length===2 && document.getElementById('onlinePile').textContent.includes('6')""")
            print("PASS held for 450ms, landed before confirmation, exactly one throw")
            await fixture(24)
            await p.locator('#onlineHand button').last.tap()
            await p.tap('#onlinePlayBtn')
            assert await p.evaluate("held.length===1 && flights.at(-1)[0]===178")
            await p.wait_for_timeout(710)
            assert await p.locator('#onlineGame[aria-busy=true]').count()==1
            r['turn']=1
            await p.evaluate("sendHeld()")
            await p.wait_for_function("!document.querySelector('.karmaPendingThrow,[data-throw-source]')")
            assert r['moves']==24 and await p.locator('#onlineHand button:visible').count()==3
            print("PASS tap and slow rejection restore all three cards")
            await fixture(28)
            await p.evaluate("restore(); flights.length=0")
            await p.locator('#onlineHand button').last.tap()
            await p.tap('#onlinePlayBtn')
            await p.wait_for_function("TrojkeOnline.getRoom().moves===29")
            assert await p.evaluate("flights.length===1 && !document.querySelector('.karmaPendingThrow,[data-throw-source]')")
            print("PASS immediate acceptance, no second animation")
            await p.context.close()
            p=await open_page()
            await start(p)
            await p.wait_for_selector('#game.on #hand .pickable')
            await p.wait_for_timeout(3800)
            await p.evaluate("""()=>{
                const start=Element.prototype.animate;
                window.flights=[];
                Element.prototype.animate=function(frames,args){
                    if(this.matches('.motionCard')) flights.push([args.duration,this.style.top]);
                    return start.call(this,frames,args);
                };
            }""")
            await drag(p,p.locator('#hand .pickable').last,'#pile')
            trace=await p.evaluate("flights")
            print("Guest drag",trace)
            assert trace and trace[0][0]==105
            print("PASS guest game release flight")

            assert not errors,errors[:5]
        except Exception:
            print("Browser errors", errors[:5])
            if not p.is_closed():await p.screenshot(path=str(Path(scratch.name)/'failure.png') if not os.getenv('QA_CAPTURE') else '../failure.png')
            raise
        finally:
            await browser.close()
            await runner.cleanup()

if __name__=='__main__':asyncio.run(main())
