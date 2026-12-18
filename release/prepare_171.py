"""KARMA 1.7.1. Avoid work outside the visible screen and redundant DB round trips."""
from pathlib import Path
import gzip, re, shutil, subprocess
pub=Path('public')
def edit(path,old,new):
    p=Path(path)
    s=p.read_text()
    if s.count(old)!=1:raise RuntimeError((str(p),old[:70],s.count(old)))
    p.write_text(s.replace(old,new))
def block(path,start,end,new):
    s=Path(path).read_text()
    i=s.index(start)
    edit(path,s[i:s.index(end,i)],new)

for p in (Path('app.py'),pub/'index.html',pub/'online.js',pub/'karma-config.js',pub/'sw.js'):
    assert '1.7.0' in p.read_text()
    p.write_text(p.read_text().replace('1.7.0','1.7.1').replace('karma-v170','karma-v171'))

# One statement for the authenticated account, current day and owner flag. No cached authorization.
edit('accounts.py','    if not r:\n        return None\n    return dict(\n        id=r[0],','''    return account_from_row(r,day)

def account_from_row(r,day):
    if not r:
        return None
    return dict(
        id=r[0],''')
block('accounts.py','    uid=identity(request)\n    data={"account":user(uid)',"    data['checkout']",'''    import account_mail, commerce
    day=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    token=request.cookies.get(COOKIE,"")
    row=None
    if re.fullmatch(r"[A-Za-z0-9_-]{43}",token):
        row=DB.execute("""
            SELECT u.id,u.email,u.external_id,u.profile,u.bank,u.credits,u.password IS NOT NULL,d.state,o.user_id
            FROM karma_sessions s JOIN karma_users u ON u.id=s.user_id
            LEFT JOIN karma_daily d ON d.user_id=u.id AND d.day=?
            LEFT JOIN karma_owner o ON o.slot=1 AND o.user_id=u.id
            WHERE s.digest=? AND s.expires>?""",(day,digest(token),int(time.time()))).fetchone()
    uid=row[0] if row else None
    owner=bool(row and row[8]==uid)
    data={"account":account_from_row(row,day),"providers":sorted(PROVIDERS)}
    mail=account_mail.config(uid)
    if mail:data["emailRecovery"]=mail
''')
# Move the only identity query after request parsing. No await between authentication and action.
edit('rewards.py','    ac.guard(request)\n    uid = ac.identity(request)', '''    ac.guard(request)
    try:
        b=await request.json()
        if not isinstance(b,dict):raise ValueError()
    except (ValueError,TypeError):
        return ac.fail("Netinkama užklausa.")
    uid = ac.identity(request)''')
edit('rewards.py','        b = await request.json()\n        if ac.identity(request)!=uid:return ac.fail("Prisijunk iš naujo.",401)\n','')
block('rewards.py','    row=db.execute("SELECT r.last_day','    idx=idx or 0','''    row=db.execute("""
        SELECT r.last_day,r.next_index,u.profile,
            (SELECT count FROM karma_ad_claims WHERE user_id=u.id AND day=? AND kind='bank'),
            (SELECT count FROM karma_ad_claims WHERE user_id=u.id AND day=? AND kind='credits'),
            (SELECT count FROM karma_ad_claims WHERE user_id=u.id AND day=? AND kind='double')
        FROM karma_users u LEFT JOIN karma_login_rewards r ON u.id=r.user_id WHERE u.id=?""",
        (today,today,today,uid)).fetchone()
    last,idx,profile,bank,credits,double=row or ('',0,'{}',0,0,0)
''')
block('rewards.py','    counts = dict.fromkeys(LIMITS','    return dict(\n        day=today','''    counts=dict(bank=bank or 0,credits=credits or 0,double=double or 0)
''')
# Player code reads need no second full account response.
edit('redeem.py','        return ac.respond({"state": state(uid), "account": ac.user(uid)})','''        if op=="state" and b.get("compact") is True:
            return ac.respond({"state":state(uid)})
        return ac.respond({"state": state(uid), "account": ac.user(uid)})''')
