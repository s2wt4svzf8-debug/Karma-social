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
# Instrument the native browser source start, not a mock AudioContext.
html=html.replace('<head>', '<head><script>window.__audioStarts=[];window.__audioStops=0;const sp=AudioBufferSourceNode.prototype.stop;AudioBufferSourceNode.prototype.stop=function(...args){window.__audioStops++;return sp.apply(this,args);};const st=AudioBufferSourceNode.prototype.start;AudioBufferSourceNode.prototype.start=function(...args){const result=st.apply(this,args);window.__audioStarts.push({state:this.context.state,peak:this.buffer.getChannelData(0).reduce((a,v)=>Math.max(a,Math.abs(v)),0),at:args[0],length:this.buffer.duration});return result;};</script>',1)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=chromium_path(),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
 ctx=b.new_context(viewport={'width':402,'height':874},is_mobile=True,has_touch=True);page=ctx.new_page();err=[];page.on('pageerror',lambda e:err.append(str(e)));page.set_content(html,wait_until='domcontentloaded');page.click('#settings');assert page.get_by_role('button',name='Patikrinti kortos garsą').count()==0;assert page.locator('#kxSound').is_visible();print('PASS Test sound button removed; sound setting retained')
 page.locator('#kxSound').uncheck();page.click('#saveSettings');assert not page.evaluate('KarmaExperience.get().sound');print('PASS Sound toggle still persists')
 page.click('#settings');page.locator('#kxSound').check();page.click('#saveSettings');n=page.evaluate('window.__audioStarts.length');page.click('#quick');page.click('#quickFree');page.wait_for_function(f'window.__audioStarts.length>{n}');assert page.evaluate('window.__audioStarts.every(x=>x.state==="running"&&x.peak>0.1)');print('PASS Real quick-game deal starts native audio')
 # Capture requests from the actual offline game code alongside native Web Audio starts.
 page.evaluate("""()=>{window.__kinds=[];const x=window.KarmaExperience,play=x.play;x.play=function(k,...args){window.__kinds.push(k);return play(k,...args)};}""")
 page.wait_for_timeout(350)
 def restart(animations=True, deck=True, rank='K', pile=False):
  page.evaluate("""({animations,deck,rank,pile})=>{const d=window.TrojkeDemo;d.settings.animations=animations;d.settings.refill=true;d.settings.players=2;d.newGame({mode:'free'});const g=d.getState();const card=(r,s)=>({r,s,id:r+s});g.players[0].hand=[card(rank,'♠'),card('7','♥'),card('8','♦')];g.deck=deck?[card('9','♣'),card('6','♣')]:[];g.pile=pile?[card('5','♠')]:[];d.render();}""",dict(animations=animations,deck=deck,rank=rank,pile=pile))
  page.wait_for_function('!TrojkeDemo.getAnimationState().busy',timeout=6500)
  page.evaluate('window.__kinds=[];window.__audioStarts=[]')
 def kinds():return page.evaluate('window.__kinds')
 def starts():return page.evaluate('window.__audioStarts')
 page.evaluate("window.__kinds=[];window.TrojkeDemo.newGame({mode:'free'})")
 assert kinds()==['dealFull3'],kinds();print('PASS Only the three-seat deal plays on game start')
 restart();page.locator('#hand [data-index="0"]').click();assert kinds()==[];print('PASS Card selection is silent')
 page.click('#play');assert kinds()==['card','draw'],kinds();a=starts();assert len(a)==1 and a[0]['peak']>=.30 and .07<a[0]['length']<.10,a;print('PASS Actual animated throw and refill: draw only, no table impact')
 assert page.evaluate('window.TrojkeDemo.getState().deck.length')==1;print('PASS Draw matches real deck decrease')
 page.wait_for_timeout(850)
 restart(animations=False,deck=False);page.locator('#hand [data-index="0"]').click();page.click('#play');assert kinds()==['card'],kinds();assert len(starts())==1;print('PASS Empty deck: one throw, no imaginary draw')
 restart(animations=False,pile=True);page.click('#pickup');assert kinds()==['pickup'],kinds();assert len(starts())==1;print('PASS Taking pile is separate, no throw')
 restart(animations=False,rank='3',pile=True);page.locator('#hand [data-index="0"]').click();page.click('#play');assert kinds()==['three'],kinds();page.wait_for_function("window.__kinds.includes('draw')",timeout=3000);assert kinds()==['three','pickup','draw'],kinds();assert len(starts())==2;print('PASS Actual special three: pickup and refill, no impact')
 restart(animations=False,rank='10',pile=True);page.locator('#hand [data-index="0"]').click();page.click('#play');assert kinds()==['ten','draw'],kinds();page.wait_for_function("window.__kinds.includes('burn')",timeout=3000);assert kinds()==['ten','draw','burn'],kinds();assert len(starts())==2;print('PASS Actual ten has refill and actual burn, no impact')
 restart();page.locator('#hand [data-index="0"]').click();page.click('#play');before=page.evaluate('window.__audioStops');page.click('#back');assert page.locator('#menu').evaluate("el=>el.classList.contains('on')") and page.evaluate('window.__audioStops')>before;print('PASS Returning to menu during flight cancels game and scheduled audio')
 assert not err,err;print('PASS No uncaught browser errors');b.close()
print('ALL PASSED 13')
