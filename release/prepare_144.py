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

# 1.4.5: send the reveal in the same private view as the pickup.
app=Path('app.py')
edit(app,'async def broadcast(room):','async def broadcast(room, reveal_seat=None, reveal_card=None):')
edit(app,'            await send(p["ws"], public_view(room, i))','''            view = public_view(room, i)
            if i == reveal_seat and reveal_card:
                view["privateReveal"] = reveal_card
            await send(p["ws"], view)''')
edit(app,'''                        special_clock(room)
                        await broadcast(room)
                        if detail.get("private"):''','''                        special_clock(room)
                        private = detail.get("private")
                        if private and room["phase"] == "playing":
                            # 1800 ms reveal + 500 ms for the last card to land.
                            room["specialUntil"] = now() + 2.3
                            room["endAt"] += 2.3
                        await broadcast(room, i, private)
                        # Compatibility for clients still running 1.4.4.
                        if detail.get("private"):''')
edit(app,'Specialios kortos efektas dar vyksta.', 'Palauk, kol baigsis kortų veiksmas.')
s=online.read_text()
a=s.index("    if (packet.type === 'private_card') {")
b=s.index("  }\n  function play() {",a)
edit(online,s[a:b],"    if (packet.type === 'private_card') return; // handled in state\n")
edit(online,"  let arrival=null;", """  let arrival=null;
  function clearPickup(t){
    if(!t?.holding)return;
    clearTimeout(t.timer);
    t.holding=false;
    if(t.face){
      $('privateReveal').classList.remove('visible');
      $('privateRevealCard').replaceChildren();
    }
  }
  function showPickup(prev,packet,shot){
    const t=arrival;
    if(!t?.holding)return false;
    if(t.timer!=null)return true;
    if(t.face){
      $('onlineHandOverlay').classList.remove('visible');
      $('privateRevealCard').innerHTML=card(t.face);
      void $('privateReveal').offsetWidth;
      $('privateReveal').classList.add('visible');
      window.KarmaExperience?.play('flip');
    }
    t.timer=setTimeout(()=>{
      if(arrival!==t)return;
      clearPickup(t);
      if(!room || room.phase!=='playing' || t.key!==room.matchId+':'+room.moves ||
         !$('onlineGame').classList.contains('on')){ resetArrival(); return; }
      window.KarmaExperience?.play('pickup',!!t.face);
      playView();
      transferHands(prev,packet,shot);
    },1800);
    return true;
  }""")
edit(online,'    if(t)for(const a of t.animations)a.cancel();','    clearPickup(t);\n    if(t)for(const a of t.animations)a.cancel();')
edit(online,'    arrival={key,before,incoming,counts,draw,animations:[],deck:prev.deckCount};',"""    const holding=!!special && !next.lastCards?.length && !!prev.pile?.length &&
      !next.pile?.length && next.soundEvents?.includes('pickup');
    const face=holding && prev.turn===next.you ?
      incoming.find(c=>c.id===next.privateReveal?.id) : null;
    arrival={key,before,incoming,counts,draw,animations:[],deck:prev.deckCount,
             holding,face,prior:holding?prev.pile:null};""")
edit(online,'    if(!t || t.started)return;', '    if(!t || t.started || t.holding)return;')
edit(online,"if(!specialVisual && !arrival?.started)finishArrival(arrival)","if(!specialVisual && !arrival?.holding && !arrival?.started)finishArrival(arrival)")
edit(online,"    const pile = room.pile || [];\n    $('onlinePile').classList", """    const pile = arrival?.holding ? arrival.prior : room.pile || [];
    $('onlinePile').classList""")
edit(online,"    $('onlinePile').disabled = !pile.length;", "    $('onlinePile').disabled = !!arrival?.holding || !pile.length;")
edit(online,"    $('onlineStatusLabel').textContent = active", """    $('onlineStatusLabel').textContent = arrival?.holding ? 'ATVERČIAMA KORTA…' : active""")
edit(online,"    $('onlineStep').textContent = `Ėjimas ${room.moves + 1}`;", """    $('onlineStep').textContent = `Ėjimas ${room.moves + (arrival?.holding ? 0 : 1)}`;
    if(arrival?.holding)$('onlinePileLabel').textContent='Krūva · '+pile.length;""")
edit(online,"        if(!(previous?.phase==='playing' && packet.moves===previous.moves+1 && showSpecial(previous,packet,shot)))", """        if(!showPickup(previous,packet,shot) &&
           !(previous?.phase==='playing' && packet.moves===previous.moves+1 && showSpecial(previous,packet,shot)))""")
edit(online,"      window.KarmaExperience?.online(previous, packet, restoring);", """      window.KarmaExperience?.online(previous, arrival?.holding ? {...packet,soundEvents:[]} : packet, restoring);""")
edit(online,"      !(room.specialUntil && Date.now()-offset<room.specialUntil) &&","      !arrival && !(room.specialUntil && Date.now()-offset<room.specialUntil) &&")
edit(online,"    if(specialVisual || (room.specialUntil", "    if(arrival?.holding || specialVisual || (room.specialUntil")
edit(online,"    const shown=t.incoming.slice(-7);", """    const shown=t.face ? [...t.incoming.filter(c=>c.id!==t.face.id).slice(-6),t.face] : t.incoming.slice(-7);""")
# An ordinary refill must not start until the final card in a group has landed.
edit(online,'shot.sources.length?290:', 'shot.sources.length?290+22*(shot.sources.length-1):')
edit(online,"      if(specialVisual && specialVisual!==packet.matchId+':'+packet.moves)clearSpecialVisual();","      if(specialVisual && (restoring || packet.phase!=='playing' || specialVisual!==packet.matchId+':'+packet.moves))clearSpecialVisual();")
for path in (app,pub/'index.html',online,pub/'karma-config.js',pub/'sw.js'):
    data=path.read_text()
    path.write_text(data.replace('1.4.4','1.4.5').replace('karma-v144','karma-v145'))
compile(app.read_text(),str(app),'exec')
if shutil.which('node'):
    subprocess.run(['node','--check',str(online)],check=True)
print('1.4.5 private reveal and pickup sequence ready')
edit(app,'''        room["specialUntil"]=now()+1.6
        room["endAt"]+=1.6''','''        hold = 2.1 if cards[0]["r"]=="3" and "pickup" in room.get("soundEvents",[]) else 1.6
        room["specialUntil"]=now()+hold
        room["endAt"]+=hold''')
edit(online,'    const left=Math.max(0,(packet.specialUntil||0)-(Date.now()-offset));',"""    const transfer=r==='3' && packet.soundEvents?.includes('pickup') ? 500 : 0;
    const left=Math.max(0,(packet.specialUntil||0)-(Date.now()-offset)-transfer);""")
edit(pub/'experience.js','(next.specialUntil-next.now)/1000',"(next.specialUntil-next.now-(cards[0]?.r==='3' && kinds.includes('pickup') ? 500 : 0))/1000")
compile(app.read_text(),str(app),'exec')
if shutil.which('node'):
    for path in (online,pub/'experience.js'):
        subprocess.run(['node','--check',str(path)],check=True)
