"""1.5.6 – keep the pointer path independent of board rendering."""
from pathlib import Path
import shutil
import subprocess

pub = Path("public")
def edit(old,new):
    global s
    if s.count(old)!=1:
        raise RuntimeError(f"{path}: unexpected input at {old[:60]!r}")
    s=s.replace(old,new)

def block(start,end,new):
    i=s.index(start)
    edit(s[i:s.index(end,i)],new)

path=pub/"gesture.js"
s=path.read_text()
edit("  function clearPeek() {","""  let hoverFrame=null, hoverCard=null;
  function cancelHover(){
    if(hoverFrame!==null)cancelAnimationFrame(hoverFrame);
    hoverCard=null;
    hoverFrame=null;
  }
  function hover(node){
    if(!node || peek?.node===node){cancelHover();if(!node)clearPeek();return;}
    if(typeof requestAnimationFrame!=='function'){lift(node);return;}
    hoverCard=node;
    if(hoverFrame!==null)return;
    hoverFrame=requestAnimationFrame(()=>{
      const latest=hoverCard;
      hoverFrame=hoverCard=null;
      if(!drag && eligible(latest))lift(latest);
    });
  }
  function clearPeek() {
    cancelHover();""")
edit("    clearPeek();\n    const ghost=cloneCard(node);\n    const height=node.offsetHeight;","""    const ghost=cloneCard(node);
    const height=node.offsetHeight;
    clearPeek();""")
edit("    suppress=null;\n", "    cancelHover();\n    suppress=null;\n")
edit("if(eligible(node))lift(node);else clearPeek();","hover(node);")
edit("    d.ghost?.remove();","    if(d.frame!=null)cancelAnimationFrame(d.frame);\n    d.ghost?.remove();")
block("  function position(d,e)","  function setCard", """  // Only transforms on the moving layer. No layout reads, hit testing or
  // smoothing queue while dragging. The release always uses pointerup itself.
  function paintDrag(d){
    d.frame=null;
    if(drag!==d || !d.ghost)return;
    d.ghost.style.setProperty('transform','translate3d('+d.tx+'px,'+d.ty+'px,0)','important');
  }
  function position(d,e,first){
    const events=e.getCoalescedEvents?.();
    const p=events?.length ? events[events.length-1] : e;
    d.tx=p.clientX-d.ox-d.left;
    d.ty=p.clientY-d.oy-d.top;
    if(first || typeof requestAnimationFrame!=='function'){paintDrag(d);return;}
    if(d.frame==null)d.frame=requestAnimationFrame(()=>paintDrag(d));
  }
""")
edit("    if(!d.ghost){","    const starting=!d.ghost;\n    if(starting){")
edit("if(d.hand && Math.abs(dx)>7","if(d.hand && dy>-8 && Math.abs(dx)>7")
edit("if(dy>-12||Math.abs(dy)<Math.abs(dx)*.8)return;","if(dy>(e.pointerType==='mouse'?-4:-8)||Math.abs(dy)<Math.abs(dx)*.55)return;")
edit("      let ghost;","""      let ghost;
      // Anchor to the actual raised preview, then merge into the pointer
      // over the first part of the movement without a drop back to the tray.
      let visual;
      if(peek?.node===d.node)visual=peek.ghost.getBoundingClientRect?.();""")
edit("      Object.assign(ghost.style,{left:'0px',top:'0px',willChange:'transform',transition:'none',animation:'none'});","""      d.left=parseFloat(ghost.style.left)||0;
      d.top=parseFloat(ghost.style.top)||0;
      const h=parseFloat(ghost.style.height);
      d.rise=visual?.height ? Math.max(0,d.top+h/2-visual.top-visual.height/2) : 0;
      d.zoom=visual?.height ? visual.height/h : 1;
      Object.assign(ghost.style,{willChange:'transform',transition:'none',animation:'none'});""")
edit("    position(d,e);","    position(d,e,starting);")
edit("    d.ty=p.clientY-d.oy-d.top;","""    d.ty=p.clientY-d.oy-d.top;
    // Do not change the grab point on long drags or when coming back down.
    d.blend=Math.min(d.blend??1,Math.max(0,1-Math.hypot(d.tx,d.ty)/65));
    d.ty-=d.rise*d.blend;
    d.scale=1+(d.zoom-1)*d.blend;""")
