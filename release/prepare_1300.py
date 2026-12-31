"""Upgrade the assembled 1.20 build. Refuse ambiguous edits or stale precompressed files."""
import gzip
from pathlib import Path

pub=Path('public')
def save(p,s):
    p.write_text(s)
    if p.parent==pub and p.name!='sw.js':
        Path(str(p)+'.gz').write_bytes(gzip.compress(s.encode(),mtime=0))

def edit(name,*pairs):
    p=Path(name)
    s=p.read_text()
    for before,after in pairs:
        assert s.count(before)==1,(p,before[:80],s.count(before))
        s=s.replace(before,after)
    save(p,s)

for p in [Path('app.py'),*(pub/f for f in ['index.html','online.js','karma-config.js','sw.js'])]:
    s=p.read_text()
    assert '1.20.0' in s
    save(p,s.replace('1.20.0','1.30.0').replace('karma-v1200','karma-v1300'))

# Retain the fixed card on both boards. The engine must claim it synchronously.
edit(pub/'gesture.js',
 ("d.hand && d.screen.id==='onlineGame' && d.ghost?.animate","d.hand && d.ghost?.animate"),
 ("        release.pileBox=document", "        if(d.screen.id==='onlineGame')release.pileBox=document"),
 ("    const x=devicePixel(d.tx),y=devicePixel(d.ty);", """    const ratio=d.ratio;
    const x=Math.round(d.tx*ratio)/ratio,y=Math.round(d.ty*ratio)/ratio;"""),
 ("      d.ghost=ghost;", """      d.ratio=window.devicePixelRatio||1;
      d.ghost=ghost;"""),
 ("    ghost.removeAttribute('id');","    ghost.setAttribute('data-no-i18n','');\n    ghost.removeAttribute('id');"),
 ("  window.addEventListener('pagehide',cleanup);","""  // A turn change, restart or reconnect can detach the source without pointerup.
  function watchBoard(){
    if(drag && (!drag.node.isConnected || !drag.screen.classList.contains('on')))cleanup();
    if(peek && (!peek.node.isConnected || !peek.node.closest('.screen.on')))clearPeek();
  }
  for(const id of ['game','onlineGame']){
    const screen=document.getElementById?.(id);
    if(!screen)continue;
    const observer=new MutationObserver(watchBoard);
    observer.observe(screen,{attributes:true,attributeFilter:['class']});
    for(const host of screen.querySelectorAll('#hand,#myTable,#onlineHand,#onlineOwnTable'))
      observer.observe(host,{childList:true});
  }
  window.addEventListener('pagehide',cleanup);"""))
edit(pub/'game.js',("    const app = layer.appRect ||= rectOf(layer);","""    if(to.discard && from.surface && from.width>0 && from.height>0){
      const surface=from.surface, card=surface.node;
      const x=to.x-surface.left-from.width/2;
      const y=to.y-surface.top-from.height/2;
      const start='translate3d('+surface.x+'px,'+surface.y+'px,0) scale(1,1) rotate(0deg)';
      const end='translate3d('+x+'px,'+y+'px,0) scale('+(to.width/from.width)+','+
        (to.height/from.height)+') rotate('+(to.angle||0)+'deg)';
      card.style.setProperty('transform',start);
      card.classList.add('karmaOnlineFlight');
      const flight=card.animate([{transform:start},{transform:end}],
        {duration,delay,fill:'both',easing:'cubic-bezier(.30,.28,.48,1)'});
      surface.claimed=true;
      motionNodes.push(card);
      layer.flights.push(flight.finished.catch(()=>{}));
      return delay+duration;
    }
    const app = layer.appRect ||= rectOf(layer);"""))
