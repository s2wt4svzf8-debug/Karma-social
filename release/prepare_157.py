"""1.5.7 – remove the move ticker and keep the guest table still on tap."""
from pathlib import Path
import shutil
import subprocess
pub=Path("public")
def edit(old,new):
    global s
    if s.count(old)!=1:
        raise RuntimeError(f"{path}: unexpected input at {old[:60]!r}")
    s=s.replace(old,new)

path=pub/"game.js"
s=path.read_text()
edit("    el('last').textContent = motionBusy && motionBurnSnapshot !== null ? motionBurnSnapshot.last : g.last;\n","")
# Retain the same selection, rules and hints in both the tray and the drawer.
i=s.index("    el('play').textContent = sel.length")
controls=s[i:s.index("    el('pickup').disabled",i)]
i=s.index("    el('tip').textContent = !myturn")
hints=s[i:s.index("    syncTurnClock();",i)]
edit(controls,"    updateCardControls(p,myturn,canUp,canDown);\n")
edit(hints,"")
edit("  function clickCard(zone, j) {","""  function updateCardControls(p,myturn,canUp,canDown){
"""+controls+hints+"""  }
  function updateHandSelection(p){
    for(const id of ['hand','handGrid']){
      for(const node of el(id).children){
        if(node.dataset.zone!=='hand')continue;
        const c=p.hand[Number(node.dataset.index)];
        if(c)node.classList.toggle('selected',sel.includes(c.id));
      }
    }
    updateCardControls(p,!p.out,false,false);
  }
  function clickCard(zone, j) {""")
edit("      render();\n    } else move(0, zone, j);","      updateHandSelection(p);\n    } else move(0, zone, j);")
path.write_text(s)

path=pub/"online.js"
s=path.read_text()
edit("    $('onlineLast').textContent = room.last || '';\n","")
path.write_text(s)

path=pub/"index.html"
s=path.read_text()
for name in ('last','onlineLast'):
    edit(f'<div class="lastmove" id="{name}"></div>',"")
# Separate an actual missed drag frame from general input/landing delays.
edit("  window.addEventListener('karma-slow-reply',()=>note('slow_reply'));","""  window.addEventListener('karma-slow-reply',()=>note('slow_reply'));
  window.addEventListener('karma-slow-drag',()=>note('slow_drag'));""")
path.write_text(s)

path=pub/"gesture.js"
s=path.read_text()
edit("    if(d.frame==null)d.frame=requestAnimationFrame(()=>paintDrag(d));","""    if(d.frame==null){
      const queued=performance.now();
      d.frame=requestAnimationFrame(()=>{
        if(drag!==d)return;
        paintDrag(d);
        if(!d.reported && performance.now()-queued>100 && !document.hidden){
          d.reported=true;
          window.dispatchEvent?.(new Event('karma-slow-drag'));
        }
      });
    }""")
# Reuse fan metrics from the first measurement. During a card lift only
# read the computed appearance once per property before any layout writes.
edit("  function cloneCard(node) {","  function cloneCard(node,box) {")
edit("visual = getComputedStyle(node), r = node.getBoundingClientRect();","visual = getComputedStyle(node), r = box || node.getBoundingClientRect();\n    const width=node.offsetWidth,height=node.offsetHeight;")
for source,target in (("node.offsetWidth","width"),("node.offsetHeight","height")):
    i=s.index("    ghost.removeAttribute('id')")
    j=s.index("    return ghost;",i)
    edit(s[i:j],s[i:j].replace(source,target))
edit("  function lift(node) {","  function lift(node,box) {")
edit("    const ghost=cloneCard(node);\n    const height=node.offsetHeight;","    const ghost=cloneCard(node,box);\n    const height=parseFloat(ghost.style.height);")
edit("    lift(node);\n  }\n  document.addEventListener('pointerdown'","    lift(node,r);\n  }\n  document.addEventListener('pointerdown'")
edit("    if(hand)lift(node);","    if(hand)lift(node,r);")
path.write_text(s)
path=pub/"gesture.css"
s=path.read_text()
edit(".karmaDragSource{opacity:.42!important;}",".karmaDragSource{opacity:0!important;}")
# Keep the local special glow off the moving card layer as well.
s=s.replace("#onlineGame .pilePeek.specialShowing",":is(#onlineGame,#game) .pilePeek.specialShowing")
path.write_text(s)
path=Path("app.py")
s=path.read_text()
edit('"slow_reply","slow_frame","loop"', '"slow_reply","slow_frame","slow_drag","loop"')
path.write_text(s)

for path in (Path("app.py"),pub/"index.html",pub/"online.js",pub/"karma-config.js",pub/"sw.js"):
    s=path.read_text()
    if "1.5.6" not in s:raise RuntimeError(f"Incorrect base release in {path}")
    path.write_text(s.replace("1.5.6","1.5.7").replace("karma-v156","karma-v157"))
if shutil.which("node"):
    for path in pub.glob("*.js"):
        subprocess.run(["node","--check",str(path)],check=True)