edit("+d.ty+'px,0)'","+d.ty+'px,0) scale('+d.scale+')'")
edit("      const release={x:e.clientX-d.ox+width/2,y:e.clientY-d.oy+height/2,","""      const blend=Math.min(d.blend,Math.max(0,1-Math.hypot(dx,dy)/65));
      const release={x:e.clientX-d.ox+width/2,y:e.clientY-d.oy+height/2-d.rise*blend,""")
edit("  window.addEventListener('blur',cleanup);","""  document.addEventListener('dragstart',e=>{
    if(drag && e.target.closest?.(selector))e.preventDefault();
  },true);
  window.addEventListener('blur',cleanup);""")
path.write_text(s)

path=pub/"gesture.css"
s=path.read_text()
edit("scale(1.09)!important;transform-origin","scale(1.09);will-change:transform;transform-origin")
edit("transform:none!important;opacity:.94;","transform-origin:center!important;opacity:.94;")
edit("transform:translateY(0) scale(1)","transform:translate3d(0,0,0) scale(1)")
edit("to{transform:translateY(calc(-1 * var(--peek-rise,20px)))","to{transform:translate3d(0,calc(-1 * var(--peek-rise,20px)),0)")
s+="""
.karmaPeekGhost,.karmaDragGhost{contain:layout style;backface-visibility:hidden;-webkit-backface-visibility:hidden}
#onlineHand button,#hand button,#onlineOwnTable button,#myTable button{-webkit-user-drag:none}
#onlineGame .pilePeek.specialShowing{filter:none;animation:none}
#onlineGame .pilePeek.specialShowing::before{content:"";position:absolute;inset:0;border-radius:10px;box-shadow:0 3px 18px 5px #ffe4a8aa;pointer-events:none}
@media(prefers-reduced-motion:no-preference){
  #onlineGame .pilePeek.specialShowing::before{animation:karmaGlow .75s ease-in-out infinite alternate}
}
@keyframes karmaGlow{from{opacity:.42}to{opacity:1}}
"""
path.write_text(s)

path=pub/"online.js"
s=path.read_text()
# A tap cannot change the deck, seats or timer. Update the two selection
# surfaces and evict their old markup before the next socket snapshot.
begin=s.index("    const valid = active && !movePending && canPlaySelection")
controls=s[begin:s.index("    $('onlinePickupBtn').disabled",begin)]
edit(controls,"    playControls(hand,active);\n")
edit("  function playView(incomingSource,keepPile=false) {","""  function playControls(hand,active){
"""+controls+"""  }
  function paintSelection(hand){
    for(const id of ['onlineHand','onlineHandGrid']){
      const host=$(id);
      boardMarkup.delete(host);
      for(const n of host.children){
        const id=n.dataset.onlineCard;
        if(id)n.classList.toggle('selected',selected.has(id));
      }
    }
    playControls(hand,myTurn());
  }
  function playView(incomingSource,keepPile=false) {""")
edit("          selected.add(id);\n        }\n        playView();","          selected.add(id);\n        }\n        paintSelection(hand);")
# Do not recreate avatars and up/down stacks on every count or turn change.
edit("    paintZone($('onlineOpponents'),opp","""    const seats=$('onlineOpponents');
    const seatKey=JSON.stringify([room.rules?.layout,opp.map(p=>[p.index,p.name,p.avatar,p.out,p.up,p.down])]);
    if(seatKey!==seatLayout || seats.childElementCount!==opp.length){
      seatLayout=seatKey;
      paintZone(seats,opp""")
edit("    const displayedDeck=arrival?.deck??room.deckCount;","""    }else{
      opp.forEach((p,i)=>{
        const el=seats.children[i],info=el.querySelector('.oppinfo');
        el.classList.toggle('current',room.turn===p.index);
        const label=p.handCount+' rankoje '+(!p.connected?'· neprisijungęs':'');
        if(info.dataset.countLabel!==label){
          info.textContent=label;
          info.dataset.countLabel=label;
        }
      });
    }
    const displayedDeck=arrival?.deck??room.deckCount;""")
edit("  const boardMarkup=new WeakMap();","  let seatLayout=null;\n  const boardMarkup=new WeakMap();")
# Cache only authoritative markup, never a speculative local throw.
edit("    if(!keepPile)$('onlinePile').innerHTML = pile.length","    const pileMarkup = pile.length")
edit("    $('onlinePile').disabled = !!arrival?.holding", """    if(keepPile)boardMarkup.set($('onlinePile'),pileMarkup);
    else paintZone($('onlinePile'),pileMarkup);
    $('onlinePile').disabled = !!arrival?.holding""")
