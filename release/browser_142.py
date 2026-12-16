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
            ctx=await browser.new_context(viewport=dict(width=width,height=height),has_touch=True,is_mobile=True,reduced_motion="reduce")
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
            p=await open_page()
            await p.click('#settings')
            assert await p.locator('.karmaInformationSettings a:visible').count()==6
            await p.click('#saveSettings')
            await p.click('[data-destination=shop]')
            await p.wait_for_selector('#modal.visible')
            await p.click('[data-destination=menu]')
            await p.wait_for_selector('#menu.on')
            print("PASS menu, settings information and bottom shop navigation")
            await p.evaluate("""()=>{for(const v of ['duo','express','chaos']) TrojkeDemo.recordOnlineMatch(1,4,'TEST42',false,v)}""")
            await p.reload()
            await p.wait_for_function('KarmaAccounts.ready()')
            profile=await p.evaluate('TrojkeDemo.getProfile()')
            assert [profile['modeStats'][k]['wins'] for k in ('classic','duo','express','chaos')]==[0,1,1,1]
            assert [x['variant'] for x in profile['history'][:3]]==['chaos','express','duo']
            print("PASS separate online guest results persist after reload")
            await p.evaluate("TrojkeOnline.openRanked()")
            await p.wait_for_selector('#onlineRankedPanel:visible')
            await p.click('#onlineHub [data-online=goBack]')
            await p.click('#quick')
            await p.click('#quickExpress')
            await p.click('#modeOnline')
            await p.wait_for_selector('#onlineVariant:visible')
            assert await p.input_value('#onlineVariant')=='express'
            assert not await p.is_checked('#onlineRefill')
            await p.select_option('#onlineVariant','classic')
            assert await p.is_checked('#onlineRefill')
            await p.click('[data-field=onlineSeats] [data-value="2"]')
            await p.select_option('#onlineVariant','duo')
            assert await p.input_value('#onlineSeats')=='4'
            await p.select_option('#onlineVariant','chaos')
            assert await p.input_value('#onlineSeats')=='2'
            await p.uncheck('input[data-online-chaos=switch]')
            await p.uncheck('input[data-online-chaos=shuffle]')
            assert await p.is_disabled('#onlineCreateRoom')
            await p.check('input[data-online-chaos=freeze]')
            assert await p.is_enabled('#onlineCreateRoom')
            print("PASS Ranked to Express, room settings restored after Express/Duo, Chaos selection")
            await p.context.close()
            p=await open_page("Testas")
            await p.click('#quick')
            await p.click('#quickChaos')
            await p.click('#chaosConfirm')
            await p.click('#quickFree')
            await p.wait_for_function("TrojkeOnline.getRoom()?.rules?.variant==='chaos'")
            await p.wait_for_function("!document.getElementById('onlineClockWrap').hidden")
            r=a.ROOMS[await p.evaluate("TrojkeOnline.getRoom().code")]
            r['players'][0]['hand']=[dict(r=x,s='♣',id=x+'♣') for x in ['5','7','8']]
            r.update(pile=[],turn=0,endAt=a.now()+60)
            await a.broadcast(r)
            await p.wait_for_selector('#onlineHand .chaosSpecial.pickable')
            assert await p.locator('#onlineHand .chaosSpecial').count()==2
            assert await p.locator('#onlineHandGrid .chaosSpecial').count()==2
            style=await p.locator('#onlineHand .chaosSpecial').first.evaluate('e=>[getComputedStyle(e).outlineColor,getComputedStyle(e).boxShadow]')
            assert '142, 218, 176' in style[0] and '178, 121, 255' in style[1],style
            await p.click('#onlineHand button:first-child')
            await p.click('#onlinePlayBtn')
            await p.wait_for_function("TrojkeOnline.getRoom().chaosUsed.includes('switch')")
            r['players'][0]['hand']=[dict(r=x,s='♠',id=x+'♠') for x in ['5','7','8']]
            r['endAt']=a.now()+60
            await a.broadcast(r)
            await p.wait_for_function("document.querySelectorAll('#onlineHand .chaosSpecial').length===1")
            print("PASS authenticated Chaos, purple and playable green, SWITCH expires after use")
            await p.click('#onlineBack')
            await p.click('#onlineQuitConfirm')
            await p.wait_for_selector('#menu.on')
            await p.click('#quick')
            await p.click('#quickShowdown')
            await p.click('#seriesStart')
            await p.wait_for_function("TrojkeOnline.getRoom()?.rules?.variant==='showdown'")
            r=a.ROOMS[await p.evaluate("TrojkeOnline.getRoom().code")]
            await p.wait_for_function("!document.getElementById('onlineClockWrap').hidden")
            r['players'][0].update(hand=[dict(r='A',s='♣',id='A♣')],up=[None]*3,down=[None]*3)
            r.update(deck=[],pile=[],turn=0,moves=20,endAt=a.now()+60)
            await a.broadcast(r)
            await p.wait_for_function("TrojkeOnline.getRoom().moves===20")
            await p.click('#onlineHand button')
            await p.click('#onlinePlayBtn')
            await p.wait_for_selector('#onlineEnd .sdScore')
            assert await p.locator('#onlineEnd .sdScoreLine strong').all_text_contents()==['1','0']
            assert await p.locator('#onlineEnd .sdRound').count()==5
            for w,h in [(402,874),(320,640),(390,844)]:
                await p.set_viewport_size(dict(width=w,height=h))
                await p.wait_for_timeout(160)
                assert await p.evaluate("()=>{const el=document.querySelector('#onlineEnd');return el.scrollWidth<=el.clientWidth+1&&el.getBoundingClientRect().bottom<=innerHeight+1}")
                if os.getenv('QA_CAPTURE'):await p.screenshot(path=f'../score{w}.png')
            await p.click('#onlineEnd [data-online=soloAgain]')
            await p.wait_for_selector('#seriesStart')
            print("PASS Showdown score after server settlement, three screen sizes, series navigation")
            await p.context.close()
            p=await open_page("ChestQA")
            uid=await p.evaluate("KarmaAccounts.get().id")
            profile=a.accounts.user(uid)["profile"]
            progress=a.accounts.case_progress(profile)
            progress.update(matches=10,wins=5,totalWins=50)
            profile["caseProgress"]=progress
            with a.RANK_DB:
                a.accounts.write_profile(uid,profile)
            await p.reload()
            await p.wait_for_function('KarmaAccounts.active()')
            await p.click('[data-destination=shop]')
            await p.click('[data-collection-tab=cases]')
            for i,kind in enumerate(('classic','royal','legendary','joker')):
                await p.emulate_media(reduced_motion='no-preference' if i==0 else 'reduce')
                await p.click('[data-case-select='+kind+']')
                assert not await p.locator('[data-case-action=admin-open]').count()
                await p.click('[data-case-action=open]')
                await p.wait_for_selector('.kc319Result:visible')
                assert len(a.accounts.user(uid)['profile']['purchasedSkins'])==i+1
                await p.click('#kcCasesDialog .karmaHeaderBack')
                await p.wait_for_selector('#kcCasesDialog',state='hidden')
            await p.reload()
            await p.wait_for_function('KarmaAccounts.active()')
            assert await p.evaluate("TrojkeDemo.getProfile().purchasedSkins.length===4")
            assert await p.evaluate("TrojkeDemo.getWallet().credits===10 && TrojkeDemo.getWallet().bank===25000")
            print("PASS four earned chests with and without motion, distinct saved items, unchanged wallet")
            assert not errors,errors[:5]
        except Exception:
            print("Browser errors", errors[:5])
            if not p.is_closed():await p.screenshot(path=str(Path(scratch.name)/'failure.png') if not os.getenv('QA_CAPTURE') else '../failure.png')
            raise
        finally:
            await browser.close()
            await runner.cleanup()

if __name__=='__main__':asyncio.run(main())
