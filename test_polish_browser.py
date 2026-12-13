import re, json,base64,mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_support import chromium_path
root=Path(__file__).resolve().parent/'public';html=(root/'index.html').read_text()
# Inline the exact local scripts/styles/assets for an offline DOM exercise.
def src(m):
 f=root/m.group(1).split('?')[0].lstrip('./'); data=f.read_text() if f.name!='karma-config.js' else 'window.KARMA_SERVER_URL="https://example.invalid";window.KARMA_ACCOUNTS_HOSTED=false;';return '<script>'+data.replace('</script','<\\/script')+'</script>'
html=re.sub(r'<script src="([^\"]+)"></script>',src,html)
html=re.sub(r'<link rel="stylesheet" href="([^\"]+)">',lambda m:'<style>'+(root/m.group(1).split('?')[0].lstrip('./')).read_text()+'</style>',html)
# Data URLs for visual assets, no network requests.
cache={}
def uri(m):
 name=m.group(1); f=root/name
 if not f.exists():return m.group(0)
 if name not in cache:cache[name]='data:'+mimetypes.guess_type(name)[0]+';base64,'+base64.b64encode(f.read_bytes()).decode()
 return cache[name]
html=re.sub(r'\./(assets/[\w/.-]+\.svg|karma-jokers\.png|icon-\d+\.png)',uri,html)
pre='''<script>window.__storage={};Object.defineProperty(window,'localStorage',{value:{getItem:k=>window.__storage[k]??null,setItem:(k,v)=>window.__storage[k]=String(v),removeItem:k=>delete window.__storage[k]}});</script>'''
html=html.replace('<head>', '<head>'+pre,1)
if '<head>'+pre not in html:html=pre+html

from accounts import fresh
account={'id':'0123456789abcdef01234567','email':'owner@example.invalid','method':'email','profile':fresh('Owner'),'wallet':{'bank':25000,'credits':10},'daily':{'day':'2026-12-12','progress':{'matches':0,'special':0,'burns':0,'wins':0},'claimed':[]}}
fixture={"account":account,"providers":[],"admin":True,"adminItems":[{"id":"back-jade-dragon","title":"JADE DRAGON"}]}
admin_html=html.replace('window.KARMA_ACCOUNTS_HOSTED=false','window.KARMA_ACCOUNTS_HOSTED=true')
mock="""<script>window.__apiCalls=[];window.__fixture=FIXTURE;window.fetch=async (url,options)=>{if(String(url).includes('/api/accounts/')){window.__apiCalls.push([url,options?.body]);const a=JSON.parse(JSON.stringify(window.__fixture));if(String(url).endsWith('/admin-grant')){let b=JSON.parse(options.body);a.account.wallet.bank+=b.bank;a.account.wallet.credits+=b.credits;a.account.profile.purchasedSkins.push(b.skin);window.__fixture.account=a.account;}return {ok:true,json:async()=>a};}throw Error('offline');};</script>""".replace('FIXTURE',json.dumps(fixture,ensure_ascii=False))
admin_html=admin_html.replace('<head>','<head>'+mock,1)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=chromium_path(),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
 page=b.new_page(viewport={'width':402,'height':874},is_mobile=True,has_touch=True);err=[];page.set_default_timeout(6000);page.on('pageerror',lambda e:err.append(str(e)));page.set_content(html,wait_until='domcontentloaded');page.click('#settings');assert page.get_by_role('button',name='Patikrinti kortos garsą').count()==0;page.click('#saveSettings');page.click('#openProfile');page.click('#kaProfileOpen');assert page.locator('#kaAdmin').is_hidden();print('PASS Guest has no admin control and no audio test button')
 page.evaluate('KarmaAccounts');page.locator('#kaClose').click();page.click('#karmaShop');page.locator('[data-collection-tab="packs"]').click();assert 'BETA' not in page.locator('#modalBody').inner_text();page.locator('[data-kr-open="ads"]').click();page.wait_for_function("document.querySelector('#krContent').innerText.includes('Tikros reklamos')");assert page.get_by_role('button',name='Testinė reklama').count()==0;print('PASS No beta or fake ad controls in store')
 assert not err,err;page.close()
 page=b.new_page(viewport={'width':402,'height':874},is_mobile=True,has_touch=True);err=[];page.set_default_timeout(6000);page.on('pageerror',lambda e:err.append(str(e)));page.set_content(admin_html,wait_until='domcontentloaded');page.wait_for_function('KarmaAccounts.ready() && KarmaAccounts.active()');page.evaluate('KarmaAccounts.open()');page.locator('#kaAdmin').click();assert page.locator('#kaAdminPanel').is_visible();assert page.locator('#kaAdminSkin option').count()==3;print('PASS Authorized account shows admin panel and item options')
 page.locator('#kaAdminBank').fill('500');page.locator('#kaAdminCredits').fill('2');page.locator('#kaAdminSkin').select_option('back-jade-dragon');page.locator('#kaAdminGrant').click();page.wait_for_function("document.querySelector('#kaAdminStatus').innerText.includes('Pridėta')");assert page.evaluate('TrojkeDemo.getWallet().bank')==25500 and page.evaluate('TrojkeDemo.getWallet().credits')==12;print('PASS Admin grant submits and applies returned server account')
 page.evaluate('window.__fixture.admin=false;KarmaAccounts.refresh()');page.wait_for_function("document.querySelector('#kaAdmin').hidden");assert page.locator('#kaAdminPanel').is_hidden();print('PASS Admin control disappears after role revoked')
 assert not err,err;print('PASS No uncaught UI errors');b.close()
