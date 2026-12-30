"""Build the 1.9.5.1 client on the verified 1.9.5 release."""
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
 if s.count(a)!=1: raise ValueError(('1.9.5.1 anchor mismatch',a[:90]))
 s=s.replace(a,b)
if 'VERSION = "1.9.5"' not in Path('app.py').read_text():
 raise ValueError('Expected KARMA 1.9.5')
for n in ['karma-config.js','sw.js','index.html','online.js']:
 s=read(n).replace('1.9.5','1.9.5.1').replace('karma-v195','karma-v1951')
 save(n)
Path('app.py').write_text(Path('app.py').read_text().replace('1.9.5','1.9.5.1'))
s=read('gesture.js')
change("""      cleanup();
      if(inside&&(onTable||flick))d.action?.(release);""","""      const submit=inside&&(onTable||flick);
      // Keep the painted surface alive across pointerup. Only an accepted
      // one-card hand move can take it. Capture geometry before cleanup.
      const surface=submit && d.hand && d.screen.id==='onlineGame' && d.ghost?.animate
        ? d.ghost : null;
      if(surface){
        release.pileBox=document.getElementById('onlinePile')?.lastElementChild?.getBoundingClientRect();
        release.surface={node:surface,left:d.left,top:d.top,x:d.lastX,y:d.lastY};
        d.ghost=null;
      }
      cleanup();
      try{
        if(submit)d.action?.(release);
      }finally{
        if(surface && !release.surface.claimed)surface.remove();
      }""")
save('gesture.js')

s=read('gesture.css')+"""
/* Reserve the long pile caption even when empty. Changing a count
   must not move the draw origin while a card is airborne. */
:is(#game,#onlineGame) .tabletop>.stack:nth-child(2){width:min(150px,43vw)}
.karmaDragGhost.karmaOnlineFlight{outline:none!important;box-shadow:0 3px 7px #0005!important}
"""
save('gesture.css')

s=read('online.js')
change('    if(!retain)for (const n of t.nodes) n.remove();',"""    if(!retain){
      t.glide?.cancel();
      for (const n of t.nodes) n.remove();
    }""")
change('  function startThrow(body,release) {',"""  // The finger and animation use the same fixed layer. Keep the final
  // face in the pile for reconciliation but reveal it only at landing.
  function glideToPile(t,release,node,end,timing){
    const surface=release.surface,ghost=surface.node;
    const {width:w,height:h}=release;
    const dx=end.left+(end.width-w)/2-surface.left;
    const dy=end.top+(end.height-h)/2-surface.top;
    const start='translate3d('+surface.x+'px,'+surface.y+'px,0) scale(1,1)';
    const finish='translate3d('+dx+'px,'+dy+'px,0) scale('+end.width/w+','+end.height/h+')';
    // The drag transform was !important, which would mask a WAAPI effect.
    ghost.style.setProperty('transform',start);
    ghost.classList.add('karmaOnlineFlight');
    const a=ghost.animate([{transform:start},{transform:finish}],{...timing,fill:'both'});
    const now=document.timeline?.currentTime;
    if(Number.isFinite(now)){
      try{a.startTime=now;}catch(_){}
    }
    node.style.visibility='hidden';
    t.glide=a;
    surface.claimed=true;
    const done=()=>{
      node.style.removeProperty('visibility');
      ghost.remove();
    };
    a.finished.then(done,done);
    return a;
  }
  function startThrow(body,release) {""")
change('      ? pile.lastElementChild?.getBoundingClientRect() : null;', '      ? release?.pileBox || pile.lastElementChild?.getBoundingClientRect() : null;')
change("""      const duration=release?Math.round(Math.min(232,115+Math.hypot(dx,dy)*.36)):238;""","""      const duration=release?Math.round(Math.min(334,165+Math.hypot(dx,dy)*.57)):322;
      const timing={duration,delay:i*16,easing:'cubic-bezier(.30,.28,.48,1)',fill:'backwards'};
      if(hand && cards.length===1 && r===release && release?.surface && w>0 && h>0){
        try{return glideToPile(t,release,node,end,timing);}catch(_){/* normal throw below */}
      }""")
change("      ],{duration,delay:i*16,easing:'cubic-bezier(.23,.44,.38,1)',fill:'backwards'});","      ],timing);")
change("      if (!animation || !target || animation.playState==='finished') return;","      if (!animation || animation===t.glide || !target || animation.playState==='finished') return;")
s=s.replace("duration:290,delay,easing:'cubic-bezier(.23,.44,.38,1)'","duration:290,delay,easing:'cubic-bezier(.30,.28,.48,1)'")
save('online.js')
s=read('game.js')
change("duration,delay,easing:'cubic-bezier(.23,.44,.38,1)'","duration,delay,easing:'cubic-bezier(.30,.28,.48,1)'")
change("""      ? Math.round(Math.min(232,115+Math.hypot(release.x-snapshot.pile.x,release.y-snapshot.pile.y)*.36))
      : 238;""","""      ? Math.round(Math.min(334,165+Math.hypot(release.x-snapshot.pile.x,release.y-snapshot.pile.y)*.57))
      : 322;""")
save('game.js')
s=read('gesture.css')+"""
/* Keep both stacks on the same baseline when a special hides the clock. */
:is(#game,#onlineGame) .tabletop>.stack:nth-child(2)>.stacklabel{
  width:max-content;max-width:min(192px,54vw);font-size:clamp(8px,2.52vw,10px)
}
:is(#game,#onlineGame) .status:has(.turnClock[hidden]){gap:0}
:is(#game,#onlineGame) .status:has(.turnClock[hidden])::before{content:"";height:21.2px;width:0}
@media(max-height:650px){
  :is(#game,#onlineGame) .status:has(.turnClock[hidden])::before{height:18.1px}
}
"""
save('gesture.css')
s=read('card-experience.js')
change("duration: 310, easing: 'cubic-bezier(.18,.75,.3,1)'","duration: 310, easing: 'cubic-bezier(.30,.28,.48,1)'")
change("""        duration: 190,
        easing: 'cubic-bezier(.18,.75,.3,1)',""","""        duration: 215,
        easing: 'cubic-bezier(.28,.34,.44,1)',""")
change("duration:flight,fill:'forwards',easing:'cubic-bezier(.27,.44,.44,1)'","duration:flight,fill:'forwards',easing:'cubic-bezier(.30,.28,.48,1)'")
save('card-experience.js')
# Finalize shop navigation before the first scrollTop write can force layout.
s=read('game.js')
change("""    el('modal').classList.toggle('collectionShopModal', profileTab === 'shop');
    mountShopTabs();
    if (profileTab === 'ranked')""","""    if (profileTab === 'ranked')""")
change("""    el('modal').classList.add('visible');
    el('modalBody').scrollTop = 0;""","""    if (type === 'profile' && profileTab === 'shop') {
      el('modal').classList.add('collectionShopModal');
      mountShopTabs();
    }
    el('modal').classList.add('visible');
    el('modalBody').scrollTop = 0;""")
change("""    const previousTab = profileTab;
    profileTab = tab;""","""    const previousTab = profileTab;
    const scroll = previousTab === tab ? body.scrollTop : 0;
    profileTab = tab;""")
change("""    const scroll = body.scrollTop;
    body
      .querySelectorAll('[data-profile-tab]')""","""    body
      .querySelectorAll('[data-profile-tab]')""")
save('game.js')
