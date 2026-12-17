"""KARMA 1.5.1. Stable card faces and a continuous deal."""
from pathlib import Path
pub=Path('public')
js=pub/'card-experience.js'
s=js.read_text()
a=s.index('    dests.forEach(({ target, face, hide }')
b=s.index('    const timer = setTimeout',a)
assert 'ghost.className' in s[a:b]
s=s[:a]+"""    // Read all geometry before writing to the animation layer.
    const plan=dests.map(({target,face,hide})=>{
      const r=target.getBoundingClientRect(), style=getComputedStyle(target);
      const angle=parseFloat(style.getPropertyValue('--fan-rotation'))||0;
      const w=hide ? parseFloat(style.width) : Math.min(42,r.width);
      const h=hide ? parseFloat(style.height) : w*1.43;
      const scale=hide && !target.parentElement.classList.contains('myHand') ? r.width/w : 1;
      const ghost=document.createElement('div');
      ghost.className='playing motionCard karmaDealCard';
      ghost.setAttribute('aria-hidden','true');
      if(face){
        // Only visible table cards and the local hand have face markup.
        if(target.classList.contains('red'))ghost.classList.add('red');
        for(const child of target.children){
          const copy=child.cloneNode(true), text=getComputedStyle(child);
          for(const k of ['fontSize','fontWeight','lineHeight','letterSpacing','alignSelf','whiteSpace'])
            copy.style[k]=text[k];
          ghost.append(copy);
        }
      } else ghost.classList.add('back');
      Object.assign(ghost.style,{width:w+'px',minWidth:'0',height:h+'px',opacity:'0',
        left:(fromX-base.left-w/2)+'px',top:(fromY-base.top-h/2)+'px',
        borderRadius:hide?style.borderRadius:'5px',padding:face?style.padding:'0'});
      return {target,face,hide,ghost,angle,scale,dx:r.left+r.width/2-fromX,dy:r.top+r.height/2-fromY};
    });
    layer.setAttribute('aria-hidden','true');
    layer.append(...plan.map(p=>p.ghost));
    plan.forEach(({target,ghost,angle,scale,dx,dy,hide,face},i)=>{
      const delay=i*step;
      countTimers.push(setTimeout(()=>paintCount(startCount-i-1),delay+Math.min(120,flight*.3)));
      // One timeline. The flying face and its destination swap on the same frame.
      const pose=(x,y,a,s,sx=1)=>'translate('+x+'px,'+y+'px) rotate('+a+'deg) scale('+s*sx+','+s+')';
      anims.push(ghost.animate([
        {opacity:0,transform:pose(0,0,-8,.88,face ? 0.18 : 1),offset:0},
        {opacity:1,transform:pose(dx*.16,dy*.16-5,-4,.93,face ? 0.65 : 1),offset:.14},
        {opacity:1,transform:pose(dx*.68,dy*.68-9,3,scale+.04),offset:.53},
        {opacity:hide?1:0,transform:pose(dx,dy,angle,scale),offset:1}
      ],{delay,duration:flight,fill:'backwards',easing:'cubic-bezier(.27,.53,.42,1)'}));
      if(hide)anims.push(target.animate([{visibility:'hidden'},{visibility:'hidden'}],
        {duration:delay+flight,fill:'none'}));
    });
""" +s[b:]
js.write_text(s)
css=pub/'card-experience.css'
with css.open('a') as f:f.write("""
/* Keep the paper and ink paired even when the browser chooses a dark palette. */
.playing:not(.back):not(.blank) {
  color-scheme:only light;
  -webkit-appearance:none; appearance:none;
  background:#f7f5ee linear-gradient(#f7f5ee,#f7f5ee) !important;
  color:#1a2731 !important;
}
.playing.red:not(.back):not(.blank) {color:#d33250 !important}
.playing:not(.back):not(.blank) :is(.corner,.centerSuit,.lowcorner) {
  color:inherit !important; -webkit-text-fill-color:currentColor !important;
}
.karmaDealLayer .karmaDealCard {transition:none!important;animation:none!important}
""")
for p in (Path('app.py'),pub/'index.html',pub/'online.js',pub/'karma-config.js',pub/'sw.js'):
    s=p.read_text()
    assert '1.5.0' in s,p
    p.write_text(s.replace('1.5.0','1.5.1').replace('karma-v150','karma-v151'))
print('KARMA 1.5.1 card faces and deal ready')
# Prevent automatic page-wide palette remapping before external styles load.
page=pub/'index.html'
page.write_text(page.read_text().replace('<head>','<head>\n<meta name="color-scheme" content="only light">',1))
