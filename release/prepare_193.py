"""KARMA 1.9.3. Apply only to the assembled, tested 1.9.2 build."""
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
        raise ValueError(('1.9.3 anchor mismatch', old[:80]))
    s = s.replace(old, new)

def block(start, end, new):
    a = s.index(start)
    change(s[a:s.index(end,a)],new)

for p in (Path('app.py'), *(public / n for n in ('sw.js','index.html','online.js','karma-config.js'))):
    s = p.read_text()
    assert '1.9.2' in s
    write(p,s.replace('1.9.2','1.9.3').replace('karma-v192','karma-v193'))

p=public/'game.js'
s=p.read_text()
# Share exactly the same eligibility calculation for reused and newly created buttons.
block("  function card(c, cls = '', zone = '', i = 0) {", "    const inner = `<span", """  function specialFace(c) {
    if(gameConfig.variant!=='chaos')return false;
    const rule=CHAOS_RULES.find(([key,rank])=>rank===c.r && isChaos(key));
    return !!rule && !(['switch','shuffle'].includes(rule[0]) && g?.chaosUsed?.[0]?.[rule[0]]);
  }
  function card(c, cls = '', zone = '', i = 0) {
    if (!c) return `<div class="playing blank ${cls}">—</div>`;
    if ((zone==='hand'||zone==='up') && specialFace(c)) cls+=' chaosSpecial';
""")
# Measure before changing the board. A new deal clears the tray so it can never
# reuse nodes from an earlier match, even if the same cards were dealt.
change("  let reactionGame, reactionEnded;", """  let reactionGame, reactionEnded;
  function planHand(tray,all,shown){
    const slots=shown.length===all.length ? undefined : shown.map(c=>all.indexOf(c));
    const key=[innerWidth,innerHeight,all.length,slots?.join(','),...shown.map(c=>c.id)].join('|');
    const changed=tray.dataset.localFan!==key || tray.childElementCount!==(shown.length||1);
    const before=changed && opts.animations ? window.KarmaCards?.snapshot(tray) : null;
    return {tray,slots,key,changed,before,width:changed?tray.clientWidth:0};
  }
  function paintHand(plan,all,shown,active,gridOpen){
    const {tray,slots,key,changed,width}=plan;
    const classes=c=>(sel.includes(c.id)?'selected ':'')+(active && can(c)?'pickable':'');
    const markup=()=>shown.map((c,j)=>card(c,classes(c),'hand',slots?.[j]??j)).join('');
    const faces=shown.length && (changed||gridOpen) ? markup() : '';
    if(!shown.length){
      mountZone(tray,`<span class="tip">${motionBusy && all.length ? 'Kortos atskrenda…' : 'Ranka tuščia – rinkis kortą ant stalo'}</span>`);
    }else if(changed){
      zoneCache.delete(tray);
      tray.innerHTML=faces;
    }else{
      shown.forEach((c,j)=>{
        const list=tray.children[j].classList;
        list.toggle('selected',sel.includes(c.id));
        list.toggle('pickable',!!active && !!can(c));
        list.toggle('chaosSpecial',specialFace(c));
      });
    }
    if(gridOpen)el('handGrid').innerHTML=faces||'<p class="tip">Ranka tuščia – žaisk nuo stalo.</p>';
    if(!changed)return tray.dataset.scrollable==='true';
    const fallback=fitHand(all.length,width);
    const scrollable=window.KarmaCards?.layout(tray,all.length,width,slots)??fallback;
    tray.dataset.localFan=key;
    return scrollable;
  }""")
block("    const previousHand = window.KarmaCards?.snapshot(el('hand'));","    const p = g.players[0],\n      myturn", """    const gridOpen=el('handOverlay').classList.contains('visible');
    const prevGridScroll=gridOpen?el('handGrid').scrollTop:0;
""")
change("    const visibleHandSize = (i) =>","    const plan=planHand(el('hand'),p.hand,visibleHand);\n    const visibleHandSize = (i) =>")
block("    el('hand').innerHTML = visibleHand.length","    el('handCount').textContent =", """    const handScrollable=paintHand(plan,p.hand,visibleHand,myturn,gridOpen);
""")
change("    syncTurnClock();\n  }\n  function toast", """    syncTurnClock();
    if(gridOpen)el('handGrid').scrollTop=prevGridScroll;
    if(plan.before?.size)window.KarmaCards?.settle(plan.tray,plan.before);
  }
  function toast""")
# An in-progress refill has gaps for the incoming cards even during a resize.
block("      const n = el('hand').querySelectorAll(':scope > .playing').length;", "    }\n  }\n  document.addEventListener('visibilitychange'", """      const tray=el('hand'), all=g.players[0].hand;
      const nodes=Array.from(tray.querySelectorAll(':scope > .playing'));
      const slots=all.length===nodes.length?undefined:nodes.map(n=>Number(n.dataset.index));
      const width=tray.clientWidth;
      fitHand(all.length,width);
      window.KarmaCards?.layout(tray,all.length,width,slots);
      delete tray.dataset.localFan;
""")
change("    const dest = targetHand(i),\n      shots = [];", """    const tray=i===0 && !el('handOverlay').classList.contains('visible') && el('hand');
    const all=g.players[i].hand;
    const fan=tray && window.KarmaCards?.fanGeometry?.(tray.clientWidth,all.length);
    const box=fan && rectOf(tray);
    const dest=targetHand(i), shots=[];
    function landing(c){
      const index=box ? all.findIndex(v=>v.id===c.id) : -1;
      if(index<0)return dest;
      const slot=fan.slot(index);
      return {...slot,fan,x:box.x+slot.left+slot.width/2,y:box.y+slot.top+slot.height/2};
    }""")
