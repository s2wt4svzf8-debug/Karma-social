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
 p.evaluate('''()=>{window.__kinds=[];const play=KarmaExperience.play;KarmaExperience.play=(k,...args)=>{window.__kinds.push(k);return play(k,...args)};window.__setup=(rank='K',turn=0,animations=true)=>{const d=TrojkeDemo;d.settings.animations=false;d.settings.players=2;d.newGame({mode:'free'});d.settings.animations=animations;const g=d.getState(),c=(r,s)=>({r,s,id:r+s});g.deck=[];g.pile=[c('5','♠')];g.turn=turn;g.players.forEach((v,i)=>{v.hand=[];v.up=[null,null,null];v.down=[i===turn?c(rank,'♥'):c('8','♦'),null,null];v.out=false;});d.render();document.querySelector('.app').dataset.cardSkin='jade-dragon';};}''')
 p.evaluate('__setup()');n=p.locator('#myTable [data-zone=down]');box=n.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
 bg=n.evaluate('e=>getComputedStyle(e).backgroundImage');p.mouse.move(x,y);p.mouse.down();p.mouse.move(x,y-30,steps=4);p.wait_for_timeout(50)
 ok(p.locator('.karmaDragGhost').count()==1,'Face-down drag ghost created');ok(p.locator('.karmaDragGhost').evaluate('e=>getComputedStyle(e).backgroundImage')==bg and 'svg' in bg,'Ghost preserves exact equipped SVG skin');p.mouse.up();p.wait_for_timeout(100)
 p.evaluate('__setup()');p.evaluate("TrojkeDemo.play(0,'down',0)");ok(not p.locator('#modal').is_visible(),'Final hidden discard does not immediately show results');p.wait_for_timeout(470)
 ok('K♥' in p.locator('#pile .playing').last.inner_text() and not p.locator('#modal').is_visible(),'Winning final hidden card visible face-up before results');p.wait_for_function("document.querySelector('#modal').classList.contains('visible')",timeout=2500);ok('PERGALĖ' in p.locator('#modal').inner_text(),'Win result after reveal')
 p.evaluate('__setup("Q",1)');p.evaluate("TrojkeDemo.play(1,'down',0)");p.wait_for_timeout(470);ok('Q♥' in p.locator('#pile .playing').last.inner_text() and not p.locator('#modal').is_visible(),'Losing opponent final card visible before results');p.wait_for_function("document.querySelector('#modal').classList.contains('visible')",timeout=2500);ok('2 VIETA' in p.locator('#modal').inner_text(),'Loss result after reveal')
 p.evaluate('__setup("10")');p.evaluate("TrojkeDemo.play(0,'down',0)");p.wait_for_timeout(1700);ok('10♥' in p.locator('#pile .playing').last.inner_text() and not p.locator('#modal').is_visible(),'Final burning ten remains visible before modal');p.wait_for_function("document.querySelector('#modal').classList.contains('visible')",timeout=2500)
 p.evaluate('__setup("K",0,false)');p.evaluate("TrojkeDemo.play(0,'down',0)");ok('K♥' in p.locator('#pile .playing').last.inner_text() and not p.locator('#modal').is_visible(),'Final reveal even with animations off');p.evaluate('__setup()');p.wait_for_timeout(1050);ok(not p.locator('#modal').is_visible(),'Restart invalidates pending result')
 p.evaluate('window.__kinds=[];window.__audio=[]');p.wait_for_function("window.__kinds.includes('timeWarning')",timeout=6500);p.wait_for_timeout(500);ok(p.evaluate("window.__kinds.filter(k=>k==='timeWarning').length") ==1,'One warning at five seconds on own turn');ok(p.evaluate('window.__audio.some(d=>d>.73&&d<.74)'),'Warning plays audible native Web Audio buffer');p.evaluate('TrojkeDemo.render()');p.wait_for_timeout(1000);ok(p.evaluate("window.__kinds.filter(k=>k==='timeWarning').length") ==1,'Rendering does not repeat warning')
 p.evaluate('''()=>{window.__packet={type:'state',version:'1.1.0-rc2',phase:'playing',matchId:'test-final',code:'TEST27',you:0,turn:0,players:[{name:'Tu',avatar:'🃏',hand:[],handCount:0,up:[null,null,null],down:[true,null,null],out:false,connected:true,credits:10},{name:'Bot',avatar:'🦊',handCount:0,up:[null,null,null],down:[true,null,null],out:false,connected:true}],rules:{max:2,timer:10,equal:true,solo:true,ranked:false},order:[],moves:80,pile:[{r:'5',s:'♠',id:'5♠'}],lastCards:[],deckCount:0,deadline:Date.now()+4800,now:Date.now()};window.__kinds=[];__testPacket(__packet);}''')
 p.wait_for_function("window.__kinds.includes('timeWarning')",timeout=2000);p.wait_for_timeout(300);ok(p.evaluate("window.__kinds.filter(k=>k==='timeWarning').length") ==1,'Online own-turn warning once')
 p.evaluate('''()=>{window.__final={...__packet,phase:'finished',moves:81,order:[1,0],pile:[],lastCards:[{r:'10',s:'♣',id:'10♣'}],deadline:0,now:Date.now()};__testPacket(__final);}''');ok(p.locator('#onlineEnd').is_hidden() and '10♣' in p.locator('#onlinePile').inner_text(),'Online final burned card displayed before result');p.evaluate('__testPacket(__final)');ok(p.locator('#onlineEnd').is_hidden(),'Repeated finish packet does not skip reveal');p.wait_for_function("!document.querySelector('#onlineEnd').hidden",timeout=3000);ok('2 VIETA' in p.locator('#onlineEnd').inner_text(),'Online result displayed after reveal')
 ok(not err,f'No browser errors: {err}');b.close()
print('ALL PASSED',count)