# Avoid generating the same translation expressions for every text node.
edit(pub/'i18n.js',
 ("  const replaced = (original, lang) => {","""  const dynamicByLanguage = new Map();
  const replaced = (original, lang) => {"""),
 ("    const dynamic = [",r"""    let dynamic=dynamicByLanguage.get(lang);
    if(!dynamic){
      dynamic = [
      [/^(Varžovas|Draugas) · (\d+) rankoje$/u,(role,n)=>lang==='en'
        ? (role==='Draugas'?'Ally':'Rival')+' · '+n+' in hand'
        : (role==='Draugas'?'Свой':'Соперник')+' · '+n+' на руках'],
      [/^(\d+) rankoje · neprisijungęs$/u,n=>lang==='en'?n+' in hand · offline':n+' на руках · не в сети'],
      [/^(\d+) atverstų ir (\d+) užverstų kortų$/u,(a,b)=>lang==='en'?a+' face up, '+b+' face down':'Открыто '+a+', закрыто '+b],
      [/^Kambarys ([A-Z2-9]{6}) · atkurti paskutinę sesiją$/u,c=>lang==='en'?'Room '+c+' · resume game':'Стол '+c+' · вернуться в игру'],"""),
 ("    for (const [regex, formatter] of dynamic) {","""      dynamicByLanguage.set(lang,dynamic);
    }
    for (const [regex, formatter] of dynamic) {"""),
 ("    if (!root) return;\n    if (root.nodeType === 3)", """    if (!root || root.isConnected===false) return;
    if (root.nodeType === 3)"""),
 ("      translateAttrs(root);","""      if(root.matches('.karmaDragGhost,.karmaPeekGhost,.motionCard,.karmaOnlineFlight,.karmaDealLayer'))return;
      translateAttrs(root);"""))
# Do not retain decoded chest animation sheets while the player is at the table.
edit(pub/'cases.js',("d.addEventListener('close',()=>{clearTimeout(timer);stopMotion();","""d.addEventListener('close',()=>{if(d.open)return;clearTimeout(timer);stopMotion();
    for(const key of preloads.keys())if(key.endsWith('-motion'))preloads.delete(key);
    body.replaceChildren();
    """))
# A fresh network must trigger a reconnect even if iOS did not deliver an online event.
edit(pub/'online.js',
 ("  window.addEventListener('pageshow',checkVisibleRoom);","""  function recoverOnWake(){
    if(!document.hidden && reconnectJob && !sock && !menuExit && globalThis.navigator?.onLine!==false)
      reconnectTry(true);
  }
  window.addEventListener('pageshow',()=>{checkVisibleRoom();recoverOnWake()});
  document.addEventListener('visibilitychange',recoverOnWake);
  window.addEventListener('offline',()=>{
    clearProbe();
    if(!menuExit && !preview && (room?.phase==='playing'||room?.phase==='lobby') && session)
      sock?.karmaRecover?.('Network offline');
  });"""),
 ("    const ws = sock;\n    ws.addEventListener('open', () => {","""    const ws = sock;
    // Do not wait for the OS TCP timeout after switching mobile networks.
    const handshake=setTimeout(()=>{
      if(sock===ws && ws.readyState===WebSocket.CONNECTING)ws.karmaRecover('Connection timeout');
    },15000);
    ws.addEventListener('close',()=>clearTimeout(handshake));
    ws.addEventListener('open', () => {
      clearTimeout(handshake);"""),
 ("    if(menuExit && which!=='menu')return;","""    if(menuExit && which!=='menu')return;
    if(which==='onlineGame' && $('onlineGame').classList.contains('on'))return;"""),
 ("    window.KarmaExperience?.online(previous, arrival?.holding ? {...packet,soundEvents:[]} : packet, restoring);","""    const flightMs=shot?.sources.length ? 290+22*(shot.sources.length-1) : shot?.remaining;
      window.KarmaExperience?.online(previous, arrival?.holding ? {...packet,soundEvents:[]} : packet, restoring,flightMs);"""))
edit(pub/'experience.js',
 ("function online(prev, next, restoring = false)", "function online(prev, next, restoring = false, flightMs)"),
 ("    let delay = animating ? 0.34 : 0;", """    // Begin refill audio when the remaining discard animation lands.
    const synced=hasDraw && Number.isFinite(flightMs);
    let delay = synced ? Math.max(0,flightMs/1000) : animating ? 0.34 : 0;"""),
 ("      delay += duration(kind) + 0.065;","      if(!isDiscard || !synced)delay += duration(kind) + 0.065;"))

