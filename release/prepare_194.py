"""KARMA 1.9.4. Apply only to the assembled, tested 1.9.3 build."""
import gzip
from pathlib import Path

public = Path('public')

def write(p, data):
    p.write_text(data)
    if p.parent == public and p.name != 'sw.js':
        p.with_suffix(p.suffix + '.gz').write_bytes(gzip.compress(data.encode(), mtime=0))

def change(old, new):
    global s
    if s.count(old) != 1:
        raise ValueError(('1.9.4 anchor mismatch', old[:80]))
    s = s.replace(old, new)

def block(start, end, new):
    a = s.index(start)
    change(s[a:s.index(end,a)],new)

for p in (Path('app.py'), *(public / n for n in ('sw.js','index.html','online.js','karma-config.js'))):
    s = p.read_text()
    assert '1.9.3' in s
    write(p,s.replace('1.9.3','1.9.4').replace('karma-v193','karma-v194'))

# Use the same parent selectors as the local game. Paint immediately on
# turn changes without running the network watchdog from inside playView.
p=public/'online.js'
s=p.read_text()
change('  timer = setInterval(() => {',"""  function paintRoomClock(left) {
    const label=$('onlineClockSeconds'), status=$('onlineStatus').classList;
    if(label.textContent!==String(left))label.textContent=left;
    status.toggle('clockDanger',left<=3);
    status.toggle('clockWarn',left>3 && left<=5);
  }
  function secondsLeft(){
    return Math.max(0,Math.ceil((room.deadline-(Date.now()-offset))/1000));
  }
  timer = setInterval(() => {""")
change("    const left = Math.max(0, Math.ceil((room.deadline - (Date.now() - offset)) / 1000));","    const left = secondsLeft();")
block("    if($('onlineClockSeconds').textContent", "    const key = `${room.code}", "    paintRoomClock(left);\n")
change("    $('onlineEnd').hidden = true;\n    paintThrow();","""    if(!$('onlineClockWrap').hidden && room.deadline)paintRoomClock(secondsLeft());
    else $('onlineStatus').classList.remove('clockDanger','clockWarn');
    $('onlineEnd').hidden = true;
    paintThrow();""")
change("    $('onlineStatus').classList.remove('mine');","    $('onlineStatus').classList.remove('mine','clockDanger','clockWarn');")
write(p,s)

# Single read of the owner's role and that player's referral totals. No
# empty write transaction on reads and no repeated role/profile queries.
p=Path('redeem.py')
s=p.read_text()
block('    r = db.execute("SELECT code FROM karma_codes WHERE owner=', '        items=[', '''    row = db.execute("""
        SELECT c.code,u.profile,o.user_id,r.paid,
               (SELECT COUNT(*) FROM karma_referrals WHERE inviter=u.id),
               (SELECT COALESCE(SUM(paid),0) FROM karma_referrals WHERE inviter=u.id),
               (SELECT COUNT(*) FROM karma_ref_matches WHERE invitee=u.id),
               (SELECT COUNT(*) FROM karma_ref_opponents WHERE invitee=u.id)
        FROM karma_users u
        LEFT JOIN karma_codes c ON c.owner=u.id
        LEFT JOIN karma_owner o ON o.slot=1 AND o.user_id=u.id
        LEFT JOIN karma_referrals r ON r.invitee=u.id
        WHERE u.id=?
    """,(uid,)).fetchone()
    alias,profile,owner,paid,invited,rewarded,progress,opponents=row
    admin=bool(owner and owner==uid)
    return dict(
        code=alias or "", invited=invited, rewarded=rewarded, reward=co.REWARD,
        limit=10, tutorial=bool(json.loads(profile).get("tutorialDone")),
        registered=paid is not None, paid=bool(paid),
        progress=progress, opponents=opponents, admin=admin,
''')
s=s.replace('        if ac.is_admin(uid)\n','        if admin\n')
read='''        if op=="state" and b.get("compact") is True:
            return ac.respond({"state":state(uid)})
'''
change(read,'')
change('        with db:\n            if op == "state":',read+'        with db:\n            if op == "state":')
write(p,s)

p=Path('rewards.py')
s=p.read_text()
change('        day=today,','        day=today, serverNow=int(time.time()*1000),')
write(p,s)

