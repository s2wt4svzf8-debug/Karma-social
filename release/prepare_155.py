"""1.5.5. Preserve live card nodes and schedule bot turns by deadline."""
from pathlib import Path
import shutil
import subprocess

pub = Path("public")
def edit(old, new):
    global s
    if s.count(old) != 1:
        raise RuntimeError(f"{path}: unexpected input at {old[:60]!r}")
    s = s.replace(old,new)

path = pub/"gesture.js"
s = path.read_text()
# Promote the preview. Avoid removing, reading computed styles again and
# reconstructing its children right at the start of the drag.
edit("""      clearPeek();
      const ghost=cloneCard(d.node);
      ghost.classList.add('karmaDragGhost');""","""      let ghost;
      if(peek?.node===d.node){
        ghost=peek.ghost;
        peek.observer.disconnect();
        peek=null;
        d.node.classList.remove('karmaPeekSource');
        ghost.classList.remove('karmaPeekGhost');
      }else{
        clearPeek();
        ghost=cloneCard(d.node);
      }
      ghost.classList.add('karmaDragGhost');""")
edit("      document.body.append(ghost);d.ghost=ghost;", """      if(!ghost.isConnected)document.body.append(ghost);
      d.ghost=ghost;""")
# Size came from the untransformed card in cloneCard. Do not write a transform
# just to read it back synchronously before removing the ghost.
edit("""      position(d,e);
      const rect=d.ghost.getBoundingClientRect();
      const release={x:rect.left+rect.width/2,y:rect.top+rect.height/2,
        width:rect.width,height:rect.height,id:d.node.dataset.onlineCard};""","""      const width=parseFloat(d.ghost.style.width),height=parseFloat(d.ghost.style.height);
      const release={x:e.clientX-d.ox+width/2,y:e.clientY-d.oy+height/2,
        width,height,id:d.node.dataset.onlineCard};""")
path.write_text(s)

path = pub/"online.js"
s = path.read_text()
edit("  function cancelThrow() {","  function cancelThrow(retain=false) {")
edit("    for (const n of t.nodes) n.remove();","    if(!retain)for (const n of t.nodes) n.remove();")
edit("""    cancelThrow();
    const last=packet.lastCards||[];
    if (packet.matchId!==t.match || packet.moves!==t.moves+1 || last.length!==t.cards.length ||
        !last.every((c,i)=>!t.cards[i] || t.cards[i].id===c.id)) return null;
    return t;""","""    const last=packet.lastCards||[];
    if (packet.matchId!==t.match || packet.moves!==t.moves+1 || last.length!==t.cards.length ||
        !last.every((c,i)=>!t.cards[i] || t.cards[i].id===c.id)){
      cancelThrow();
      return null;
    }
    // A fast reply must not detach the node while WebKit is animating it.
    // Reuse only an exact visible suffix of the authoritative pile. A burn,
    // a hidden card or a changed pile still goes through the full render.
    const pile=$('onlinePile'), visible=(packet.pile||[]).slice(-3);
    const expected=[...(room.pile||[]),...t.cards].slice(-3);
    const retained=packet.phase==='playing' && !packet.specialUntil &&
      t.cards.length<=3 && t.cards.every(Boolean) && expected.length===visible.length &&
      visible.every((c,i)=>c.id===expected[i].id) &&
      t.nodes.every((n,i)=>n===pile.children[pile.children.length-t.nodes.length+i]);
    cancelThrow(retained);
    if(retained){
      while(pile.children.length>visible.length)pile.firstElementChild.remove();
      for(const node of t.nodes){
        node.classList.remove('karmaPendingThrow');
        node.removeAttribute('aria-hidden');
      }
      t.retained=true;
    }
    return t;""")
edit("          animation.effect.target=target;", "          if(animation.effect.target!==target)animation.effect.target=target;")
edit("  function playView(incomingSource) {","  function playView(incomingSource,keepPile=false) {")
edit("    $('onlinePile').innerHTML = pile.length","    if(!keepPile)$('onlinePile').innerHTML = pile.length")
edit("        playView(shot?null:incomingSource);","        playView(shot?null:incomingSource,!!confirmed?.retained);")
edit("        const incomingSource =\n          previous?.matchId", "        const incomingSource =\n          !shot && previous?.matchId")
edit("  function boardSnapshot(prev,next) {","  function boardSnapshot(prev,next,confirmed) {")
edit("    const sources=(next.lastCards||[]).map(c=>{","    const sources=confirmed?[]:(next.lastCards||[]).map(c=>{")
edit("boardSnapshot(previous,packet);","boardSnapshot(previous,packet,confirmed);")
edit("""    const cx=end.left+end.width/2,cy=end.top+end.height/2;
    const w=nodes[0].offsetWidth||end.width||64;""", """    const w=nodes[0].offsetWidth||end.width||64;
    const cx=end.left+w/2,cy=end.top+(nodes[0].offsetHeight||end.height)/2;""")
edit("Math.round(Math.min(146,68+Math.hypot(dx,dy)*.34))","Math.round(Math.min(166,88+Math.hypot(dx,dy)*.32))")
# Cache parsed hand markup independently for the tray and the drawer. Selection
# or legal-move changes update classes without replacing the button nodes.
edit("    const t=document.createElement('template'); t.innerHTML=markup;","""    if(boardMarkup.get(host)===markup && host.childElementCount)return;
    boardMarkup.set(host,markup);
    const t=document.createElement('template'); t.innerHTML=markup;""")
edit("      n.className=fresh.className; transient.forEach(c=>n.classList.add(c));","""      if(n.className!==fresh.className){
        n.className=fresh.className;
        transient.forEach(c=>n.classList.add(c));
      }""")