edit("      $('onlinePile').innerHTML = packet.lastCards","      boardMarkup.delete($('onlinePile'));\n      $('onlinePile').innerHTML = packet.lastCards")
edit("  function acknowledgeThrow(packet) {","  function acknowledgeThrow(packet,preview=false) {")
block("    // Reuse only an exact visible suffix","      t.cards.length<=3", """    // During a special the server shows lastCards over the old pile
    // before applying a burn or pickup. Match that preview exactly.
    const pile=$('onlinePile');
    const visible=(preview?[...(room.pile||[]),...last]:packet.pile||[]).slice(-3);
    const expected=[...(room.pile||[]),...t.cards].slice(-3);
    const retained=packet.phase==='playing' && (!packet.specialUntil || preview) &&
""")
edit("      const confirmed=acknowledgeThrow(packet);","""      const specialPreview=previous?.phase==='playing' && packet.phase==='playing' &&
        packet.matchId===previous.matchId && packet.moves===previous.moves+1 &&
        ['2','3','10'].includes(packet.lastCards?.[0]?.r) && specialLeft(packet)>0;
      const confirmed=acknowledgeThrow(packet,specialPreview);""")
block("  function showSpecial(prev,packet,shot){","    const key=packet.matchId+':'+packet.moves;", """  function specialLeft(packet){
    const transfer=packet.lastCards?.[0]?.r==='3' && packet.soundEvents?.includes('pickup') ? 500 : 0;
    return Math.max(0,(packet.specialUntil||0)-(Date.now()-offset)-transfer);
  }
  function showSpecial(prev,packet,shot,retained){
    const cards=packet.lastCards,r=cards[0].r,left=specialLeft(packet);
""")
edit("    pile.innerHTML=[...prior,...cards].slice(-3).map(c=>card(c)).join('');","""    const markup=[...prior,...cards].slice(-3).map(c=>card(c)).join('');
    if(retained)boardMarkup.set(pile,markup);
    else paintZone(pile,markup);""")
edit("previous?.phase==='playing' && packet.moves===previous.moves+1 && showSpecial(previous,packet,shot)","specialPreview && showSpecial(previous,packet,shot,confirmed?.retained)")
# Animate actual opponent discards. Translate is additive to the CSS rotation
# of each pile card. No clone handoff or size change at the end of the move.
edit("    const t=document.createElement('template');t.innerHTML=html;const n=t.content.firstElementChild;","""    if(target){
      const x=from.left+from.width/2-to.left-to.width/2;
      const y=from.top+from.height/2-to.top-to.height/2;
      return target.animate([
        {translate:x+'px '+y+'px',rotate:'-7deg'},
        {translate:(x*.48)+'px '+(y*.48-18)+'px',rotate:'5deg',offset:.55},
        {translate:'0px 0px',rotate:'0deg'}
      ],{duration:290,delay,easing:'cubic-bezier(.22,.75,.35,1)',fill:'backwards'});
    }
    const t=document.createElement('template');t.innerHTML=html;const n=t.content.firstElementChild;""")
edit("    if(target)target.style.visibility='hidden';\n","")
edit("    const done=()=>{n.remove();if(target?.isConnected)target.style.removeProperty('visibility');};","    const done=()=>n.remove();")
edit("    last.forEach((c,i)=>boardFlight(shot.sources[i],pileRect,card(c),i*22,shown[shown.length-last.length+i]));","""    flyToPile(last,shown,shot.sources,pileRect);""")
edit("      cards.forEach((c,i)=>boardFlight(shot.sources[i],targetRect,card(c),i*22,shown[shown.length-cards.length+i]));","""      flyToPile(cards,shown,shot.sources,targetRect);""")
edit("  function animateBoard(prev,packet,shot) {","""  function flyToPile(last,shown,sources,pileRect){
    const rects=shown.map(motionRect);
    last.forEach((c,i)=>{
      const j=shown.length-last.length+i;
      boardFlight(sources[i],rects[j]||pileRect,shown[j]?'':card(c),i*22,shown[j]);
    });
  }
  function animateBoard(prev,packet,shot) {""")
edit("    if(shot){\n      const shown=Array.from(pile.querySelectorAll('.playing'));","    if(shot?.sources.length){\n      const shown=Array.from(pile.querySelectorAll('.playing'));")
path.write_text(s)

