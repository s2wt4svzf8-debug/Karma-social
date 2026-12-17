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
            p=await open_page('ChestTest',375,812)
            uid=(await (await p.request.post(base+'/api/accounts/me',data={})).json())['account']['id']
            with ac.DB:
                ac.DB.execute('INSERT INTO karma_owner(slot,user_id) VALUES(1,?)',(uid,))
                profile=ac.user(uid)['profile']
                profile['purchasedSkins']=list(dict.fromkeys([*ac.CAT['store'],*ac.CAT['case_items']]))
                ac.write_profile(uid,profile)
            await p.reload()
            await p.wait_for_function('window.KarmaAccounts?.isAdmin()')
            await p.evaluate('KarmaAccounts.open()')
            await p.tap('#kaAdmin')
            for tier in ['legendary','joker']:
                if tier=='joker':
                    await p.route('**/*-motion.webp*',lambda route:route.abort())
                await p.tap(f'[data-owner-chest="{tier}"]')
                for i in range(2):
                    again=p.locator('[data-case-action="again-owner"]')
                    await again.wait_for()
                    print(tier,await p.inner_text('#kcCasesTitle'),flush=True)
                    if i==0:await again.tap()
                await p.tap('.kcQuietButton[data-case-action=list]')
                await p.wait_for_selector('#kcCasesDialog',state='hidden')
            assert ac.DB.execute("SELECT COUNT(*) FROM karma_admin_audit WHERE skin LIKE 'case:%'").fetchone()[0]==4
            assert not [e for e in errors if 'ERR_FAILED' not in e],errors
        finally:
            print(errors[:3])
            await browser.close()
            await runner.cleanup()
if __name__=='__main__':asyncio.run(main())