p=public/'rewards.js'
s=p.read_text()
for old,label in [('Šiandien atsiimta','Kita premija po'),('Claimed today','Next reward in'),('Сегодня получено','До следующей награды')]:
    change("      claimed: '"+old+"',","      nextGift: '"+label+"',\n      claimed: '"+old+"',")
change("  const utc = () => new Date().toISOString().slice(0, 10),","""  let serverOffset=0, resetTick=null;
  const nowUtc=()=>Date.now()+(active()?serverOffset:0);
  const utc = () => new Date(nowUtc()).toISOString().slice(0, 10),""")
change('    if (a.account) window.KarmaAccounts.receive(a.account);', '''    if(Number.isFinite(a.state?.serverNow))serverOffset=a.state.serverNow-Date.now();
    if (a.account) window.KarmaAccounts.receive(a.account);''')
change('  function draw() {',"""  function stopReset(){
    clearTimeout(resetTick);
    resetTick=null;
  }
  function updateReset(){
    stopReset();
    if(!d.open || document.hidden || !state || busy || tab!=='daily')return;
    const label=$('krUntilReset');
    if(!label)return;
    const now=nowUtc(), remaining=Date.parse(state.day+'T00:00:00Z')+86400000-now;
    if(!Number.isFinite(remaining))return;
    if(remaining<=0){
      cache=null;pending=null;cacheRevision++;
      refresh();
      return;
    }
    const seconds=Math.ceil(remaining/1000);
    const next=[Math.floor(seconds/3600),Math.floor(seconds/60)%60,seconds%60]
      .map(n=>String(n).padStart(2,'0')).join(':');
    if(label.textContent!==next)label.textContent=next;
    resetTick=setTimeout(updateReset,1+((remaining-1)%1000));
  }
  document.addEventListener('visibilitychange',updateReset);
  window.addEventListener('pageshow',updateReset);
  d.addEventListener('close',()=>{if(!d.open)stopReset();});
  function draw() {
    stopReset();""")
change("      root.append(E('p', tr('sub')));","""      root.append(E('p', tr('sub')));
      if(!busy){
        const row=E('div',undefined,'krBalance krReset');
        const timer=E('strong');
        timer.id='krUntilReset';
        timer.setAttribute('role','timer');
        row.append(E('small',tr('nextGift')),timer);
        root.append(row);
        resetTick=setTimeout(updateReset,0);
      }""")
change("    requestId++;\n    d.close();","    requestId++;\n    stopReset();\n    d.close();")
write(p,s)
p=public/'rewards.css'
write(p,p.read_text()+"""
.krBalance.krReset{padding:6px 10px;background:#1a3039;border-color:#51645f}
.krReset strong{font-variant-numeric:tabular-nums;letter-spacing:.045em;color:#f6d69d}
.krReset small{color:#d2e0e3;font-weight:600}
""")

# These two dialogs share exactly one short-lived, per-account snapshot.
p=public/'player.js'
s=p.read_text()
change('  let reading=null;',"""  let reading=null, cachedCodes=null, revision=0;
  const identity=()=>active()?window.KarmaAccounts.get()?.id:null;
  function cached(){
    if(!identity() || cachedCodes?.uid!==identity() || performance.now()-cachedCodes.at>=30000)return null;
    return cachedCodes.data;
  }
  function rememberCodes(uid,data){
    if(uid && uid===identity())cachedCodes={uid,data,at:performance.now()};
  }
  function invalidate(){
    revision++;
    reading?.controller.abort();
    reading=cachedCodes=null;
  }
  function loadCodes(){
    const uid=identity();
    if(reading && reading.uid===uid)return reading.promise;
    if(reading)invalidate();
    const controller=new AbortController();
    const job=reading={uid,controller};
    job.promise=request('state',{},controller).then(data=>{
      if(reading!==job || uid!==identity())throw Error('Prisijunk iš naujo.');
      rememberCodes(uid,data);
      return data;
    }).finally(()=>{if(reading===job)reading=null;});
    return job.promise;
  }
  function warmCodes(){
    if(!busy && !document.hidden && identity() && !cached() && $('menu')?.classList.contains('on'))
      loadCodes().catch(()=>{});
  }""")
change("    busy = true;\n    msg('…');","""    const uid=identity();
    invalidate();
    busy = true;
    msg('…');""")
change("      state = await request(op, data);","""      state = await request(op, data);
      rememberCodes(uid,state);""")