# Only cache immutable release URLs. Home and the worker still revalidate.
edit('app.py','            return web.FileResponse(PUBLIC / filename)','''            immutable=filename.endswith((".js",".css")) and filename!="sw.js" and request.query.get("v")==VERSION
            headers={"Cache-Control":"public, max-age=31536000, immutable"} if immutable else {"Cache-Control":"no-cache"}
            return web.FileResponse(PUBLIC / filename,headers=headers)''')
edit(pub/'sw.js',r'/(emotes|cases)\//',r'/(emotes|cases|cards|tables|avatars)\//')
# Use the HTTP cache for versioned resources that the page just fetched.
edit(pub/'sw.js',"{ cache: 'reload' }","{ cache: p.includes('?v=1.7.1') ? 'default' : 'reload' }")
g=pub/'game.js'
# Hidden inline SVG art is built once on first use, not on every shop/profile open.
line=next(x for x in g.read_text().splitlines() if 'id="profileAvatarPicker" hidden' in x)
a=line.index('hidden>')+7
inner=line[a:-6]
assert inner.endswith('level)}') and 'PROFILE_AVATARS.map' in inner
edit(g,line,line[:a]+'</div>')
edit(g,'    picker.hidden = !opened;\n    if (opened) {','''    const first=opened && !picker.firstElementChild;
    if(first){
      const p=playerProfile,lv=levelInfo(p.xp);
      picker.innerHTML=`'''+inner+'''`;
    }
    picker.hidden = !opened;
    if (opened) {''')
edit(g,"      const grid = picker.querySelector('.profileFrameGrid');","      const grid = !first && picker.querySelector('.profileFrameGrid');")
edit(g,"      const titleRows = COLLECTION_TITLES.filter((t) => !inventory || collectionTitleOwned(t.id, p))","      const titleRows = !inventory ? '' : COLLECTION_TITLES.filter((t) => collectionTitleOwned(t.id, p))")
edit(g,"      const packPanel =\n","      const packPanel = collectionTab!=='packs'||inventory ? '' :\n")
edit(g,"    const timer = document.querySelector('[data-collection-timer]');","""    if(document.hidden||profileTab!=='shop'||!el('modal').classList.contains('visible'))return;
    const timer = el('modalBody').querySelector('[data-collection-timer]');""")
edit(g,"    el('clockSeconds').textContent = String(seconds);\n    el('turnClock').hidden = false;","""    if(remaining>0 && turnClockState.lastSecond===seconds && !el('turnClock').hidden)return;
    turnClockState.lastSecond=seconds;
    el('clockSeconds').textContent = String(seconds);
    if(el('turnClock').hidden)el('turnClock').hidden=false;""")
edit(g,'turnClockTick = setInterval(paintTurnClock, 100);','turnClockTick = setInterval(paintTurnClock, 200);')
edit(g,"    app.dataset.cardSkin = c.back;\n    app.dataset.tableSkin = c.table;","""    if(app.dataset.cardSkin!==c.back)app.dataset.cardSkin=c.back;
    if(app.dataset.tableSkin!==c.table)app.dataset.tableSkin=c.table;""")
edit(g,"    if (mini) mini.dataset.frame = c.frame;","    if (mini && mini.dataset.frame!==c.frame) mini.dataset.frame = c.frame;")
edit(g,"    el('miniName').textContent = playerProfile.name;","    if(el('miniName').textContent!==playerProfile.name)el('miniName').textContent=playerProfile.name;")
edit(g,"    el('miniLevel').innerHTML = `${info.level} LYGIS<br>${info.remaining} / ${info.need} XP`;","""    if(el('miniLevel').dataset.xp!==String(playerProfile.xp)){
      el('miniLevel').innerHTML = `${info.level} LYGIS<br>${info.remaining} / ${info.need} XP`;
      el('miniLevel').dataset.xp=String(playerProfile.xp);
    }""")