# A sync request already needs fresh auth. Read credits in that same statement.
# Validation, seat ownership, serialization and initiating the send have no await gap.
edit('app.py',
 ('                valid_session = move_credits is not None if op == "move" else (',
 '''                if uid and op=="sync_state":
                    move_credits=session_credits(ws,uid)
                valid_session = move_credits is not None if op in ("move","sync_state") else ('''),
 ('''                            view = public_view(room, i)
                            if numbered:
                                view["syncId"] = sync_id
                            await send(ws, view)''',
 '''                            if uid != p.get("uid") or uid != getattr(ws,"karma_uid",None):
                                await ws.close(code=1008, message=b"Account mismatch")
                                break
                            view = public_view(room, i, {uid:move_credits} if uid else None)
                            if numbered:
                                view["syncId"] = sync_id
                            await _deliver(ws, view)'''),
 ('def schedule_room_ticks():\n    for key,room', '''def schedule_room_ticks():
    stamp=now()
    for key,room'''),
 ('        task=asyncio.create_task(run_room_tick(room))','''        # No timer, forfeit or room cleanup is due for a fully connected
        # active match. Do not allocate a task and callback per idle tick.
        if (room.get("phase")=="playing" and (room.get("endAt") or 0)>stamp
                and "emptySince" not in room and room.get("players")
                and all(p.get("bot") or (not p.get("disconnectedAt") and
                        p.get("ws") is not None and not p["ws"].closed) for p in room["players"])):
            continue
        task=asyncio.create_task(run_room_tick(room))'''))

# Single writer. A retry uses the same durable receipt as the original grant,
# including after a lost response. Keep historical clients and audit labels readable.
edit('accounts.py',
 ('        bank = b.get("bank", 0)\n        credits = b.get("credits", 0)', '''        operation=b.get("requestId")
        if "requestId" in b and (not isinstance(operation,str) or not re.fullmatch("[0-9a-f]{32}",operation)
                                 or b.get("accountId")!=uid):
            return fail("Atnaujink administravimo langą.",409)
        bank = b.get("bank", 0)
        credits = b.get("credits", 0)'''),
 ('        if a["wallet"]["bank"] + bank > 1000000000', '''        action=skin+(f"|xp={xp}" if xp else "")
        if operation:
            suffix="|grant="+operation
            action+=suffix
            prior=DB.execute("SELECT bank,credits,skin FROM karma_admin_audit WHERE user_id=? AND skin LIKE ? LIMIT 1",
                             (uid,"%"+suffix)).fetchone()
            if prior:
                if tuple(prior)!=(bank,credits,action):
                    return fail("Veiksmo duomenys pasikeitė.",409)
                return respond({"account":a,"replayed":True})
        if a["wallet"]["bank"] + bank > 1000000000'''),
 ('bank, credits, skin+(f"|xp={xp}" if xp else "")),','bank, credits, action),'),
 ('        op = b.get("op")\n        a = user(uid)', '''        if b.get("accountId",uid)!=uid:
            return fail("Paskyra pasikeitė. Atnaujink puslapį.",400)
        op = b.get("op")
        a = user(uid)'''))
edit('commerce.py',('    orders=db.execute(\'SELECT created,sku', '''    history=[(t,b,c,s.split("|grant=",1)[0]) for t,b,c,s in history]
    orders=db.execute('SELECT created,sku'''))
edit(pub/'accounts.js',
 ("const controller=chest||route==='me'?", "const controller=chest||route==='me'||route==='admin-grant'?"),
 ("      const r = await api('change', { op, ...data });", """      const accountId=current.id;
      const r = await api('change', { accountId, op, ...data });
      if(current?.id!==accountId || r.account?.id!==accountId)return false;"""),
 ("  const adminNumber=id=>{","""  let pendingGrant=null;
  const adminNumber=id=>{"""),
 ("      const r=await api('admin-grant',{bank,credits,skin,xp});","""      const accountId=current.id;
      const key=JSON.stringify([accountId,bank,credits,skin,xp]);
      if(pendingGrant?.key!==key){
        const id=Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join('');
        pendingGrant={key,id};
      }
      const r=await api('admin-grant',{accountId,requestId:pendingGrant.id,bank,credits,skin,xp});
      pendingGrant=null;"""),
 ("      status.textContent=msg(e);\n    } finally {\n      busy=false;delete host.dataset.saving;", """      status.textContent=e.name==='AbortError'||e.name==='TypeError'
        ?ownerWords('Atsakymo negauta. Pakartok tuos pačius pakeitimus.','No reply. Retry the same changes.','Нет ответа. Повторите те же изменения.')
        :msg(e);
    } finally {
      busy=false;delete host.dataset.saving;"""))