# Use the same geometry for the animated pickup and the actual fan.
path=pub/"card-experience.js"
s=path.read_text()
a=s.index("    const vh = innerHeight,")
b=s.index("    for (const [k, v] of Object.entries(vars))",a)
c=s.index("    const first = Math.ceil(n / rows)",b)
d=s.index("      c.style.setProperty('--fan-left'",c)
e=s.index("      c.style.setProperty('--fan-z'",d)
geom=s[a:b].replace("trayWidth = h.clientWidth, available","available")+s[c:d].replace("cards(h).forEach((c, i) => {","const slot=i=>{")
edit(s[a:e],"""    const {vars,rows,stacked,compact,slot}=fanGeometry(h.clientWidth,n);
"""+s[b:c]+"""    cards(h).forEach((c,i)=>{
      const p=slot(i);
      c.style.setProperty('--fan-left',p.left+'px');
      c.style.setProperty('--fan-top',p.top+'px');
      c.style.setProperty('--fan-rotation',p.angle+'deg');
""")
edit("  function layout(h, n) {","  function fanGeometry(trayWidth,n){\n"+geom+"""      return {left:(trayWidth-full)/2+j*step,top,width:w,height:ht,angle:x*spread};
    };
    return {vars,rows,stacked,compact,slot};
  }
  function layout(h, n) {""")
edit("window.KarmaCards = { snapshot, layout,", "window.KarmaCards = { snapshot, fanGeometry, layout,")
path.write_text(s)

path=pub/"online.js"
s=path.read_text()
edit("    if(t)for(const a of t.animations)a.cancel();","""    if(t)for(const a of t.animations)a.cancel();
    t?.landings?.forEach(n=>n.remove());""")
edit("    arrival=null;\n    if(room && room.phase==='playing'","    arrival=null;\n    t.landings?.forEach(n=>n.remove());\n    if(room && room.phase==='playing'")
edit("    const dest=motionRect(tray);","""    const dest=motionRect(tray);
    const hand=packet.players[packet.you].hand||[];
    const fan=t.incoming.length && tray===$('onlineHand') &&
      window.KarmaCards?.fanGeometry?.(tray.clientWidth,hand.length);
    const seats=packet.players.map((p,i)=>i!==packet.you && p.handCount>t.counts[i]
      ? motionRect(seatNode(i,packet.you)) : null);
    t.landings=[];""")
edit("      track(boardFlight(origin,{top:dest.top,width:dest.width,height:dest.height,left:dest.left+x},card(c),delay+i*24));","""      const slot=fan && fan.slot(hand.findIndex(v=>v.id===c.id));
      const target=slot ? {...slot,top:dest.top+slot.top,left:dest.left+slot.left,fan}
        : {top:dest.top,width:dest.width,height:dest.height,left:dest.left+x};
      track(boardFlight(origin,target,card(c),delay+i*24,null,t.landings));""")
edit("      const targetRect=motionRect(seatNode(i,packet.you));","      const targetRect=seats[i];")
edit("  function boardFlight(from,to,html,delay=0,target=null) {","  function boardFlight(from,to,html,delay=0,target=null,landings=null) {")
edit("    const w=Math.min(68,Math.max(42,to.width)),h=w*1.35;","""    const w=to.fan?to.width:Math.min(68,Math.max(42,to.width)),h=to.fan?to.height:w*1.35;
    if(to.fan){
      const vars=to.fan.vars;
      n.style.transformOrigin='50% 85%';
      n.style.padding=vars['--fan-pad'];
      n.querySelector('.corner').style.fontSize=vars['--fan-corner'];
      n.querySelector('.centerSuit').style.fontSize=vars['--fan-suit'];
      n.querySelector('.lowcorner').style.fontSize=vars['--fan-low'];
      if(to.fan.compact)n.querySelector('.lowcorner').style.visibility='hidden';
    }""")
edit("'+dy+'px) rotate(0deg)',opacity:1", "'+dy+'px) rotate('+(to.angle||0)+'deg)',opacity:1")
edit("    const done=()=>n.remove();\n    a.finished.then(done,done);","""    // An early card must remain visible until the last in the group lands.
    if(landings)landings.push(n);
    else a.finished.then(()=>n.remove(),()=>n.remove());""")
path.write_text(s)

for path in (Path("app.py"),pub/"index.html",pub/"online.js",pub/"karma-config.js",pub/"sw.js"):
    s=path.read_text()
    if "1.5.5" not in s:
        raise RuntimeError(f"Incorrect base release in {path}")
    path.write_text(s.replace("1.5.5","1.5.6").replace("karma-v155","karma-v156"))
if shutil.which("node"):
    for path in pub.glob("*.js"):
        subprocess.run(["node","--check",str(path)],check=True)
