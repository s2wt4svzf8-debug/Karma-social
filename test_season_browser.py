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
  ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,device_scale_factor=1);page=ctx.new_page();err=[];page.on('pageerror',lambda e:err.append(str(e)));page.set_content(html,wait_until='domcontentloaded');page.wait_for_function('window.KarmaAccounts?.ready()');page.click('#multiplayer');page.click('#onlineRankedMode');ok(page.locator('#kcSeasonOpen').is_visible(),'Season entry accessible '+str(w));page.click('#kcSeasonOpen');ok(page.locator('#kcDialog').is_visible() and 'Prisijunk' in page.locator('#kcContent').inner_text(),'Guest login gate '+str(w));page.click('#kcClose');
  page.evaluate("""()=>{window.KarmaAccounts.active=()=>true;window.KarmaAccounts.receive=a=>{window.__claimed=a.wallet.bank===30000};window.fetch=async (url,opt)=>{const b=JSON.parse(opt.body);const s=b.season||'2027-01';if(b.op==='season_claim')return {ok:true,json:async()=>({account:{wallet:{bank:30000}}})};const me={id:'a',name:'Test',avatar:'🃏',frame:'classic',level:2,rp:450,rankPlayed:20,rankWins:15,rank:'gold',position:1};return {ok:true,json:async()=>({season:s,current:'2027-01',past:['2026-12'],endAt:'2027-02-01T00:00:00+00:00',me,items:[me],total:1,eligible:s==='2026-12',claimed:!!window.__claimed})}}}""")
  page.click('#kcSeasonOpen');page.locator('#kcContent select').wait_for();ok('2027-01' in page.locator('#kcContent').inner_text(),'Current season visible '+str(w));ok(page.locator('#kcContent').evaluate('(e)=>e.scrollWidth<=e.clientWidth+1'),'No horizontal overflow '+str(w));page.locator('#kcContent select').select_option('2026-12');page.get_by_role('button',name='Atsiimti apdovanojimą').wait_for();page.get_by_role('button',name='Atsiimti apdovanojimą').click();page.get_by_text('Atlygis atsiimtas').wait_for();ok(page.evaluate('window.__claimed===true'),'Archived season reward and account refresh '+str(w));ok(not err,'No uncaught errors '+str(w)+str(err));ctx.close()
 b.close()
print('ALL PASSED',count)