edit(g,"      collectionTab = btn.dataset.collectionTab;","""      if(collectionTab===btn.dataset.collectionTab && rarityFilter==='all' && profileTab==='shop'
         && !['cases','gifts'].includes(collectionTab)){
        el('modalBody').scrollTop=0;return;
      }
      collectionTab = btn.dataset.collectionTab;""")
# Reuse one measured hand width for legacy table sizing and fan geometry.
fan=pub/'card-experience.js'
edit(fan,"  function layout(h, n) {","  function layout(h, n, measuredWidth) {")
edit(fan,"    h.scrollLeft = 0;\n    const {vars,rows,stacked,compact,slot}=fanGeometry(h.clientWidth,n);","    const {vars,rows,stacked,compact,slot}=fanGeometry(measuredWidth??h.clientWidth,n);")
online=pub/'online.js'
for p,fit,getter,host in [(g,'fitHand','el','hand'),(online,'onlineFitHand','$','onlineHand')]:
    edit(p,'  function '+fit+'(n) {','  function '+fit+'(n, measuredWidth) {')
    edit(p,'Math.max(215, host.clientWidth - 14)','Math.max(215, (measuredWidth??host.clientWidth) - 14)')
    edit(p,"    host.dataset.rows = String(rows);\n    host.dataset.visibleCards = String(n);","""    host.dataset.visibleCards = String(n);
    if(window.KarmaCards?.layout)return false;
    host.dataset.rows = String(rows);""")
edit(g,"    const originalScroll = fitHand(visibleHand.length);\n    const handScrollable = window.KarmaCards?.layout(el('hand'), visibleHand.length) ?? originalScroll;\n    el('hand').scrollLeft = 0;","""    const handWidth=el('hand').clientWidth;
    const originalScroll = fitHand(visibleHand.length,handWidth);
    const handScrollable = window.KarmaCards?.layout(el('hand'), visibleHand.length,handWidth) ?? originalScroll;""")
edit(online,"      onlineFitHand(hand.length);\n      window.KarmaCards?.layout(tray,hand.length);","""      const fanWidth=tray.clientWidth;
      onlineFitHand(hand.length,fanWidth);
      window.KarmaCards?.layout(tray,hand.length,fanWidth);""")
edit(online,"    if (!room || room.phase !== 'playing' || !$('onlineGame').classList.contains('on')) return;\n    if (\n      window.KarmaCards","    if (document.hidden || !room || room.phase !== 'playing' || !$('onlineGame').classList.contains('on')) return;\n    if (\n      window.KarmaCards")
edit(online,"      room = packet;","""      room = packet;
      if(lastPhase!==packet.phase || packet.phase==='lobby')window.KarmaSocial?.syncRoom?.();""")
edit(pub/'gesture.js',"    if(!d||e.pointerId!==d.id)return;\n    if(d.ghost){","""    if(!d||e.pointerId!==d.id)return;
    if(!eligible(d.node)||!d.screen.classList.contains('on')||document.hidden){cleanup();return;}
    if(d.ghost){""")
edit(pub/'gesture.js',"  window.addEventListener('blur',cleanup);","""  window.addEventListener('pagehide',cleanup);
  window.addEventListener('blur',cleanup);""")
# Keep reactions aligned with actual screen changes, no polling of the card table.
s=pub/'social.js'
edit(s,"    if (!active() || busy || document.hidden) return;","    if (!active() || busy || document.hidden || (!d.open && mode())) return;")
edit(s,"    if (!current) document.querySelectorAll('.ksEmojiBubble').forEach(e => e.remove());","")
edit(s,"  setInterval(()=>{if(!document.hidden)syncRoom();}, 200);","""  const screens=new MutationObserver(()=>{
    syncRoom();
    if($('menu').classList.contains('on'))refresh();
  });
  for(const id of ['menu','game','onlineGame','onlineHub']){
    const node=$(id);
    if(node)screens.observe(node,{attributes:true,attributeFilter:['class']});
  }
  window.addEventListener('karma-account-ready',syncRoom);
  document.addEventListener('visibilitychange',syncRoom);""")
