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
  ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True);page=ctx.new_page();err=[];page.on('pageerror',lambda e:err.append(str(e)));page.set_content(content(),wait_until='domcontentloaded');page.wait_for_function('window.KarmaNotifications')
  ok(page.locator('#knLaunch').is_visible(),f'{w} bell visible');a=page.locator('#knLaunch').bounding_box();l=page.locator('#karmaLanguageButton').bounding_box();r=page.locator('#menuRules').bounding_box();ok(abs(a['x']+a['width']-r['x']-r['width'])<1 and 5<=a['y']-r['y']-r['height']<=9 and l['x']+l['width']<=r['x'],f'{w} bell directly below rules, right aligned');ok(page.locator('#knLaunch').evaluate('(e)=>{const r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}'),f'{w} bell clickable');ok(a['y']+a['height']<=page.locator('.karmaHero').bounding_box()['y']+page.locator('.karmaHero').bounding_box()['height'],f'{w} bell within hero');
  if w==402:page.screenshot()
  ok(page.locator('#settings').bounding_box()['y']+page.locator('#settings').bounding_box()['height']<=h,f'{w} menu fits')
  page.click('#knLaunch');ok(page.locator('#knList .knCard').count()==2,f'{w} gift and news');page.click('#knRead');page.click('#knUnread');ok(page.locator('.knEmpty').is_visible(),f'{w} unread filter');page.click('#knAll');page.locator('#knDemo summary').click();page.click('#knDemoAdd');ok(page.locator('.knSim').count()==2,f'{w} simulated notifications');ok(page.locator('#knBadge').inner_text()=='2',f'{w} badge updates');page.locator('.knCard').filter(has_text='RoyalFox').get_by_role('button',name='Priimti').click();ok(page.locator('.knSim').count()==1 and 'RoyalFox' in page.locator('#knDemoFriends').inner_text(),f'{w} accept simulated friend');page.locator('.knCard').filter(has_text='CardMaster').get_by_role('button',name='Atmesti').click();ok(page.locator('.knSim').count()==0,f'{w} decline simulated invite');
  page.locator('.knCard').filter(has_text='Kasdienė dovana').get_by_role('button',name='Atidaryti').click();ok(page.locator('#karmaRewardsDialog').is_visible(),f'{w} gift link');page.locator('#krContent button').filter(has_text='Atsiimti').click();page.click('#krClose');page.locator('#modalCloseX').click();page.click('#kpLaunch');page.locator('.kpAdmin summary').click();page.click('#kpAddXP');page.click('#kpClose');page.click('#knLaunch');ok(page.locator('.knCard').filter(has_text='KARMA PASS apdovanojimai').count()==1,f'{w} PASS notification');ok(page.locator('.knCard').filter(has_text='Kasdienė dovana').count()==0,f'{w} claimed gift removed');page.locator('.knCard').filter(has_text='KARMA PASS apdovanojimai').get_by_role('button',name='Atidaryti').click();ok(page.locator('#kpDialog').is_visible(),f'{w} pass link');page.click('#kpClose');page.click('#knLaunch');ok(page.locator('#knRead').is_disabled(),f'{w} opened notice marked read');
  if w==402:page.locator('#knDemo summary').click() if not page.locator('#knDemo').evaluate('(e)=>e.open') else None;page.click('#knDemoAdd');page.screenshot();page.click('#knRead')
  stored=page.evaluate('window.__storage');page2=ctx.new_page();page2.set_content(content(stored),wait_until='domcontentloaded');page2.wait_for_function('window.KarmaNotifications');ok(page2.locator('#knBadge').is_hidden(),f'{w} read state persisted');ok(not err,f'{w} no JS errors {err}');ctx.close()
 b.close()
print('ALL PASSED',count)