# Keep optional art out of the installation barrier. Fill it in small batches
# after activation. Never put API, private account or ad responses in this cache.
edit(pub/'sw.js',
 ("ASSETS.filter(p=>!p.endsWith('-motion.webp'))", "ASSETS.filter(p=>!p.startsWith('./assets/'))"),
 ("self.addEventListener('activate', (event) =>", """async function warmArtwork(){
  const cache=await caches.open(CACHE);
  const items=ASSETS.filter(p=>p.startsWith('./assets/') && !p.endsWith('-motion.webp'));
  const load=async()=>{
    while(items.length){
      const path=items.shift();
      const request=new Request(new URL(path,self.registration.scope),{cache:'no-cache',priority:'low'});
      try {
        if(await cache.match(request))continue;
        const response=await fetch(request);
        if(response.ok && !response.redirected && !/no-store|private/i.test(response.headers.get('Cache-Control')||''))
          await cache.put(request,response);
      } catch(_) { /* Optional art is retried on use. */ }
    }
  };
  await Promise.all([load(),load(),load(),load()]);
}
let warming;
self.addEventListener('message',event=>{
  if(event.data==='warm-art-1300')event.waitUntil(warming ||= warmArtwork());
});
self.addEventListener('activate', (event) =>"""))
edit(pub/'index.html',("navigator.serviceWorker.register('./sw.js').catch(()=>{});",
"""{
  const sw=navigator.serviceWorker;
  const warm=()=>sw.controller?.postMessage('warm-art-1300');
  sw.addEventListener('controllerchange',warm);
  sw.register('./sw.js').then(()=>sw.ready).then(warm).catch(()=>{});
}"""))
# Reuse a single long deal buffer per player count. Count updates are tied
# to the actual launch schedule and formatted without a second DOM rewrite.
edit(pub/'experience.js',
 ("const id = kind + ':' + (kind === 'timeWarning' ? 0 : v);",
  "const id = kind + ':' + (kind === 'timeWarning' || kind.startsWith('dealFull') ? 0 : v);"))
edit(pub/'card-experience.js',
 ("    const paintCount = (n) => { if (deckLabel) deckLabel.textContent = `Kaladė · ${Math.max(0,n)}`; };",
  """    const paintCount=n=>{
      if(!deckLabel)return;
      const label=({en:'Deck',ru:'Колода'})[document.documentElement.lang]||'Kaladė';
      const text=label+' · '+Math.max(0,n);
      if(deckLabel.textContent!==text)deckLabel.textContent=text;
    };"""),
 ("      while(next<queue.length && next*step<=elapsed+lead){","""      const previous=next;
      while(next<queue.length && next*step<=elapsed+lead){"""),
 ("      if(next)paintCount(startCount-next);","      if(next!==previous)paintCount(startCount-next);"),
 ("      if(next<queue.length)wake=setTimeout(pump,Math.max(1,next*step-elapsed));","""      if(next<queue.length)wake=setTimeout(pump,Math.max(1,next*step-lead-(performance.now()-start)));"""))

# Keep stable HUD text nodes intact on move, landing, refill and clock paints.
# Avoid a second English/Russian translation of unchanged labels.
p=pub/'game.js'
ids=('pilecount','statusLabel','handHint','remain','gameModeLabel','gameStakeLabel')
s=p.read_text()
start=s.index('  function render() {')
end=s.index('  function toast(msg)',start)
view=s[start:end]
for key in ids:
    anchor=f"el('{key}').textContent ="
    assert view.count(anchor)==1,key
    left,right=view.split(anchor)
    expr,tail=right.split(';\n',1)
    view=left+f"localLabel('{key}',"+expr.strip()+");\n"+tail
save(p,s[:start]+view+s[end:])
edit(pub/'i18n.js',('      translate: replaced,','''      translate: replaced,
      matchesSource(node,value){
        const text=node.firstChild;
        const entry=text && sourceForText.get(text);
        return !!entry && !text.nextSibling && entry.source===value && entry.last===text.nodeValue;
      },'''))
edit(pub/'game.js',('''    if(node.textContent!==text)node.textContent=text;
  }
  function planHand''','''    const value=String(text);
    if(node.textContent!==value && !window.KarmaI18n?.matchesSource(node,value))node.textContent=value;
  }
  function planHand'''))
edit(pub/'online.js',('''    if(n.textContent!==text)n.textContent=text;
  }
  function serverStatus''','''    if(n.textContent!==text && !window.KarmaI18n?.matchesSource(n,text))n.textContent=text;
  }
  function serverStatus'''))
# A released surface keeps the same paper, and drops the green selection outline.
edit(pub/'gesture.css',('.karmaDragGhost.karmaOnlineFlight{outline:none!important;',
                        '.karmaDragGhost.karmaOnlineFlight{border-color:transparent!important;outline:none!important;'))
print('KARMA 1.30.0 assembled')
