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
 p=b.new_page(viewport={'width':402,'height':874},is_mobile=True,has_touch=True);err=[];p.on('pageerror',lambda e:err.append(str(e)));p.set_content(html,wait_until='domcontentloaded');p.click('#quick');p.click('#quickFree')
 ok(p.locator('.karmaDealCard').count()==27,'27 opening deal flights, 3 players')
 ok(p.evaluate('TrojkeDemo.getAnimationState().busy && !TrojkeDemo.getTurnClock()'),'Initial deal pauses clock and locks moves')
 ok(p.locator('#myTable .back').first.evaluate('e=>Number(getComputedStyle(e).opacity)')==0,'Undealt cards invisible before landing')
 p.wait_for_function("!TrojkeDemo.getAnimationState().busy",timeout=5000)
 ok(p.evaluate('TrojkeDemo.getTurnClock().remainingMs>9500'),'Complete ten-second first turn after deal')
 ok(p.locator('.karmaDealLayer').count()==0,'Deal cleanup leaves no temporary cards')
 ok(p.locator('#hand.karmaFanHand .playing').count()==3,'New fan hand contains exact three cards')
 p.evaluate('''()=>{const d=TrojkeDemo,g=d.getState();g.players[0].hand=[['6','♣'],['8','♣'],['J','♦'],['Q','♠'],['K','♥'],['A','♠']].map(([r,s])=>({r,s,id:r+s}));d.render();}''');p.wait_for_timeout(250)
 p.screenshot()
 ok(p.locator('#hand .playing').count()==6,'Six-card layout')
 ok(p.locator('#hand .playing').first.evaluate('e=>getComputedStyle(e).transform')!='none','Actual angled card')
 boxes=p.locator('#hand .playing').evaluate_all('es=>es.map(e=>{let r=e.getBoundingClientRect();return [r.left,r.right,r.top]})');ok(boxes[0][1]>boxes[1][0],'Cards overlap')
 n=p.locator('#hand .playing').last;n.click();p.wait_for_timeout(220);ok(n.evaluate('e=>e.classList.contains("selected")'),'Tap selects fan card');ok(n.bounding_box()['y']<boxes[-1][2]-7,'Selected card lifts up')
 p.evaluate('''()=>{const d=TrojkeDemo,g=d.getState();g.players[0].hand=Array.from({length:22},(_,i)=>({r:String(i),s:'♣',id:String(i)}));d.render();}''');ok(p.locator('#hand .playing').count()==22 and p.locator('#hand').evaluate('e=>e.scrollWidth<=e.clientWidth && e.dataset.scrollable==="false"'),'Large hand fully fits without scroll');p.click('#openHand');ok(p.locator('#handGrid .playing').count()==22,'Full-hand drawer retains all cards');p.evaluate('TrojkeDemo.closeHand()')
 p.evaluate('TrojkeDemo.newGame()');ok(p.locator('.karmaDealCard').count()==27,'Restart starts fresh dealing');p.click('#game .gamehdr button:first-child');p.wait_for_timeout(2200);ok(p.locator('.karmaDealLayer').count()==0 and p.locator('#menu').is_visible(),'Leaving cancels pending deal')
 p.evaluate('''()=>{let cs=['4','6','8'].map(r=>({r,s:'♠',id:r+'♠'}));window.__packet={type:'state',version:'1.1.0-rc2',phase:'playing',matchId:'intro-test',code:'TEST28',you:0,turn:0,players:[{name:'Tu',avatar:'🃏',hand:cs,handCount:3,up:cs,down:[true,true,true],out:false,connected:true,credits:10},{name:'Bot',avatar:'🦊',handCount:3,up:cs,down:[true,true,true],out:false,connected:true}],rules:{max:2,timer:10,equal:true,solo:true,ranked:false},order:[],moves:0,pile:[],lastCards:[],deckCount:34,introUntil:Date.now()+3800,deadline:Date.now()+13800,now:Date.now()};__testPacket(__packet);}''')
 ok(p.locator('.karmaDealCard').count()==18,'Online fresh match animates both seats');ok(p.locator('#onlineClockWrap').is_hidden(),'Online timer hidden while dealing')
 p.evaluate('__testPacket(__packet)');ok(p.locator('.karmaDealLayer').count()==1,'Repeated online state does not duplicate deal')
 p.wait_for_function("!document.querySelector('#onlineClockWrap').hidden",timeout=5500);ok(int(p.locator('#onlineClockSeconds').inner_text())>=9,'Online receives full first-turn time')
 ok(p.locator('#onlineHand.karmaFanHand .playing').count()==3,'Online fan layout applies')
 p.evaluate('''()=>{const hand=Array.from({length:32},(_,i)=>({r:['4','5','6','7','8','9','10','J','Q','K','A','2','3'][i%13],s:['♣','♦','♥','♠'][Math.floor(i/13)],id:String(i)}));__packet.players[0].hand=hand;__packet.players[0].handCount=hand.length;__packet.moves=1;__packet.introUntil=0;__packet.now=Date.now();__packet.deadline=Date.now()+10000;__testPacket(__packet);}''');p.wait_for_timeout(350)
 ok(p.locator('#onlineHand .playing').count()==32 and p.locator('#onlineHand').evaluate('e=>e.dataset.scrollable==="false" && e.scrollWidth<=e.clientWidth'),'Online 32-card tray has no scroll')
 ok(p.locator('#onlineHand .playing').evaluate_all('es=>es.every(e=>{let r=e.getBoundingClientRect(),h=e.parentElement.getBoundingClientRect();return r.top>=h.top-1&&r.bottom<=h.bottom+1&&r.left>=h.left-1&&r.right<=h.right+1})'),'Online large hand stays in tray')
 p.screenshot()
 ok(not err,f'No browser errors: {err}');b.close()
print('ALL PASSED',count)
