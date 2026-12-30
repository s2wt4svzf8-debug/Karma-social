"""Build the 1.9.5 client on the verified 1.9.4 release."""
from pathlib import Path
import gzip
public=Path('public')
def read(name):return (public/name).read_text()
def save(name):
 p=public/name
 p.write_text(s)
 if name!='sw.js': Path(str(p)+'.gz').write_bytes(gzip.compress(s.encode(),mtime=0))
def change(a,b):
 global s
 if s.count(a)!=1: raise ValueError(('1.9.5 anchor mismatch',a[:90]))
 s=s.replace(a,b)
if 'VERSION = "1.9.4"' not in Path('app.py').read_text():
 raise ValueError('Expected KARMA 1.9.4')
for n in ['karma-config.js','sw.js','index.html','online.js']:
 s=read(n).replace('1.9.4','1.9.5').replace('karma-v194','karma-v195')
 save(n)
Path('app.py').write_text(Path('app.py').read_text().replace('1.9.4','1.9.5'))
s=read('game.js')
change('    const app = layer.appRect ||= rectOf(\'.app\');',"""    const app = layer.appRect ||= rectOf(layer);""")
change('    const w = to.fan ? to.width : Math.max(48, Math.min(68, from.width || 62)),\n      h = to.fan ? to.height : w * 1.44;',"""    // Rasterize the face at its actual resting size. Scale in both axes
    // from the released hand card, including compact two-row hands.
    const w = to.fan || to.discard ? to.width : Math.max(48, Math.min(68, from.width || 62)),
      h = to.fan || to.discard ? to.height : w * 1.44;
    const startScale=to.discard && from.released ? (from.width/w)+','+(from.height/h) : '1';""")
change("      {transform:'translate3d(0,0,0) scale(1) rotate(0deg)',opacity:1},","      {transform:'translate3d(0,0,0) scale('+startScale+') rotate(0deg)',opacity:1},")
change('      snapshot.sources[index].from = release;', '      snapshot.sources[index].from = {...release,released:true};')
change("""    const pile = centerOf('#pile') || snapshot.pile;
    const shots = snapshot.sources.map((src, j) => ({
      from: src.from,
      to: pile,""","""    const pile = centerOf('#pile') || snapshot.pile;
    // The pile button is wider than its cards. Aim at each actual face,
    // preserving the rotation of the two lower cards on a group throw.
    const targets=Array.from(el('pile').querySelectorAll('.motionArriving')).map(n=>{
      const r=n.getBoundingClientRect();
      if(!r.width || !r.height)return pile;
      const t=getComputedStyle(n).transform;
      const m=t==='none'?null:new DOMMatrixReadOnly(t);
      return {discard:true,x:r.left+r.width/2,y:r.top+r.height/2,
        width:n.offsetWidth,height:n.offsetHeight,angle:m?Math.atan2(m.b,m.a)*180/Math.PI:0};
    });
    const shots = snapshot.sources.map((src, j) => ({
      from: src.from,
      to: targets[targets.length-snapshot.sources.length+j] || pile,""")
change('    const hand = targetHand(snapshot.i);','    const hand = drawn && (!fan || incoming.length<drawn) ? targetHand(snapshot.i) : null;')
change("""    el('game').style.setProperty('--table-scale', String(scale));
    el('game').style.setProperty('--table-row-h', tableCardHeight + 'px');
    el('game').style.setProperty('--table-slot-w', Math.ceil(68 * scale) + 'px');""","""    const style=el('game').style;
    if(style.getPropertyValue('--table-scale')!==String(scale)){
      style.setProperty('--table-scale', String(scale));
      style.setProperty('--table-row-h', tableCardHeight + 'px');
      style.setProperty('--table-slot-w', Math.ceil(68 * scale) + 'px');
    }""")
change('  function paintHand(plan,all,shown,active,gridOpen){',"""  // The slot index can change when a card is played or a draw is sorted.
  // Keep the face and its animation attached to the same rank and suit.
  function syncLocalFan(tray,shown,slots,classes){
    const labels=shown.map(c=>c.r+c.s);
    const wanted=new Set(labels), retained=new Map();
    for(const n of Array.from(tray.children)){
      const label=n.getAttribute('aria-label');
      if(wanted.has(label))retained.set(label,n);
      else n.remove();
    }
    const missing=[];
    shown.forEach((c,j)=>{
      if(!retained.has(labels[j]))missing.push(card(c,classes(c),'hand',slots?.[j]??j));
    });
    if(missing.length){
      const temp=document.createElement('template');
      temp.innerHTML=missing.join('');
      for(const n of temp.content.children)retained.set(n.getAttribute('aria-label'),n);
    }
    shown.forEach((c,j)=>{
      const n=retained.get(labels[j]),index=String(slots?.[j]??j);
      if(n.dataset.index!==index)n.dataset.index=index;
      if(tray.children[j]!==n)tray.insertBefore(n,tray.children[j]||null);
    });
  }
  function paintHand(plan,all,shown,active,gridOpen){""")
