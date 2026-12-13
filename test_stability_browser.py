import re, json,base64,mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_support import chromium_path
root=Path(__file__).resolve().parent/'public';html=(root/'index.html').read_text()
def src(m):
 f=root/m.group(1).split('?')[0].lstrip('./');data=f.read_text() if f.name!='karma-config.js' else 'window.KARMA_BUILD_VERSION="1.1.0-rc2";window.KARMA_SERVER_URL="https://example.invalid";window.KARMA_ACCOUNTS_HOSTED=false;window.KARMA_LOCAL_PREVIEW=true;';return '<script>'+data.replace('</script','<\\/script')+'</script>'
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
  ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True);page=ctx.new_page();err=[];page.on('pageerror',lambda e:err.append(str(e)));page.set_content(content(),wait_until='domcontentloaded');page.wait_for_function('window.TrojkeDemo && window.KarmaI18n');ok(page.evaluate('window.KARMA_BUILD_VERSION')=='1.1.0-rc2',f'{w} version')
  page.click('#openProfile');page.click('#editProfileAvatar');ok(page.locator('[data-profile-frame=prism]').is_disabled(),f'{w} unowned frame locked');page.click('#closeProfileAvatars');page.evaluate("KarmaPassLocal.admin(0,0,'frame-prism')");page.click('#editProfileAvatar');ok(page.locator('[data-profile-frame=prism]').is_enabled(),f'{w} frame entitlement refreshes');page.locator('[data-profile-frame=prism]').click();ok(page.locator('#editProfileAvatar').get_attribute('data-frame')=='prism',f'{w} frame equipped');page.click('#modalCloseX');stored=page.evaluate('window.__storage');page2=ctx.new_page();page2.set_content(content(stored),wait_until='domcontentloaded');page2.wait_for_function('window.TrojkeDemo && window.KarmaI18n');ok(page2.evaluate("TrojkeDemo.getProfile().cosmetics.frame==='prism'"),f'{w} frame persists')
  for lang,question in [('en','Which card'),('ru','Какую карту'),('lt','Kurią kortą')]:
   page2.evaluate(f"KarmaI18n.setLanguage('{lang}')");page2.evaluate("KarmaPlayer.open('tutorial')");page2.click('.karmaTutorialStart button');page2.wait_for_timeout(100);ok(question.lower() in page2.locator('#kxBody').inner_text().lower(),f'{w} {lang} tutorial localized');page2.click('#kxClose')
  ok(not err,f'{w} no uncaught errors {err}');ctx.close()
 b.close()
print('ALL PASSED',count)
