import re, json,base64,mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_support import chromium_path
root=Path(__file__).resolve().parent/'public';html=(root/'index.html').read_text()
def src(m):
 f=root/m.group(1).split('?')[0].lstrip('./');data=f.read_text() if f.name!='karma-config.js' else 'window.KARMA_SERVER_URL="https://example.invalid";window.KARMA_ACCOUNTS_HOSTED=false;window.KARMA_LOCAL_PREVIEW=true;';return '<script>'+data.replace('</script','<\\/script')+'</script>'
html=re.sub(r'<script src="([^\"]+)"></script>',src,html)
html=re.sub(r'<link rel="stylesheet" href="([^\"]+)">',lambda m:'<style>'+(root/m.group(1).split('?')[0].lstrip('./')).read_text()+'</style>',html)
cache={}
def uri(m):
 name=m.group(1);f=root/name
 if not f.exists():return m.group(0)
 if name not in cache:cache[name]='data:'+mimetypes.guess_type(name)[0]+';base64,'+base64.b64encode(f.read_bytes()).decode()
 return cache[name]
html=re.sub(r'\./(assets/[\w/.-]+\.svg|karma-jokers\.png|icon-\d+\.png)',uri,html)
def content(stored={}):
 pre='<script>window.__storage='+json.dumps(stored)+';Object.defineProperty(window,"localStorage",{value:{getItem:k=>window.__storage[k]??null,setItem:(k,v)=>window.__storage[k]=String(v),removeItem:k=>delete window.__storage[k]}});</script>'
 return html.replace('<head>','<head>'+pre,1) if '<head>' in html else pre+html
count=0
def ok(cond,label):
 global count
 assert cond,label;count+=1;print('PASS',label,flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=chromium_path(),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
 for w,h in [(390,844),(402,874),(320,568)]:
  ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True);page=ctx.new_page();err=[];page.on('pageerror',lambda e:err.append(str(e)));page.set_content(content(),wait_until='domcontentloaded');page.wait_for_function('window.KarmaPass')
  ok(page.locator('#kpLaunch').is_visible(),f'{w} pass visible');ok(page.locator('#settings').bounding_box()['y']+page.locator('#settings').bounding_box()['height']<=h,f'{w} home fits')
  page.click('#kpLaunch');ok(page.locator('.kpRow').count()==30,f'{w} 30 tiers');ok(page.locator('[data-kp-claim="free:1"]').is_disabled(),f'{w} locked at zero')
  page.click('#kpPremium');ok(page.evaluate('KarmaPass.get().premium'),f'{w} preview premium')
  page.locator('.kpAdmin summary').click();page.click('#kpAddXP');ok(page.evaluate('KarmaPass.get().xp')==500,f'{w} test XP')
  start=page.evaluate('TrojkeDemo.getWallet().bank');page.locator('[data-kp-claim="free:1"]').click();ok(page.evaluate('TrojkeDemo.getWallet().bank')==start+500,f'{w} claim wallet')
  ok(page.locator('[data-kp-claim="free:1"]').is_disabled(),f'{w} duplicate disabled')
  page.locator('[data-kp-claim="premium:5"]').click();ok('A09' in page.evaluate('TrojkeDemo.getProfile().passAvatars'),f'{w} avatar awarded')
  page.locator('.kpAdmin summary').click();page.click('#kpMax');page.locator('[data-kp-claim="premium:15"]').click();page.locator('[data-kp-claim="free:20"]').click();page.locator('[data-kp-claim="free:30"]').click();ok('pass-back-legacy' in page.evaluate('TrojkeDemo.getProfile().purchasedSkins'),f'{w} skin earned')
  if w==402:
   page.locator('#kpBody').evaluate('(e)=>e.scrollTop=0');page.screenshot()
  page.click('#kpClose');page.click('#karmaShop');page.locator('[data-collection-tab="owned"]').click();ok(page.locator('[data-equip-value="legacy"][data-equip-type="back"]').count()==1,f'{w} skin in collection');page.locator('[data-equip-value="legacy"][data-equip-type="back"]').click();ok(page.evaluate('TrojkeDemo.getProfile().cosmetics.back')=='legacy',f'{w} skin equipped');page.click('#modalCloseX')
  stored=page.evaluate('window.__storage');page2=ctx.new_page();page2.on('pageerror',lambda e:err.append(str(e)));page2.set_content(content(stored),wait_until='domcontentloaded');ok(page2.evaluate('KarmaPass.get().premium && KarmaPass.get().claimed.includes("free:1") && TrojkeDemo.getProfile().cosmetics.back==="legacy"'),f'{w} saved on reload');ok(not err,f'{w} no JS errors {err}');ctx.close()
 # Real local game flow fixture: end via play method, one award.
 page=b.new_page(viewport={'width':402,'height':874});page.set_content(content(),wait_until='domcontentloaded');page.evaluate('''()=>{const d=TrojkeDemo;d.settings.animations=false;d.settings.players=2;d.newGame({mode:'free'});const g=d.getState();g.turn=0;g.pile=[];g.deck=[];g.players[0].hand=[{r:'A',s:'♠',id:'A♠'}];g.players[0].up=[null,null,null];g.players[0].down=[null,null,null];d.render();d.play(0,'hand',null,['A♠']);}''');page.wait_for_function('KarmaPass.get().xp===100',timeout=8000);ok(True,'offline winning action earns 100 pass XP');b.close()
print('ALL PASSED',count)