change("    const faces=shown.length && (changed||gridOpen) ? markup() : '';","""    const reuse=changed && shown.length && tray.firstElementChild?.dataset.zone==='hand'
      && new Set(shown.map(c=>c.r+c.s)).size===shown.length;
    const faces=shown.length && ((changed&&!reuse)||gridOpen) ? markup() : '';""")
change("""    }else if(changed){
      zoneCache.delete(tray);
      tray.innerHTML=faces;
    }else{
      shown.forEach""","""    }else if(changed&&!reuse){
      zoneCache.delete(tray);
      tray.innerHTML=faces;
    }else{
      if(reuse)syncLocalFan(tray,shown,slots,classes);
      shown.forEach""")
change("    mountZone(el('opponents'),g.players", """    const seats=el('opponents');
    const structure=JSON.stringify([isDuo(),g.players.slice(1).map(o=>[o.name,o.face,o.out,o.up,o.down.map(Boolean)])]);
    if(seatStructure!==structure || seats.childElementCount!==g.players.length-1){
      seatStructure=structure;
      // Refresh dynamic fields even if the cached initial markup matches.
      zoneCache.delete(seats);
      mountZone(seats,g.players""")
change("""      .join(''));
    mountZone(el('deck'),shownDeckCount""","""      .join(''));
    }else{
      for(let i=1;i<g.players.length;i++){
        const seat=seats.children[i-1];
        seat.classList.toggle('current',g.turn===i && !g.ended);
        const info=seat.querySelector('.oppinfo');
        const label=(isDuo()?(i===2?'Draugas · ':'Varžovas · '):'')+visibleHandSize(i)+' rankoje';
        if(info.dataset.seatLabel!==label){
          info.textContent=label;
          info.dataset.seatLabel=label;
        }
      }
    }
    mountZone(el('deck'),shownDeckCount""")
change("    el('pile').innerHTML = pileShown.length","    mountZone(el('pile'),pileShown.length")
change('      : `<div class="playing blank">+</div>`;\n    if (motionBusy && motionArrivingCount) {','''      : `<div class="playing blank">+</div>`);
    if (motionBusy && motionArrivingCount) {''')
change("      arrivalCards.slice(-motionArrivingCount).forEach((node) => node.classList.add('motionArriving'));","""      arrivalCards.forEach((node,i)=>node.classList.toggle('motionArriving',i>=arrivalCards.length-motionArrivingCount));
    }else{
      el('pile').querySelectorAll?.('.motionArriving').forEach(n=>n.classList.remove('motionArriving'));""")
change('  let reactionGame, reactionEnded;', '  let reactionGame, reactionEnded, seatStructure;')
# Skip repeated labels, allowing i18n to update only changed text.
for name in ['deckcount','handCount','openHand','handlabel','step','powerCoins']:
 prefix="    el('"+name+"').textContent = "
 i=s.index(prefix,s.index('  function render() {'))
 old=s[i:s.index('\n',i)]
 new=old.replace(prefix,"    localLabel('"+name+"',")[:-1]+');'
 s=s[:i]+new+s[i+len(old):]
change('  function planHand(tray,all,shown){',"""  function localLabel(id,text){
    const node=el(id);
    if(node.textContent!==text)node.textContent=text;
  }
  function planHand(tray,all,shown){""")
save('game.js')
s=read('gesture.js')
change('    if(d.frame!=null)cancelAnimationFrame(d.frame);','''    if(d.frame!=null)cancelAnimationFrame(d.frame);
    if(d.scrubFrame!=null)cancelAnimationFrame(d.scrubFrame);''')
change("  document.addEventListener('pointerdown',e=>{","""  // At high touch sample rates, hit-test and build at most one preview
  // per refresh. Flush the last horizontal sample before a vertical lift.
  function flushScrub(d){
    if(d.scrubFrame!=null)cancelAnimationFrame(d.scrubFrame);
    d.scrubFrame=null;
    const point=d.scrubPoint;
    d.scrubPoint=null;
    if(!point || drag!==d || !eligible(d.node))return;
    const next=document.elementFromPoint(point.clientX,point.clientY)?.closest(handSelector);
    if(next && next!==d.node && next.closest('.screen.on')===d.screen && eligible(next))setCard(d,next,point);
  }
  function queueScrub(d,e){
    d.scrubbed=true;
    d.scrubPoint={clientX:e.clientX,clientY:e.clientY};
    if(typeof requestAnimationFrame!=='function')return flushScrub(d);
    if(d.scrubFrame==null)d.scrubFrame=requestAnimationFrame(()=>{
      d.scrubFrame=null;
      flushScrub(d);
    });
  }
  document.addEventListener('pointerdown',e=>{""")