edit(g,"  function render() {\n    if (!g) return;","""  let reactionGame, reactionEnded;
  function render() {
    if (!g) return;
    if(reactionGame!==g||reactionEnded!==g.ended){
      reactionGame=g;reactionEnded=g.ended;
      window.KarmaSocial?.syncRoom?.();
    }""")
n=pub/'notifications.js'
block(n,'    badge.hidden = !n;', '    const sig = JSON.stringify([',"""    const count=n>99?'99+':String(n);
    const label=tr('Pranešimai', 'Notifications', 'Уведомления')+' ('+n+')';
    if(badge.hidden!==!n)badge.hidden=!n;
    if(badge.textContent!==count)badge.textContent=count;
    if(bell.getAttribute('aria-label')!==label)bell.setAttribute('aria-label',label);
    if(!d.open)return;
""")
edit(n,'  setInterval(update, 1000);',"""  const visibleUpdate=()=>{
    if(!document.hidden && (d.open || $('menu')?.classList.contains('on')))update();
  };
  document.addEventListener('visibilitychange',visibleUpdate);
  window.addEventListener('karma-account-ready',visibleUpdate);
  const menu=$('menu');
  if(menu)new MutationObserver(visibleUpdate).observe(menu,{attributes:true,attributeFilter:['class']});
  setInterval(visibleUpdate,10000);""")
pa=pub/'pass.js'
edit(pa,"    $('kpMini').textContent = `${Math.floor(p.xp / C.step)} / 30`;","""    const level=Math.floor(p.xp/C.step)+' / 30';
    if($('kpMini').textContent!==level)$('kpMini').textContent=level;""")
block(pa,"  setInterval(() => {\n    paint();","})();","""  let lastSeason=season();
  function checkSeason(){
    if(document.hidden||season()===lastSeason)return;
    lastSeason=season();paint();
    if(dialog.open && lastSeason!==Number(body.dataset.season))render(true);
  }
  document.addEventListener('visibilitychange',checkSeason);
  setInterval(checkSeason,15000);
""")
nav=pub/'navigation.js'
edit(nav,'    nav.hidden = !allowed;', '    if(nav.hidden!==!allowed)nav.hidden=!allowed;')
edit(nav,"    nav.setAttribute('aria-label', labels.navigation);","    if(nav.getAttribute('aria-label')!==labels.navigation)nav.setAttribute('aria-label',labels.navigation);")
block(nav,"      b.querySelector('.navLabel').textContent", "    }\n  }\n  function closePanel", """      const label=b.querySelector('.navLabel');
      if(label.textContent!==labels[dest])label.textContent=labels[dest];
      if(dest===current){
        if(b.getAttribute('aria-current')!=='page')b.setAttribute('aria-current','page');
      }else if(b.hasAttribute('aria-current'))b.removeAttribute('aria-current');
""")
i=pub/'i18n.js'
edit(i,'  function translateAttrs(el) {',"""  function translateAttrs(el) {
    if(!el.hasAttribute('title')&&!el.hasAttribute('aria-label')&&!el.hasAttribute('placeholder'))return;""")
