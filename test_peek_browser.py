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
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=chromium_path(),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
 page=b.new_page(viewport={'width':402,'height':874},is_mobile=True,has_touch=True);err=[];page.on('pageerror',lambda e:err.append(str(e)));page.set_content(html,wait_until='domcontentloaded')
 setup="""(rank)=>{const d=TrojkeDemo;d.settings.animations=false;d.settings.players=3;d.settings.refill=true;d.newGame({mode:'free'});d.settings.animations=true;const g=d.getState(),c=(r,s)=>({r,s,id:r+s});g.turn=1;g.pile=[];g.players[1].hand=[c(rank,'♠'),c('7','♥'),c('8','♦')];d.render();d.play(1,'hand',null,[rank+'♠']);}"""
 page.evaluate(setup,'K');assert page.evaluate('TrojkeDemo.getAnimationState().busy');assert page.locator('#powerOne').is_enabled() and page.locator('#powerAll').is_enabled();print('PASS Both powers enabled during opponent flight')
 page.locator('#powerOne').click();assert page.evaluate("TrojkeDemo.getPowerState().state==='choose'");before=page.evaluate('TrojkeDemo.getPowerState().coins');page.locator('[data-power-target="1"]').click();assert page.evaluate("TrojkeDemo.getPowerState().state==='show'");assert page.locator('#powerContent .powerCards .playing').count()==3;assert page.evaluate('TrojkeDemo.getPowerState().coins')==before-1;print('PASS One opponent reveal during flight; exact debit and hand snapshot')
 page.wait_for_timeout(1000);moves=page.evaluate('TrojkeDemo.getState().moves');page.wait_for_timeout(550);assert page.evaluate('TrojkeDemo.getState().moves')==moves;page.locator('#powerClose').click();page.wait_for_function(f'TrojkeDemo.getState().moves>{moves}');print('PASS Bot resumes after closing reveal')
 page.evaluate(setup,'10');assert page.evaluate('!!TrojkeDemo.getPendingSpecial()');assert page.locator('#powerAll').is_enabled();before=page.evaluate('TrojkeDemo.getPowerState().coins');page.locator('#powerAll').click();assert page.evaluate("TrojkeDemo.getPowerState().state==='show'");assert page.locator('#powerContent .powerOpponent').count()==2;assert page.evaluate('TrojkeDemo.getPowerState().coins')==before-3;page.locator('#powerClose').click();assert page.locator('#powerOne').is_enabled();print('PASS All opponents reveal during special card; close re-enables buttons')
 page.evaluate("""()=>{TrojkeDemo.settings.animations=false;TrojkeDemo.newGame({mode:'free'});TrojkeDemo.getState().players[1].hand=[];TrojkeDemo.render();}""");before=page.evaluate('TrojkeDemo.getPowerState().coins');page.locator('#powerOne').click();page.locator('[data-power-target="1"]').click();assert page.evaluate('TrojkeDemo.getPowerState().coins')==before;assert page.locator('#powerOne').is_enabled();print('PASS Empty hand not charged')
 page.locator('#powerOne').click();page.locator('#powerClose').click();assert page.evaluate('TrojkeDemo.getPowerState().coins')==before;assert page.evaluate('!!TrojkeDemo.getTurnClock()');print('PASS Cancel without debit, clock resumes')
 assert not err,err;print('PASS No uncaught browser errors');b.close()