change("""      if(d.hand && dy>-8 && Math.abs(dx)>7 && Math.abs(dx)>Math.abs(dy)*1.15){
        const next=document.elementFromPoint(e.clientX,e.clientY)?.closest(handSelector);
        d.scrubbed=true;
        if(next&&next!==d.node&&next.closest('.screen.on')===d.screen&&eligible(next))setCard(d,next,e);""","""      if(d.scrubPoint && dy<=-8){
        flushScrub(d);
        dx=e.clientX-d.x;dy=e.clientY-d.y;
      }
      if(d.hand && dy>-8 && (d.scrubPoint || (Math.abs(dx)>7 && Math.abs(dx)>Math.abs(dy)*1.15))){
        queueScrub(d,e);""")
change("""    d.ghost.style.setProperty('transform','translate3d('+devicePixel(d.tx)+'px,'+devicePixel(d.ty)+'px,0) scale(1)','important');""","""    const x=devicePixel(d.tx),y=devicePixel(d.ty);
    if(x===d.lastX && y===d.lastY)return;
    d.lastX=x;d.lastY=y;
    d.ghost.style.setProperty('transform','translate3d('+x+'px,'+y+'px,0) scale(1)','important');""")
change("      ghost.classList.add('karmaDragGhost');","""      ghost.classList.add('karmaDragGhost');
      // Release the inline shadow copied for the raised preview.
      ghost.style.removeProperty?.('box-shadow');""")
save('gesture.js')
s=read('gesture.css')
s+="""
/* One shadow per raised card. Keep the glow off the moving layer. */
.karmaPeekGhost::after{box-shadow:0 5px 9px #0005}
.karmaDragGhost{filter:none!important;box-shadow:0 5px 10px #0006!important}
#onlinePile>.karmaPendingThrow,#onlinePile>.karmaLanding,.karmaOnlineFlight,.motionCard{
  -webkit-backface-visibility:hidden;backface-visibility:hidden;
}
#onlinePile>.karmaPendingThrow,#onlinePile>.karmaLanding{will-change:transform}
"""
save('gesture.css')
s=read('card-experience.js')
change("    const slot=i=>{","    const dpr=globalThis.devicePixelRatio||1;\n    const slot=i=>{")
change('      const dpr=globalThis.devicePixelRatio||1;\n','')
change("""      c.style.setProperty('--fan-left',p.left+'px');
      c.style.setProperty('--fan-top',p.top+'px');
      c.style.setProperty('--fan-rotation',p.angle+'deg');
      c.style.setProperty('--fan-z', String(i + 1));""","""      const set=(prop,value)=>{
        if(c.style.getPropertyValue(prop)!==value)c.style.setProperty(prop,value);
      };
      set('--fan-left',p.left+'px');
      set('--fan-top',p.top+'px');
      set('--fan-rotation',p.angle+'deg');
      set('--fan-z',String(i+1));""")
save('card-experience.js')
s=(public/'online.js').read_text()
change('    const nodes=cards.map(c=>{',"""    // The top face (including the empty placeholder) is unrotated.
    // Read its footprint with the sources, before hiding or appending nodes.
    const dest=animationsOn() && Element.prototype.animate
      ? pile.lastElementChild?.getBoundingClientRect() : null;
    const nodes=cards.map(c=>{""")
change("""    const end=pile.getBoundingClientRect();
    const w=nodes[0].offsetWidth||end.width||64;
    const h=nodes[0].offsetHeight||end.height;""","""    const end=dest?.width && dest.height ? dest : nodes[nodes.length-1].getBoundingClientRect();
    const w=end.width||64, h=end.height||96;""")
change("""    for (const id of ['onlineHand','onlineHandGrid','onlineOwnTable']) {
      for (const n of $(id).querySelectorAll('[data-online-card],[data-online-table],.cardslot>.playing:last-child')) {""","""    for (const id of (t.zone==='hand' ? ['onlineHand','onlineHandGrid'] : ['onlineOwnTable'])) {
      for (const n of $(id).querySelectorAll(t.zone==='hand'?'[data-online-card]':'.cardslot>.playing:last-child')) {""")
save('online.js')
