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
count=0
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=chromium_path(),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
 def ok(x,label):
  global count
  assert x,label;count+=1;print('PASS',label,flush=True)
 for w,h in [(390,844),(402,874),(320,568)]:
  ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1);page=ctx.new_page();err=[];page.on('pageerror',lambda e:err.append(str(e)));page.set_content(html,wait_until='domcontentloaded');page.wait_for_function('window.KarmaAccounts?.ready()',timeout=5000)
  page.click('#karmaShop');page.locator('[data-collection-tab=back]').click();triggers=page.locator('[data-skin-preview]');ok(triggers.count()==26,f'{w} all 26 backs have preview')
  before=page.evaluate('JSON.stringify([TrojkeDemo.getWallet(),TrojkeDemo.getProfile()])')
  for i in [0,1,25]:
   t=triggers.nth(i);t.scroll_into_view_if_needed();page.wait_for_timeout(50)
   scroll=page.locator('#modalBody').evaluate('(e)=>e.scrollTop');card=t.locator('xpath=..');name=card.locator('.collectionInfo b').inner_text();desc=card.locator('.collectionInfo small').inner_text();img=t.locator('.profilePreviewBack').evaluate('(e)=>getComputedStyle(e).backgroundImage');size=t.locator('.profilePreviewBack').bounding_box()['width'];t.click();d=page.locator('#skinPreviewDialog');d.wait_for();ok(d.is_visible(),f'{w} {i} preview opens');r=d.bounding_box();ok(abs((r['x']+r['width']/2)-w/2)<2 and abs((r['y']+r['height']/2)-h/2)<2,f'{w} {i} centered {r}');ok(page.locator('#skinPreviewName').inner_text()==name and page.locator('#skinPreviewDescription').inner_text()==desc,f'{w} {i} exact name and description');ok(page.locator('#skinPreviewStage .profilePreviewBack').evaluate('(e)=>getComputedStyle(e).backgroundImage')==img and page.locator('#skinPreviewStage .profilePreviewBack').bounding_box()['width']>size*1.5,f'{w} {i} enlarged original art');ok(bool(page.locator('#skinPreviewStatus').inner_text().strip()),f'{w} {i} status or price');
   if w==402 and i==1:page.screenshot()
   if i==0:page.click('#skinPreviewClose')
   elif i==1:page.keyboard.press('Escape')
   else:page.mouse.click(2,2)
   ok(not d.is_visible() and page.locator('#modal').is_visible(),f'{w} {i} close returns to shop');ok(abs(page.locator('#modalBody').evaluate('(e)=>e.scrollTop')-scroll)<2,f'{w} {i} scroll preserved')
  ok(page.evaluate('JSON.stringify([TrojkeDemo.getWallet(),TrojkeDemo.getProfile()])')==before,f'{w} no wallet or profile mutation');page.locator('[data-collection-tab=table]').click();ok(page.locator('[data-skin-preview]').count()==0,f'{w} table unchanged');page.locator('[data-collection-tab=back]').click();card=page.locator('[data-skin-preview=ruby]').locator('xpath=..');card.locator('[data-buy-skin]').click();ok('back-ruby' in page.evaluate('TrojkeDemo.getProfile().purchasedSkins') and not page.locator('#skinPreviewDialog').is_visible(),f'{w} existing purchase works separately');page.locator('[data-skin-preview=ruby]').click();ok(page.locator('#skinPreviewStatus').inner_text()=='Naudoji',f'{w} equipped status');page.click('#skinPreviewClose');ok(not err,f'{w} no JS errors {err}');ctx.close()
 b.close()
print('ALL PASSED',count)