edit(i,"    apply();\n    window.KarmaI18n", "    if(lang==='lt')syncControl();else apply();\n    window.KarmaI18n")
with (pub/'accounts.css').open('a') as f:
    f.write("""
#menu button,dialog button,#modal button,#karmaBottomNav button{touch-action:manipulation}
#modalBody,.kaDialog,.publicRoomsOverlay{overscroll-behavior:contain}
@media (hover:none) and (pointer:coarse){
  .kaDialog::backdrop,#kcCasesDialog::backdrop,#skinPreviewDialog::backdrop{backdrop-filter:none;background:#030b14e6}
  .handShade,.privateReveal,.publicRoomsOverlay,.powerOverlay{backdrop-filter:none;background-color:#06121cf2}
}
""")
# State requests can be superseded. Writes are never replayed on timeout.
p=pub/'player.js'
block(p,'  async function request(op, data = {}) {','    if (!preview()) throw',"""  let reading=null;
  async function request(op, data = {}, controller=new AbortController()) {
    if (active()) {
      const uid=window.KarmaAccounts.get()?.id;
      const timer=setTimeout(()=>controller.abort(),12000);
      try{
        const r = await fetch('/api/accounts/codes', {
          method: 'POST', credentials: 'same-origin', signal:controller.signal,
          headers: { 'Content-Type': 'application/json' },
          cache: 'no-store',body: JSON.stringify({ op, ...data,compact:op==='state',accountId:uid }),
        });
        const j = await r.json();
        if(uid!==window.KarmaAccounts.get()?.id)throw Error('Prisijunk iš naujo.');
        if (!r.ok) throw Error(j.error || 'Veiksmas nepavyko');
        if(j.account && op!=='state')window.KarmaAccounts.receive(j.account);
        return j.state;
      }catch(e){
        if(e.name==='AbortError')throw Error('Ryšys nutrūko. Patikrink paskyrą.');
        throw e;
      }finally{clearTimeout(timer);}
    }
""")
edit(p,'  async function open(which) {\n    if (busy) return;',"""  function stopReading(){
    if(reading){reading.abort();reading=null;}
  }
  d.addEventListener('close',()=>{if(!d.open)stopReading();});
  async function open(which) {
    if (busy) return;
    stopReading();""")
block(p,"    busy = true;\n    try {\n      state = active()", "  $('kxClose').onclick", """    const current=reading=new AbortController();
    try {
      const response=active()||preview()?await request('state',{},current):{};
      if(current!==reading||!d.open)return;
      state=response;renderCodes();
    } catch (e) {
      if(current!==reading||!d.open)return;
      body.replaceChildren();msg(e.message);
    } finally {
      if(reading===current)reading=null;
    }
  }
""")
a=pub/'accounts.js'
edit(a,'  async function show(tab,note=\'\'){',"""  let summary=null;
  const invalidate=()=>{summary=null;};
  function overview(){
    const uid=api().get()?.id;
    if(!uid||!api().isAdmin())throw Error('Prisijunk iš naujo.');
    if(summary?.uid===uid&&summary.days===days&&performance.now()<summary.until)return summary.pending;
    const entry=summary={uid,days,until:performance.now()+10000};
    entry.pending=send('overview',{days}).catch(e=>{if(summary===entry)invalidate();throw e;});
    return entry.pending;
  }
  async function show(tab,note=''){""")
edit(a,"      const data=await send('overview',{days});","      const data=await overview();")
edit(a,"    const reload=button('↻',()=>show(tab));","    const reload=button('↻',()=>{invalidate();show(tab);});")
edit(a,"  function panel(){","  function panel(){\n    invalidate();")
edit(a,"{enabled,label,buy,balance,panel,session(data){mode=","{enabled,label,buy,balance,panel,invalidate,session(data){invalidate();mode=")
edit(a,'    window.KarmaShop?.balance();','    window.KarmaShop?.invalidate?.();\n    window.KarmaShop?.balance();')
edit(a,"        const r=await send('configure',","        invalidate();\n        const r=await send('configure',")
edit(a,"        a.revision=r.settings.revision;","        invalidate();a.revision=r.settings.revision;")
edit(a,"        const r=await send('simulate',{sku:sel.value,id,season});","""        invalidate();
        const uid=api().get()?.id;
        let r;
        try{r=await send('simulate',{sku:sel.value,id,season});}
        catch(e){
          if(!['AbortError','TypeError','SyntaxError'].includes(e.name)||api().get()?.id!==uid)throw e;
          const receipt=await send('receipt',{id}).catch(()=>null);
          if(receipt?.mode!=='simulation'||receipt.sku!==sel.value||receipt.state!=='paid')throw e;
          r=receipt;
        }""")
