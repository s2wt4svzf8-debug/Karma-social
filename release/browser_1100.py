"""QA in isolated local browser. No external ad/impression traffic."""
import sys,os
sys.path.insert(0,os.getcwd())
from test_160 import a,ac,web,account,asyncio
from pathlib import Path
from playwright.async_api import async_playwright
async def run():
    runner=web.AppRunner(a.app)
    await runner.setup()
    site=web.TCPSite(runner,'127.0.0.1',0)
    await site.start()
    base='http://127.0.0.1:'+str(site._server.sockets[0].getsockname()[1])
    owner,h=account()
    user,_=account()
    with ac.DB:ac.DB.execute('INSERT INTO karma_owner VALUES(1,?)',(owner,))
    try:
        async with async_playwright() as pw:
            browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            context=await browser.new_context(viewport=dict(width=390,height=844),locale='lt-LT',service_workers='block')
            await context.add_cookies([dict(name=ac.COOKIE,value=h['Cookie'].split('=',1)[1],url=base)])
            async def local(route):
                if route.request.url.startswith(base+'/'):await route.continue_()
                else:await route.abort()
            await context.route('**/*',local)
            p=await context.new_page()
            p.set_default_timeout(4500)
            errors=[]
            p.on('pageerror',lambda exc:errors.append(str(exc)))
            p.on('dialog',lambda dialog:asyncio.create_task(dialog.accept()))
            await p.goto(base+'/?accounts')
            await p.wait_for_function('window.KarmaAccounts?.isAdmin()')
            await p.click('#kaAdmin')
            tabs=p.locator('#kmNav button')
            assert await tabs.count()==6
            await tabs.nth(4).click()
            await p.fill('#koSearch',user)
            await p.press('#koSearch','Enter')
            await p.locator('.koPerson summary',has_text=user[-6:]).click()
            await p.locator('.koPerson[open] input[type=number]').first.fill('75')
            await p.locator('.koPerson[open] input:not([type])').fill('Patikra')
            await p.locator('.koPerson[open] button').click()
            await p.wait_for_function("document.querySelector('#kmBusiness').textContent.includes('Išsaugota')")
            assert ac.user(user)['wallet']['bank']==25075
            for i in [1,2,3,5]:
                await tabs.nth(i).click()
                await p.wait_for_selector('#kmBusiness .kmCard')
                assert await p.evaluate("document.querySelector('#kmBusiness').scrollWidth<=document.querySelector('#kmBusiness').clientWidth+2")
                if i==2:
                    assert await p.locator('.koRow').count()==5
                    await p.locator('.koRow button').last.click()
                    await p.wait_for_selector('.koRow [aria-pressed=false]')
            await p.click('#kaClose')
            await p.locator('#menuRules').click()
            assert await p.locator('a.koGuide[href="/modes"]').count()
            await p.evaluate("document.getElementById('modal').classList.remove('visible')")
            await p.evaluate("document.getElementById('karmaShop').click()")
            await p.locator('[data-collection-tab=packs]').click()
            await p.locator('#koReceipts summary').click()
            await p.wait_for_function("document.querySelector('#koReceipts div').textContent.includes('Užsakymų')")
            await p.locator('[data-collection-tab=cases]').click()
            assert await p.locator('a.koGuide[href="/collection-guide"]').count()==1
            print('PASS mobile admin, grant, five switches, shop history, guides',errors)
            assert not errors,errors
            for name in ['strategy','modes','collection-guide','rules','about']:
                html=Path('public/info-'+name+'-display.html').read_text()
                await p.goto('about:blank')
                await p.set_content(html.replace('href="/information.css"','href="'+base+'/information.css"'))
                await p.evaluate("""() => {
                  window.__tcfapi=(op,v,fn)=>window.callback=fn;
                  window.googlefc.callbackQueue[0].CONSENT_API_READY();
                  window.callback({gdprApplies:true,cmpStatus:'loaded',eventStatus:'tcloaded'},true);
                }""")
                assert not await p.evaluate('window.adsbygoogle?.length||0')
                await p.evaluate("""() => {for(let i=0;i<2;i++)window.callback({gdprApplies:true,cmpStatus:'loaded',eventStatus:'useractioncomplete',tcString:'test',purpose:{consents:{1:true}},vendor:{consents:{755:true}}},true)}""")
                assert await p.evaluate('window.adsbygoogle.length')==1
                assert await p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert not errors,errors
            print('PASS consent pending, denied, approved once and responsive layout for all five pages')
            await browser.close()
    finally:await runner.cleanup()
if __name__=='__main__':asyncio.run(run())