change("          to: dest,\n          html: card(c),","          to: landing(c),\n          html: card(c),")
# The original timer could cut off a flight whose first compositor frame
# was late. Finish on the animation boundary with a fallback for paused tabs.
change("    node.animate([\n      {transform:'translate3d(0,0,0) scale(1) rotate(0deg)',opacity:1},", """    const flight=node.animate([
      {transform:'translate3d(0,0,0) scale(1) rotate(0deg)',opacity:1},""")
change("    return delay + duration;", """    layer.flights.push(flight.finished.catch(()=>{}));
    return delay + duration;""")
change("    layer.id = 'motionLayer';", """    layer.id = 'motionLayer';
    layer.flights=[];""")
change("    motionTimer = setTimeout(() => {\n      if (motionSerial !== mySerial) return;", """    const complete=()=>{
      if (motionSerial !== mySerial) return;""")
change("    }, dur + 24);", """    };
    motionTimer=setTimeout(complete,layer.flights.length?dur+180:0);
    if(layer.flights.length)Promise.all(layer.flights).then(complete);
    return layer.flights;""")
change("    runMotion(shots);\n    // Resolve", """    const flights=runMotion(shots);
    // Resolve""")
change("      motionRevealTimer = setTimeout(\n        () => {", """      const reveal=()=>{""")
i=s.index('      const reveal=()=>{',s.index('const flights=runMotion'))
j=s.index('          render();',i)+len('          render();')
change(s[j:s.index('    }\n  }\n  function animatedPickup',j)],"""
      };
      if(flights.length)Promise.all(flights.slice(0,snapshot.sources.length)).then(reveal);
""")
for obsolete in ('    motionRevealTimer = null,','    clearTimeout(motionRevealTimer);','    motionRevealTimer = null;'):
    change(obsolete+'\n','')
write(p,s)

p=public/'online.js'
s=p.read_text()
# Read the fan before the first player/label write, settle after all changes.
start=s.index('    const full=arrival?.incoming')
end=s.index('    if(!reposition){',start)
geometry=s[start:end]
change(s[start:end],'')
hand="    const hand = arrival ? (you.hand||[]).filter(c=>arrival.before.has(c.id)) : you.hand||[];"
change(hand,'')
change("    const variant=room.rules?.layout||'';",hand+'\n'+geometry+"""    const fanWidth=reposition?tray.clientWidth:0;
    const variant=room.rules?.layout||'';""")
change('      const fanWidth=tray.clientWidth;','')
change('      window.KarmaCards?.settle(tray,previousHand,incomingSource);','')
change("    paintThrow();\n  }\n  let finalRevealKey", """    paintThrow();
    if(reposition)window.KarmaCards?.settle(tray,previousHand,incomingSource);
  }
  let finalRevealKey""")
# Rebuild the markup for a changed face only. Bound the cache to the current
# hand, avoid retaining other hands after a match, and preserve the drawer.
change("  let drawerMarkup='';", """  let drawerMarkup='';
  let faceCache=new Map();
  function handFaces(hand,active,pile){
    const next=new Map(), markup=[];
    for(const c of hand){
      const cls=chaosClass(c)+' '+(selected.has(c.id)?'selected ':'')+
        (active && window.KarmaRules.valid(c,pile.at(-1),room.rules.equal)?'pickable':'');
      let item=faceCache.get(c.id);
      if(!item || item.cls!==cls || item.r!==c.r || item.s!==c.s){
        item={r:c.r,s:c.s,cls,html:card(c,cls,`data-online-card="${quote(c.id)}"`,true)};
      }
      next.set(c.id,item);
      markup.push(item.html);
    }
    faceCache=next;
    return markup.join('');
  }""")
block('    const handMarkup = hand.length','      : arrival?.incoming.length ?',"""    const handMarkup = hand.length
      ? handFaces(hand,active,pile)
""")
change("    if (which !== 'onlineGame') { resetArrival();", "    if (which !== 'onlineGame') { faceCache.clear(); resetArrival();")
change("    if(prevScroll!==null)drawer.scrollTop=prevScroll;","")
change("    if(reposition)window.KarmaCards?.settle", """    if(prevScroll!==null)drawer.scrollTop=prevScroll;
    if(reposition)window.KarmaCards?.settle""")
# Do not write to disabled buttons or reinsert text for an unchanged turn.
change("    $('onlinePlayBtn').textContent = selected.size ? `Mesti pasirinktas (${selected.size})` : 'Mesti kortą';\n    $('onlineDrawerPlay').textContent = $('onlinePlayBtn').textContent;", """    const label=selected.size ? `Mesti pasirinktas (${selected.size})` : 'Mesti kortą';
    for(const id of ['onlinePlayBtn','onlineDrawerPlay']){
      const n=$(id);
      if(n.textContent!==label)n.textContent=label;
    }""")
import re
a=s.index('  function playControls(')
b=s.index('  let finalRevealKey',a)
body=s[a:b]
body=re.sub(r"    (\$\('[A-Za-z]+'\))\.disabled = ([^;]+);",r"    setDisabled(\1,\2);",body)
change(s[a:b],body)
change('  function paintSelection(hand){',"""  function setDisabled(node,value){
    if(node.disabled!==value)node.disabled=value;
  }
  function paintSelection(hand){""")
# Capture all destinations before starting any pile animation or writing classes.
change("  function flyToPile(last,shown,sources,pileRect){\n    const rects=shown.map(motionRect);","  function flyToPile(last,shown,sources,pileRect,rects=shown.map(motionRect)){")
change("    flyToPile(last,shown,shot.sources,pileRect);\n    transferHands(prev,packet,shot);","""    const rects=shown.map(motionRect);
    transferHands(prev,packet,shot);
    flyToPile(last,shown,shot.sources,pileRect,rects);""")
write(p,s)