edit("    $('onlineDeck').innerHTML = displayedDeck","    paintZone($('onlineDeck'),displayedDeck")
edit("""      : '<div class="playing blank">×</div>';""","""      : '<div class="playing blank">×</div>');""")
edit("""    const previousHand = window.KarmaCards?.snapshot($('onlineHand')),
      prevScroll = $('onlineHandGrid').scrollTop;""","""    const tray=$('onlineHand'), drawer=$('onlineHandGrid');
    const prevScroll=$('onlineHandOverlay').classList.contains('visible')?drawer.scrollTop:null;""")
edit("    reconcileHand($('onlineHand'),handMarkup);","""    const reposition=hand.length!==tray.childElementCount || !hand.length ||
      hand.some((c,i)=>tray.children[i].dataset.onlineCard!==c.id) ||
      tray.dataset.fanSize!==window.innerWidth+'x'+window.innerHeight;
    const previousHand=reposition?window.KarmaCards?.snapshot(tray):null;
    reconcileHand(tray,handMarkup);""")
edit("    $('onlineHandGrid').scrollTop = prevScroll;","    if(prevScroll!==null)drawer.scrollTop=prevScroll;")
edit("""    onlineFitHand(hand.length);
    window.KarmaCards?.layout($('onlineHand'), hand.length);
    $('onlineHand').scrollLeft = 0;
    window.KarmaCards?.settle($('onlineHand'), previousHand, incomingSource);""","""    if(reposition){
      onlineFitHand(hand.length);
      window.KarmaCards?.layout(tray,hand.length);
      tray.dataset.fanSize=window.innerWidth+'x'+window.innerHeight;
      window.KarmaCards?.settle(tray,previousHand,incomingSource);
    }""")
edit("      const n = room.players[room.you]?.hand?.length || 0;","      const n = $('onlineHand').querySelectorAll('[data-online-card]').length;")
edit("""    const pile=$('onlinePile'),pileRect=motionRect(pile),shown=Array.from(pile.querySelectorAll('.playing:not(.blank)'));""","""    if(!shot.sources.length){transferHands(prev,packet,shot);return;}
    const pile=$('onlinePile'),pileRect=motionRect(pile),shown=Array.from(pile.querySelectorAll('.playing:not(.blank)'));""")
edit("    const snapshot = { moves: room.moves, matchId: room.matchId };","""    const snapshot = { moves: room.moves, matchId: room.matchId, sentAt:performance.now() };""")
edit("""      )
        stopMoveWait();
      if (room?.matchId""","""      ){
        if(!document.hidden && packet.matchId===movePending.matchId && packet.phase==='playing' &&
           performance.now()-movePending.sentAt>300)window.dispatchEvent(new Event('karma-slow-reply'));
        stopMoveWait();
      }
      if (room?.matchId""")
path.write_text(s)

path = pub/"index.html"
s = path.read_text()
edit("  window.addEventListener('karma-move-wait',()=>note('move_wait'));","""  window.addEventListener('karma-move-wait',()=>note('move_wait'));
  window.addEventListener('karma-slow-reply',()=>note('slow_reply'));
  // Watch only short windows around card input, once per page for each category.
  // Never send pointer coordinates, account details or card data.
  let frame=0,until=0,last=0;
  function sample(){
    frame=0;
    if(document.hidden)return;
    const now=performance.now();
    if(now-last>100){note('slow_frame');return;}
    last=now;
    if(now<until)frame=requestAnimationFrame(sample);
  }
  function watch(e){
    if(document.hidden||seen.has('slow_frame')||
       !e.target.closest?.('#onlineGame.on .playing,#game.on .playing'))return;
    until=performance.now()+500;
    if(!frame){last=performance.now();frame=requestAnimationFrame(sample);}
  }
  document.addEventListener('pointerdown',watch,true);
  document.addEventListener('pointerup',watch,true);
  document.addEventListener('visibilitychange',()=>{
    if(frame)cancelAnimationFrame(frame);
    frame=0;
  });""")
path.write_text(s)

path = Path("app.py")
s = path.read_text()
edit('"reconnect","move_wait","loop"', '"reconnect","move_wait","slow_reply","slow_frame","loop"')
edit("                move_credits = session_credits(ws, uid)", """                if op == "move":
                    move_started = time.monotonic()
                move_credits = session_credits(ws, uid)""")
edit("                        await broadcast(room, i, private, sender=ws, credits=move_credits)", """                        if time.monotonic()-move_started > 0.12:
                            quality_count("move_processing")
                        await broadcast(room, i, private, sender=ws, credits=move_credits)""")
# Cap the sleep at the nearest game deadline. No spin when something is
# overdue, and keep the original polling frequency while idle.
edit("""async def tick(app):
    try:
        while True:
            due=time.monotonic()+0.3
            await asyncio.sleep(0.3)""","""def tick_delay(rooms, t):
    deadline = min((r["endAt"] for r in rooms if r["phase"]=="playing" and r.get("endAt")),
                   default=t+0.3)
    return max(0.01, min(0.3, deadline-t))


async def tick(app):
    try:
        while True:
            delay = tick_delay(ROOMS.values(), now())
            due=time.monotonic()+delay
            await asyncio.sleep(delay)""")
path.write_text(s)

for path in (Path("app.py"),pub/"index.html",pub/"online.js",pub/"karma-config.js",pub/"sw.js"):
    s = path.read_text()
    if "1.5.4" not in s:
        raise RuntimeError(f"Incorrect base release in {path}")
    path.write_text(s.replace("1.5.4","1.5.5").replace("karma-v154","karma-v155"))
if shutil.which("node"):
    for path in pub.glob("*.js"):
        subprocess.run(["node","--check",str(path)],check=True)

