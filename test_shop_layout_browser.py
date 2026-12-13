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
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=chromium_path(),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
 def ok(x,label):
  global count
  assert x,label;count+=1;print('PASS',label,flush=True)
 for w,h in [(390,844),(402,874),(320,568)]:
  ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1);page=ctx.new_page();err=[];page.on('pageerror',lambda e:err.append(str(e)));page.set_content(html,wait_until='domcontentloaded');page.wait_for_function('window.KarmaAccounts?.ready()',timeout=5000)
  page.click('#karmaShop');page.locator('.collectionBanner').wait_for(timeout=5000)
  for tab in ['back','table','frame','owned','packs','daily']:
   page.locator(f'[data-collection-tab="{tab}"]').click()
   ok(page.locator('#modal .dialog > .collectionTabs').count()==1 and page.locator('#modalBody .collectionTabs').count()==0, f'{w} {tab} navigation outside scroll')
   geom=page.evaluate("""()=>{const h=document.querySelector('#modal .karmaDialogHeader').getBoundingClientRect(),n=document.querySelector('.collectionTabs').getBoundingClientRect(),b=document.querySelector('#modalBody').getBoundingClientRect();return [h.bottom,n.top,n.bottom,b.top]}""")
   ok(abs(geom[0]-geom[1])<1 and abs(geom[2]-geom[3])<1, f'{w} {tab} no gap {geom}')
   before=page.locator('.collectionTabs').bounding_box();page.locator('#modalBody').evaluate('(e)=>e.scrollTop=e.scrollHeight');page.wait_for_timeout(30)
   ok(page.locator('.collectionTabs').bounding_box()==before,f'{w} {tab} navigation fixed during scroll')
   if tab=='back':
    ok(page.locator('.collectionCard').count()==26 and page.locator('#modalBody').evaluate('(e)=>e.scrollTop>0'),f'{w} cards scroll')
    ok(page.evaluate("""()=>{const n=document.querySelector('.collectionTabs').getBoundingClientRect();return [n.top+1,n.bottom-1].every(y=>document.elementFromPoint(n.left+5,y)?.closest('.collectionTabs'))}"""), f'{w} no card hit through navigation')
    if w==402:page.screenshot()
  page.click('#modalCloseX');page.click('#openProfile');ok(page.locator('#modal .dialog > .collectionTabs').count()==0,f'{w} profile has no stale shop navigation')
  ok(not err,f'{w} no JS errors {err}');ctx.close()
 b.close()
print('ALL PASSED',count)