change("      msg(e.message);\n      return false;","""      msg(e.message);
      if(!state && d.open && view!=='tutorial')hydrate(++revision);
      return false;""")
change("  function renderCodes() {\n    body.replaceChildren();","""  function renderCodes(keepForm=false) {
    // Preserve the actual input, selection, IME session and mobile keyboard.
    const retain=keepForm && active() && view==='codes' && body.querySelector('#kxCode');
    if(retain){
      while(body.children.length>1)body.lastElementChild.remove();
    }else body.replaceChildren();""")
change("    const redeem = E('section', null, 'kxBox kaForm');","""    if(!retain && view!=='invite'){
    const redeem = E('section', null, 'kxBox kaForm');""")
change("    if(view!=='invite')append(redeem);","    append(redeem);\n    }")
change('    if (state.code) {',"""    if(!state){
      const pending=E('div',null,'kxPending');
      pending.id='kxPending';
      pending.setAttribute('aria-busy','true');
      pending.setAttribute('aria-label','Tikrinamas pakvietimo kodas');
      own.append(pending);
      append(own);
      return;
    }
    if (state.code) {""")
block('  function stopReading()', '    view = which;',"""  async function hydrate(ticket){
    const uid=identity();
    try{
      const data=await loadCodes();
      if(ticket!==revision || !d.open || identity()!==uid)return;
      state=data;
      renderCodes(true);
    }catch(e){
      if(ticket!==revision || !d.open || identity()!==uid)return;
      msg(e.message);
      const slot=$('kxPending');
      if(slot)slot.replaceWith(btn('Bandyti dar kartą',()=>{
        msg('');renderCodes(true);hydrate(++revision);
      }));
    }
  }
  d.addEventListener('close',()=>{if(!d.open)revision++;});
  window.addEventListener('karma-account-ready',()=>{
    if((reading && reading.uid!==identity()) || (cachedCodes && cachedCodes.uid!==identity())){
      invalidate();
      if(d.open && view!=='tutorial')d.close();
    }
    warmCodes();
  });
  async function open(which) {
    if (busy) return;
    const ticket=++revision;
""")
block("    body.replaceChildren(E('p', 'Įkeliama…'));","  $('kxClose').onclick", """    state=preview()?localState():cached();
    renderCodes();
    if(active() && !state)await hydrate(ticket);
  }
""")
change("  window.KarmaPlayer = { open };","  window.KarmaPlayer = { open, warmCodes };")
write(p,s)
p=public/'player.css'
write(p,p.read_text()+"""
.kxPending{height:166px;background:linear-gradient(#203d4b 0 0) 0 4px/100% 42px,
linear-gradient(#304956 0 0) 0 54px/100% 40px,linear-gradient(#122631 0 0) 0 104px/100% 54px;
background-repeat:no-repeat;border-radius:9px}
""")
for name,anchor in [('workshop.js','const giftMarkup=()=>{'),('social.js',"  function open(t = 'friends') {")]:
    p=public/name
    s=p.read_text()
    change(anchor,anchor+'window.KarmaPlayer?.warmCodes?.();')
    write(p,s)

# Keep existing card elements in hand, including the element under a pointer.
# Only parse the missing cards, even when the server changes their order.
p=public/'online.js'
s=p.read_text()
change('  function reconcileHand(host, markup) {',"""  function syncFan(host,hand,markup){
    if(!hand.length || !host.childElementCount)return reconcileHand(host,markup);
    const wanted=new Set(hand.map(c=>c.id)), existing=new Map();
    for(const node of Array.from(host.children)){
      const id=node.dataset.onlineCard;
      if(wanted.has(id))existing.set(id,node);
      else node.remove();
    }
    const missing=hand.filter(c=>!existing.has(c.id));
    if(missing.length){
      const temp=document.createElement('template');
      temp.innerHTML=missing.map(c=>faceCache.get(c.id).html).join('');
      for(const node of temp.content.children)existing.set(node.dataset.onlineCard,node);
    }
    hand.forEach((card,i)=>{
      const node=existing.get(card.id),cls=faceCache.get(card.id).cls;
      node.classList.toggle('selected',cls.includes('selected'));
      node.classList.toggle('pickable',cls.includes('pickable'));
      node.classList.toggle('chaosSpecial',cls.includes('chaosSpecial'));
      if(host.children[i]!==node)host.insertBefore(node,host.children[i]||null);
    });
    boardMarkup.set(host,markup);
  }
  function reconcileHand(host, markup) {""")