# One in-flight read for identical ranking views. Never retain a completed answer.
c=pub/'competitive.js'
edit(c,"  async function load() {","""  const pendingViews=new Map();
  function readView(uid){
    const key=JSON.stringify([uid,view,target,selectedSeason]);
    if(!pendingViews.has(key)){
      pendingViews.set(key,api(view,target,selectedSeason).finally(()=>pendingViews.delete(key)));
    }
    return pendingViews.get(key);
  }
  async function load() {""")
edit(c,"      const data = await api(view, target, selectedSeason);\n      if (key !== seq || !d.open) return;","""      const uid=window.KarmaAccounts.get()?.id;
      const data=await readView(uid);
      if (key !== seq || !d.open || uid!==window.KarmaAccounts.get()?.id) return;""")
edit(c,"  d.addEventListener('close', () => seq++);","  d.addEventListener('close', () => {if(!d.open)seq++;});")
for p,fit,getter,host in [(g,'fitHand','el','hand'),(online,'onlineFitHand','$','onlineHand')]:
    target=getter+"('"+host+"')"
    edit(p,"      "+fit+"(n);\n      window.KarmaCards?.layout("+target+", n);",
        "      const width="+target+".clientWidth;\n      "+fit+"(n,width);\n      window.KarmaCards?.layout("+target+", n,width);")
    edit(p,"    for (const [key, v] of Object.entries(props)) host.style.setProperty(key, v);",
        "    if(!window.KarmaCards?.layout)for(const [key,v] of Object.entries(props))host.style.setProperty(key,v);")
    edit(p,"    host.dataset.visibleCards = String(n);","    if(host.dataset.visibleCards!==String(n))host.dataset.visibleCards=String(n);")
# A rotation or keyboard resize can fire many times before the next browser paint.
edit(g,"  window.addEventListener('resize', () => {\n    if (g && el('game').classList.contains('on')", """  let fitFrame=0;
  window.addEventListener('resize', () => {
    if(!fitFrame&&g&&el('game').classList.contains('on'))fitFrame=requestAnimationFrame(resizeHand);
  });
  function resizeHand(){
    fitFrame=0;
    if (g && el('game').classList.contains('on')""")
edit(g,"      window.KarmaCards?.layout(el('hand'), n,width);\n    }\n  });","      window.KarmaCards?.layout(el('hand'), n,width);\n    }\n  }")
edit(g,"    if(remaining>0 && turnClockState.lastSecond===seconds && !el('turnClock').hidden)return;",
    "    if(remaining>0 && turnClockState.lastSecond===seconds && !el('turnClock').hidden && (seconds>5 || g.turn!==0 || lastWarnedTurn===turnClockState.key))return;")

block('redeem.py','    ac.guard(request)\n    uid = ac.identity(request)', '        op = b.get("op", "state")','''    ac.guard(request)
    try:
        b = await request.json()
        uid = ac.identity(request)
        if not uid:return ac.fail("Prisijunk prie paskyros.",401)
        if not isinstance(b,dict) or b.get('accountId',uid)!=uid:
            return ac.fail("Prisijunk iš naujo.",401)
''')
edit(a,"    $(id).textContent = value;", "    const node=$(id);if(node.textContent!==String(value))node.textContent=value;")
rw=pub/'rewards.js'
edit(rw,"      async function tick() {","      let lastPaint=-1;\n      async function tick() {")
edit(rw,"        progress.style.strokeDashoffset = String(100 * elapsed / duration);","""        if(document.hidden)return;
        progress.style.strokeDashoffset = String(100 * elapsed / duration);
        if(lastPaint===seconds)return;
        lastPaint=seconds;""")

# FileResponse negotiates gzip. No per-request compression on the game event loop.
for f in pub.iterdir():
    if f.suffix in {'.js','.css','.html'} and f.name!='sw.js':
        f.with_suffix(f.suffix+'.gz').write_bytes(gzip.compress(f.read_bytes(),compresslevel=9,mtime=0))
if shutil.which('node'):
    for path in pub.glob('*.js'):subprocess.run(['node','--check',str(path)],check=True)
print('1.7.1 assets ready')
