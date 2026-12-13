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
  ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True);page=ctx.new_page();err=[];page.on('pageerror',lambda e:err.append(str(e)));page.set_content(content(),wait_until='domcontentloaded');page.wait_for_function('window.KarmaPlayer')
  page.click('#karmaShop');page.locator('[data-kx-open=codes]').first.click();ok(page.locator('#kxDialog').is_visible(),f'{w} shop opens codes');page.fill('#kxOwn','EDVINAS');page.get_by_role('button',name='Sukurti kodą',exact=True).click();ok(page.locator('.kxCode').inner_text()=='EDVINAS',f'{w} own code created');page.fill('#kxCode','EDVINAS');page.get_by_role('button',name='Panaudoti',exact=True).click();ok('Savo kodo' in page.locator('#kxStatus').inner_text(),f'{w} self denied');page.fill('#kxCode','KARMADEMO');page.get_by_role('button',name='Panaudoti',exact=True).click();ok(page.evaluate('TrojkeDemo.getWallet().bank')==26000,f'{w} demo redeemed');page.fill('#kxCode','KARMADEMO');page.get_by_role('button',name='Panaudoti',exact=True).click();ok(page.evaluate('TrojkeDemo.getWallet().bank')==26000 and 'jau' in page.locator('#kxStatus').inner_text(),f'{w} duplicate denied');page.get_by_role('button',name='TEST · imituoti panaudojimą',exact=True).click();page.get_by_role('button',name='TEST · imituoti 5 tinkamas partijas',exact=True).click();ok(page.evaluate('TrojkeDemo.getWallet().bank')==28500,f'{w} referral demo credited');page.get_by_role('button',name='TEST · imituoti 5 tinkamas partijas',exact=True).click();ok(page.evaluate('TrojkeDemo.getWallet().bank')==28500,f'{w} no duplicate referral reward');page.locator('#kxBody summary').click();page.fill('#kxPromo','GIFT26');page.fill('#kxBank','700');page.select_option('#kxSkin','frame-prism');page.get_by_role('button',name='Sukurti dovanų kodą',exact=True).click();page.fill('#kxCode','GIFT26');page.get_by_role('button',name='Panaudoti',exact=True).click();ok(page.evaluate('TrojkeDemo.getWallet().bank')==29200 and 'frame-prism' in page.evaluate('TrojkeDemo.getProfile().purchasedSkins'),f'{w} custom promo grants cosmetic');
  if w==402:page.screenshot()
  page.click('#kxClose');page.click('#modalCloseX');page.click('#quick');page.locator('[data-kx-open=tutorial]').click();ok(page.locator('#kxDialog').is_visible(),f'{w} tutorial opens');page.click('.karmaTutorialStart button');page.locator('.kxChoices button').nth(1).click();ok('Bandyk' in page.locator('#kxStatus').inner_text(),f'{w} wrong card feedback');
  if w==402:page.screenshot()
  for i in [0,1,1,0,2,1]:page.locator('.kxChoices button').nth(i).click();page.get_by_role('button',name='Tęsti ›',exact=True).click()
  page.get_by_role('button',name='Užbaigti apmokymą',exact=True).click();ok(page.evaluate('TrojkeDemo.getWallet().bank')==30200 and page.evaluate('KarmaPlayerLocal.done()'),f'{w} tutorial earned once');page.get_by_role('button',name='Grįžti į meniu',exact=True).click();ok(not page.locator('#modal').is_visible(),f'{w} return to menu');stored=page.evaluate('window.__storage');page2=ctx.new_page();page2.set_content(content(stored),wait_until='domcontentloaded');page2.wait_for_function('window.KarmaPlayer');page2.click('#karmaShop');page2.locator('[data-kx-open=codes]').first.click();ok(page2.locator('.kxCode').inner_text()=='EDVINAS' and page2.evaluate('TrojkeDemo.getWallet().bank')==30200 and page2.evaluate('KarmaPlayerLocal.done()'),f'{w} persists');page2.fill('#kxCode','KARMADEMO');page2.get_by_role('button',name='Panaudoti',exact=True).click();ok(page2.evaluate('TrojkeDemo.getWallet().bank')==30200,f'{w} claim still blocked');ok(not err,f'{w} no JS errors {err}');ctx.close()
 b.close()
print('ALL PASSED',count)
