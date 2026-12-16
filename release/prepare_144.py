"""Synchronize displayed hands with card transfers."""
from pathlib import Path
import shutil
import subprocess

pub = Path("public")
online = pub / "online.js"
game = pub / "game.js"

def edit(path, old, new):
    s = path.read_text()
    if s.count(old) != 1:
        raise RuntimeError(f"{path}: unexpected anchor {old[:80]!r}")
    path.write_text(s.replace(old, new, 1))

# Keep a presentation-only snapshot. Never delay or rewrite actual room state.
edit(online, "  function boardFlight(from,to,html,delay=0,target=null) {", """
  let arrival=null;
  function resetArrival(){
    const t=arrival;
    arrival=null;
    if(t)for(const a of t.animations)a.cancel();
  }
  function stageHands(prev,next,shot,restoring){
    const key=next.matchId+':'+next.moves;
    if(arrival && (restoring || next.phase!=='playing' || arrival.key!==key))resetArrival();
    if(arrival || restoring || next.phase!=='playing' || !prev || prev.matchId!==next.matchId ||
       prev.phase!=='playing' || next.moves!==prev.moves+1)return;
    const special=next.specialUntil && next.specialUntil>next.now;
    if(!shot && !special)return;
    const before=new Set((prev.players[prev.you].hand||[]).map(c=>c.id));
    const incoming=(next.players[next.you].hand||[]).filter(c=>!before.has(c.id));
    const draw=Math.max(0,prev.deckCount-next.deckCount);
    const counts=next.players.map((p,i)=>{
      // A three can refill the thrower's hand AND send the pile to another seat.
      const gain=Math.max(0,p.handCount-prev.players[i].handCount);
      return p.handCount-(i===prev.turn?Math.max(draw,gain):gain);
    });
    if(!incoming.length && !draw && counts.every((n,i)=>n===next.players[i].handCount))return;
    arrival={key,before,incoming,counts,draw,animations:[],deck:prev.deckCount};
  }
  function finishArrival(t){
    if(!t || t!==arrival)return;
    arrival=null;
    if(room && room.phase==='playing' && t.key===room.matchId+':'+room.moves &&
       $('onlineGame').classList.contains('on'))playView();
  }
  function transferHands(prev,packet,shot){
    const t=arrival;
    if(!t || t.started)return;
    t.started=true;
    if(!shot){finishArrival(t);return;}
    const track=a=>{if(a)t.animations.push(a);};
    const oldPile=new Set((prev.pile||[]).map(c=>c.id));
    const delay=shot.afterSpecial || !packet.lastCards?.length ? 0 :
      (shot.sources.length?290:Math.max(0,shot.remaining||0));
    const tray=$('onlineHandOverlay').classList.contains('visible')?$('onlineHandGrid'):$('onlineHand');
    const dest=motionRect(tray);
    // Keep large pickups bounded. The full batch appears together at landing.
    const shown=t.incoming.slice(-7);
    shown.forEach((c,i)=>{
      const x=(i-(shown.length-1)/2)*Math.min(24,dest.width/9);
      const origin=oldPile.has(c.id)||!t.draw?shot.pile:shot.deck;
      track(boardFlight(origin,{top:dest.top,width:dest.width,height:dest.height,left:dest.left+x},card(c),delay+i*24));
    });
    packet.players.forEach((p,i)=>{
      if(i===packet.you)return;
      const n=p.handCount-t.counts[i];
      const origin=i===prev.turn && t.draw ? shot.deck : shot.pile;
      for(let k=0;k<Math.min(n,4);k++)
        track(boardFlight(origin,motionRect(seatNode(i,packet.you)),'<div class="playing back"></div>',delay+k*28));
    });
    Promise.all(t.animations.map(a=>a.finished.catch(()=>{}))).then(()=>finishArrival(t));
  }
  function boardFlight(from,to,html,delay=0,target=null) {""")
edit(online,'    a.onfinish=done;a.oncancel=done;',"""    a.finished.then(done,done);
    return a;""")
s=online.read_text()
edit(online,s[s.index('    const oldHand=prev.players',s.index('  function animateBoard')):s.index('  let specialVisual=')],"""    transferHands(prev,packet,shot);
  }
""")
edit(online,'if (confirmed && shot) shot.sources=[];',"""if (confirmed && shot) {
        shot.sources=[];
        shot.remaining=Math.max(0,...confirmed.animations.filter(Boolean).map(a=>
          a.effect.getComputedTiming().endTime-(a.currentTime||0)));
      }
      stageHands(previous,packet,shot,restoring);""")
edit(online,"{ cancelThrow(); window.KarmaCards","{ resetArrival(); cancelThrow(); window.KarmaCards")
edit(online,"      if(shot)animateBoard(prev,packet,{...shot,sources:[]});",
            "      transferHands(prev,packet,shot && {...shot,afterSpecial:true});")
edit(online,"  function animateBoard(prev,packet,shot) {\n    if(!shot)return;", "  function animateBoard(prev,packet,shot) {\n    if(!shot){if(!specialVisual && !arrival?.started)finishArrival(arrival);return;}")
edit(online, "    const opp = room.players.map((p, i) => ({ ...p, index: i }))",
             "    const opp = room.players.map((p, i) => ({ ...p, handCount:arrival?.counts[i]??p.handCount, index: i }))")
edit(online,"    $('onlineDeck').innerHTML = room.deckCount","    const displayedDeck=arrival?.deck??room.deckCount;\n    $('onlineDeck').innerHTML = displayedDeck")
edit(online,"Kaladė · ${room.deckCount}","Kaladė · ${displayedDeck}")
edit(online,"    const hand = you.hand || [];\n    selected =", """    const hand = arrival ? (you.hand||[]).filter(c=>arrival.before.has(c.id)) : you.hand||[];
    selected =""")
edit(online,"    const canUp = active && !hand.length && !room.deckCount,","    const canUp = active && !you.hand?.length && !room.deckCount,")
edit(online,"      : '<span class=\"tip\">Ranka tuščia – rinkis kortą ant stalo</span>';",
            """      : arrival?.incoming.length ? '<span aria-hidden="true"></span>' : '<span class="tip">Ranka tuščia – rinkis kortą ant stalo</span>';""")
# Schedule secondary sounds at the end of the special-card display.
edit(pub/'experience.js',"    let delay = animating ? 0.34 : 0;", """    let delay = animating ? 0.34 : 0;
    const hold=next.specialUntil && next.now ? Math.max(0,(next.specialUntil-next.now)/1000) : 0;""")
edit(pub/'experience.js',"      const isDiscard = discard.has(kind);", """      const isDiscard = discard.has(kind);
      if (!isDiscard && hold && kind!=='flip') delay=Math.max(delay,hold);""")
for p in (Path("app.py"),pub/"index.html",online,pub/"karma-config.js",pub/"sw.js"):
    data=p.read_text()
    assert "1.4.3" in data,p
    p.write_text(data.replace("1.4.3","1.4.4").replace("karma-v143","karma-v144"))
if shutil.which('node'):
    for path in (online,pub/'experience.js',pub/'sw.js'):
        subprocess.run(['node','--check',str(path)],check=True)
print('1.4.4 synchronized hand transfers ready')
