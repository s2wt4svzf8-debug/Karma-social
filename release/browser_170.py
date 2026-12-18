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
            import accounts as ac
            import rewards
            rewards.MODE='house'
            p=await open_page('PanelTest',375,812)
            uid=await p.evaluate("KarmaAccounts.get().id")
            assert await p.locator('#kaAdmin').count()==0
            with ac.DB:
                ac.DB.execute('INSERT INTO karma_owner VALUES(1,?)',(uid,))
            await p.reload()
            await p.wait_for_function('window.KarmaAccounts?.isAdmin()')
            p.on('dialog',lambda dialog:dialog.accept())
            await p.evaluate('KarmaAccounts.open()')
            await p.tap('#kaAdmin')
            tabs=p.locator('#kmNav button')
            async def layout(index):
                await tabs.nth(index).tap()
                if index:await p.wait_for_selector('.kmCard')
                await p.evaluate("document.getElementById('kaAdmin').scrollIntoView()")
                await p.wait_for_timeout(160)
                if os.getenv('QA_CAPTURE') and p.viewport_size['width']==375:await p.screenshot(path=f'../qa{index}.png')
                assert await p.evaluate("document.getElementById('karmaAccountDialog').scrollWidth<=document.getElementById('karmaAccountDialog').clientWidth+1")
            await layout(0)
            await p.tap('[data-ka-bank="10000"]')
            await p.fill('#kaAdminXP','500')
            await p.tap('#kaAdminGrant')
            await p.wait_for_function("KarmaAccounts.get().profile.xp===500")
            assert ac.user(uid)['wallet']['bank']==35000
            await layout(1)
            await p.select_option('#kmSku','karma.credits.20')
            await p.tap('#kmTry')
            await p.wait_for_function("KarmaAccounts.get().wallet.credits===30")
            await p.wait_for_selector('#kmTry:enabled')
            await p.select_option('#kmSku','karma.pass.premium')
            await p.tap('#kmTry')
            await p.wait_for_function("KarmaAccounts.get().profile.pass?.premium")
            await layout(2)
            await p.fill('#kmbank','825')
            await p.fill('#kmcredits','2')
            await p.fill('#kmlimit','4')
            await p.tap('#kmSave')
            await p.get_by_text('Išsaugota visiems žaidėjams.').wait_for()
            await layout(3)
            assert '825' in await p.inner_text('#kmBusiness')
            for width in [320,430,1280]:
                await p.set_viewport_size(dict(width=width,height=750))
                for i in [0,1,2,3]:await layout(i)
            await p.evaluate("document.getElementById('karmaAccountDialog').close();KarmaRewards.open('ads')")
            await p.wait_for_selector('.krAd')
            assert '825' in await p.inner_text('#krContent')
            await p.locator('.krAd button').first.tap()
            await p.wait_for_function("KarmaAccounts.get().wallet.bank===35825")
            assert not errors,errors
            print('PASS mobile & desktop tabs, account credit, test orders, settings, history, Premium ad-free claim')
        finally:
            print(errors[:3])
            await browser.close()
            await runner.cleanup()
if __name__=='__main__':asyncio.run(main())