change("    }else reconcileHand(tray,handMarkup);","    }else syncFan(tray,hand,handMarkup);")
# Landing increments the visible count, but its final slots were reserved
# before the flight. Skip a pair of forced layouts for unchanged geometry.
change('    const previousHand=reposition?window.KarmaCards?.snapshot(tray):null;',"""    const priorSlots=reposition && !slots && !incomingSource && hand.length &&
      tray.dataset.fanSize?.startsWith(fanSize) && tray.dataset.fanSize!==fanSize &&
      tray.dataset.fanSize.slice(fanSize.length).split(',');
    const reserved=priorSlots && priorSlots.length===tray.childElementCount &&
      Array.from(tray.children).every((n,i)=>hand[Number(priorSlots[i])]?.id===n.dataset.onlineCard);
    const previousHand=reposition && !reserved?window.KarmaCards?.snapshot(tray):null;""")
change('    if(reposition)window.KarmaCards?.settle(tray,previousHand,incomingSource);','    if(reposition && !reserved)window.KarmaCards?.settle(tray,previousHand,incomingSource);')
# Avoid hundreds of inherited style invalidations on large hands.
change("    board.style.setProperty('--table-scale', String(scale));\n    board.style.setProperty('--table-row-h', Math.ceil(108 * scale) + 'px');\n    board.style.setProperty('--table-slot-w', Math.ceil(68 * scale) + 'px');","""    if(board.style.getPropertyValue('--table-scale')!==String(scale)){
      board.style.setProperty('--table-scale', String(scale));
      board.style.setProperty('--table-row-h', Math.ceil(108 * scale) + 'px');
      board.style.setProperty('--table-slot-w', Math.ceil(68 * scale) + 'px');
    }""")
# Match the dragged face's full footprint before shrinking to the pile.
change('    const cx=end.left+w/2,cy=end.top+(nodes[0].offsetHeight||end.height)/2;',"""    const h=nodes[0].offsetHeight||end.height;
    const cx=end.left+w/2,cy=end.top+h/2;""")
change("      const scale=Math.min(1.08,Math.max(.85,r.width/w));","""      const sx=r.width/w,sy=r.height && h?r.height/h:sx;
      const scale=r===release?sx+','+sy:Math.min(1.08,Math.max(.85,sx));""")
write(p,s)

p=public/'card-experience.js'
s=p.read_text()
change('  function settle(h, before, source) {',"""  const shifts=new WeakMap();
  function settle(h, before, source) {""")
change('    const positions=cards(h).map(n=>[n,n.getBoundingClientRect()]);',"""    // snapshot() captured the current visual frame. Measure the next
    // destinations without including a previous unfinished translation.
    const nodes=cards(h);
    for(const n of nodes){
      const prior=shifts.get(n);
      if(prior){
        if(prior.playState!=='finished')prior.cancel();
        shifts.delete(n);
      }
    }
    const positions=nodes.map(n=>[n,n.getBoundingClientRect()]);""")
change('          n.animate(\n            [\n              { translate:', '          shifts.set(n,n.animate(\n            [\n              { translate:')
change("            { duration: 310, easing: 'cubic-bezier(.18,.75,.3,1)' },\n          );","            { duration: 310, easing: 'cubic-bezier(.18,.75,.3,1)' },\n          ));")
change('      const dx = old.rect.left - r.left,\n        dy = old.rect.top - r.top;',"""      const dx = old.rect.left - r.left + (old.rect.width-r.width)/2,
        dy = old.rect.top - r.top + (old.rect.height-r.height)/2;""")
change('      n.animate([{ translate:', '      shifts.set(n,n.animate([{ translate:')
change("        duration: 190,\n        easing: 'cubic-bezier(.18,.75,.3,1)',\n      });","        duration: 190,\n        easing: 'cubic-bezier(.18,.75,.3,1)',\n      }));")
change('    for (const [k, v] of Object.entries(vars)) h.style.setProperty(k, v);','    for (const [k, v] of Object.entries(vars)) if(h.style.getPropertyValue(k)!==v)h.style.setProperty(k, v);')
write(p,s)
