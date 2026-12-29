"""Handle short input streams without manufacturing a second move."""
from pathlib import Path
import gzip

def write(path, text):
    path.write_text(text)
    if path.parent.name == "public" and path.name != "sw.js":
        path.with_suffix(path.suffix+".gz").write_bytes(gzip.compress(text.encode(),mtime=0))

def gestures(s):
    def edit(old,new):
        nonlocal s
        assert s.count(old)==1, old
        s=s.replace(old,new)

    # Keep the pointer on its original button even when it leaves the tray
    # before the first move. Horizontal browsing still uses elementFromPoint.
    edit("    if(hand)lift(node,r);", """    if(e.pointerType==='mouse' && action){
      try{node.setPointerCapture?.(e.pointerId);}catch(_){}
    }
    if(hand)lift(node,r);""")
    # Use the same release path when a fast upward flick reaches pointerup
    # with no intermediate move delivered. Never promote taps or scrubbing.
    edit("""    if(d.ghost){
      const r=d.center?.getBoundingClientRect(),app=d.screen.getBoundingClientRect(),
        dx=e.clientX-d.x,dy=e.clientY-d.y;""","""    const dx=e.clientX-d.x,dy=e.clientY-d.y;
    const flick=dy<=-78 && Math.abs(dy)>=Math.abs(dx)*.8;
    if(d.ghost || (flick && d.action && !d.scrubbed)){
      const r=d.center?.getBoundingClientRect(),app=d.screen.getBoundingClientRect();""")
    edit("      const flick=dy<=-78&&Math.abs(dy)>=Math.abs(dx)*.8;","")
    edit("""      const width=parseFloat(d.ghost.style.width),height=parseFloat(d.ghost.style.height);
      const blend=Math.min(d.blend,Math.max(0,1-Math.hypot(dx,dy)/65));
      const release={x:e.clientX-d.ox+width/2,y:e.clientY-d.oy+height/2-d.rise*blend,""","""      const width=d.ghost?parseFloat(d.ghost.style.width):d.node.offsetWidth;
      const height=d.ghost?parseFloat(d.ghost.style.height):d.node.offsetHeight;
      const blend=Math.min(d.blend??0,Math.max(0,1-Math.hypot(dx,dy)/65));
      const release={x:e.clientX-d.ox+width/2,y:e.clientY-d.oy+height/2-(d.rise||0)*blend,""")
    return s

if __name__=="__main__":
    pub=Path("public")
    p=pub/"gesture.js"
    write(p,gestures(p.read_text()))
    for p in [Path("app.py"),*(pub/f for f in ("index.html","online.js","karma-config.js","sw.js"))]:
        s=p.read_text()
        assert "1.9.0" in s
        write(p,s.replace("1.9.0","1.9.1").replace("karma-v190","karma-v191"))
