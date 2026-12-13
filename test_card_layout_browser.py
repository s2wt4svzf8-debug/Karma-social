"""Mobile-sized Chromium tests for 1.1.0-rc2. Online packets use a deterministic fixture."""
import re, json,base64,mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_support import chromium_path
root=Path(__file__).resolve().parent/'public';html=(root/'index.html').read_text()
def src(m):
 f=root/m.group(1).split('?')[0].lstrip('./');data=f.read_text() if f.name!='karma-config.js' else 'window.KARMA_SERVER_URL="https://example.invalid";window.KARMA_ACCOUNTS_HOSTED=false;window.KARMA_LOCAL_PREVIEW=true;'
 if f.name=='online.js':data=re.sub(r'window\.TrojkeOnline\s*=','window.__testPacket=onMessage;window.TrojkeOnline=',data,count=1)
 return '<script>'+data.replace('</script','<\\/script')+'</script>'
html=re.sub(r'<script src="([^\"]+)"></script>',src,html)
html=re.sub(r'<link rel="stylesheet" href="([^\"]+)">',lambda m:'<style>'+(root/m.group(1).split('?')[0].lstrip('./')).read_text()+'</style>',html)
cache={}
def uri(m):
 name=m.group(1);f=root/name
 if not f.exists():return m.group(0)
 if name not in cache:cache[name]='data:'+mimetypes.guess_type(name)[0]+';base64,'+base64.b64encode(f.read_bytes()).decode()
 return cache[name]
html=re.sub(r'\./(assets/[\w/.-]+\.svg|karma-jokers\.png|icon-\d+\.png)',uri,html)
html=html.replace('<head>','<head><script>window.__storage={};Object.defineProperty(window,"localStorage",{value:{getItem:k=>window.__storage[k]??null,setItem:(k,v)=>window.__storage[k]=String(v),removeItem:k=>delete window.__storage[k]}});window.__audio=[];const st=AudioBufferSourceNode.prototype.start;AudioBufferSourceNode.prototype.start=function(...args){window.__audio.push(this.buffer.duration);return st.apply(this,args);};</script>',1)
count=0
def ok(cond,label):
 global count
 assert cond,label;count+=1;print('PASS',label,flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=chromium_path(),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
 for width,height,seats in [(320,640,2),(390,700,4),(430,932,4)]:
  p=b.new_page(viewport={'width':width,'height':height},is_mobile=True,has_touch=True);err=[];p.on('pageerror',lambda e:err.append(str(e)));p.set_content(html,wait_until='domcontentloaded');p.evaluate(f'TrojkeDemo.settings.players={seats}');p.click('#quick');p.click('#quickFree');ok(p.locator('.karmaDealCard').count()==seats*9,f'{width}×{height}, {seats} players: all opening cards animate');p.wait_for_function("!TrojkeDemo.getAnimationState().busy",timeout=5000)
  p.evaluate('''()=>{let g=TrojkeDemo.getState();g.players[0].hand=Array.from({length:6},(_,i)=>({r:String(i+4),s:'♣',id:String(i+4)+'♣'}));TrojkeDemo.render();}''');p.wait_for_timeout(240)
  ok(p.locator('#hand .playing').evaluate_all('es=>es.every(e=>{let r=e.getBoundingClientRect(),h=e.parentElement.getBoundingClientRect();return r.top>=h.top-1&&r.bottom<=h.bottom+1&&r.left>=h.left-1&&r.right<=h.right+1})'),f'{width}×{height} fan fully inside hand')
  initial=p.locator('#hand').bounding_box()['height'];small=p.locator('#hand .playing').first.evaluate('e=>e.offsetWidth')
  for n in (10,16,22,32,48,52):
   p.evaluate('''n=>{let g=TrojkeDemo.getState();g.players[0].hand=Array.from({length:n},(_,i)=>({r:['4','5','6','7','8','9','10','J','Q','K','A','2','3'][i%13],s:['♣','♦','♥','♠'][Math.floor(i/13)],id:String(i)}));TrojkeDemo.render();}''',n);p.wait_for_timeout(230)
   ok(p.locator('#hand .playing').count()==n and p.locator('#hand').evaluate('e=>e.dataset.scrollable==="false" && e.scrollWidth<=e.clientWidth && e.scrollLeft===0'),f'{width}, {n} cards: all present, no horizontal scroll')
   ok(p.locator('#hand .playing').evaluate_all('es=>es.every(e=>{let r=e.getBoundingClientRect(),h=e.parentElement.getBoundingClientRect();return r.top>=h.top-1&&r.bottom<=h.bottom+1&&r.left>=h.left-1&&r.right<=h.right+1})'),f'{width}, {n} cards: bounds fit')
   ok(abs(p.locator('#hand').bounding_box()['height']-initial)<1 and p.locator('#hand .playing').first.evaluate('e=>e.offsetWidth')<small,f'{width}, {n} cards: same tray, smaller cards')
  ok(p.locator('#play').bounding_box()['y']+p.locator('#play').bounding_box()['height']<=height,f'{width}×{height} play button visible');ok(not err,f'No errors at {width}');p.close()
 p=b.new_page(viewport={'width':402,'height':874},reduced_motion='reduce');p.set_content(html,wait_until='domcontentloaded');p.click('#quick');p.click('#quickFree');ok(p.locator('.karmaDealLayer').count()==0 and p.evaluate('!!TrojkeDemo.getTurnClock()'),'Reduced motion skips opening animation');p.close()
 p=b.new_page(viewport={'width':402,'height':874});p.set_content(html,wait_until='domcontentloaded');p.evaluate('TrojkeDemo.settings.animations=false');p.click('#quick');p.click('#quickFree');ok(p.locator('.karmaDealLayer').count()==0 and p.evaluate('!!TrojkeDemo.getTurnClock()'),'Disabled animations honored');b.close()
print('ALL PASSED',count)
