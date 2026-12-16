"""Assemble the low-latency card controls on the validated 1.4.2 release."""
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

# Capture the final on-screen position before removing the drag image.
edit(pub/'gesture.js', """      cleanup();
      if(inside&&(onTable||flick))d.action?.();""", """      position(d,e);
      const rect=d.ghost.getBoundingClientRect();
      const release={x:rect.left+rect.width/2,y:rect.top+rect.height/2,
        width:rect.width,height:rect.height,id:d.node.dataset.onlineCard};
      cleanup();
      if(inside&&(onTable||flick))d.action?.(release);""")

# Preview only the local throw. The hand, deck, turn, result and all hidden
# card identities stay authoritative until the server confirms the move.
edit(online, "  function submitMove(body) {", """  let localThrow = null;
  function cancelThrow() {
    const t = localThrow;
    if (!t) return;
    localThrow = null;
    clearTimeout(t.slow);
    clearTimeout(t.retry);
    for (const n of t.nodes) n.remove();
    for (const n of t.hidden) n.removeAttribute('data-throw-source');
    $('onlineGame').removeAttribute('aria-busy');
    return t;
  }
  function paintThrow() {
    const t=localThrow;
    if (!t) return;
    const pile=$('onlinePile');
    if (t.nodes[0]?.parentElement!==pile) pile.append(...t.nodes);
    pile.disabled=true;
    for (const id of ['onlineHand','onlineHandGrid','onlineOwnTable']) {
      for (const n of $(id).querySelectorAll('[data-online-card],[data-online-table],.cardslot>.playing:last-child')) {
        const match=t.zone==='hand' ? t.ids.includes(n.dataset.onlineCard)
          : id==='onlineOwnTable' && n.closest('.cardslot')===$('onlineOwnTable').children[t.slot] &&
            n===n.parentNode.lastElementChild;
        if (match) {
          n.setAttribute('data-throw-source','');
          t.hidden.add(n);
        }
      }
    }
    if (t.waiting) $('onlineStatusLabel').textContent=({lt:'Laukiama serverio…',en:'Waiting for server…',ru:'Ожидание сервера…'})[document.documentElement.lang]||'Waiting for server…';
  }
  function startThrow(body,release) {
    if (body.kind!=='play') return;
    const me=room.players[room.you], pile=$('onlinePile'), hand=body.zone==='hand';
    const ids=body.ids||[];
    const cards=hand ? ids.map(id=>me.hand.find(c=>c.id===id))
      : body.zone==='up' ? [me.up[body.index]] : [null];
    if (hand && (cards.some(c=>!c) || !canPlaySelection(cards))) return;
    if (body.zone==='up' && !window.KarmaRules.valid(cards[0],room.pile.at(-1),room.rules.equal)) return;
    const tray=$('onlineHandOverlay').classList.contains('visible')?$('onlineHandGrid'):$('onlineHand');
    const origins=cards.map(c=>{
      if (release && (!hand || c.id===release.id)) return release;
      const n=hand ? [...tray.children].find(n=>n.dataset.onlineCard===c.id)
                   : $('onlineOwnTable').children[body.index]?.lastElementChild;
      const r=n?.getBoundingClientRect();
      return r?.width?{x:r.left+r.width/2,y:r.top+r.height/2,width:r.width}:null;
    });
    const nodes=cards.map(c=>{
      const tmp=document.createElement('template');
      tmp.innerHTML=c?card(c):'<div class="playing back"></div>';
      const n=tmp.content.firstElementChild;
      n.classList.add('karmaPendingThrow');
      n.setAttribute('aria-hidden','true');
      return n;
    });
    const t=localThrow={nodes,hidden:new Set(),ids,zone:body.zone,slot:body.index,
      match:room.matchId,moves:room.moves,animations:[],socket:sock,cards};
    paintThrow();
    $('onlineGame').setAttribute('aria-busy','true');
    t.slow=setTimeout(()=>{if(localThrow===t){t.waiting=true;paintThrow();}},650);
    t.retry=setTimeout(()=>{
      if(localThrow===t && t.socket===sock && sock?.readyState===WebSocket.OPEN)
        sock.close(4000,'Move confirmation timeout');
    },8500);
    if (!animationsOn() || !Element.prototype.animate) return;
    const end=pile.getBoundingClientRect();
    const cx=end.left+end.width/2,cy=end.top+end.height/2;
    const w=nodes[0].offsetWidth||end.width||64;
    t.animations=nodes.map((node,i)=>{
      const r=origins[i];
      if (!r) return null;
      const dx=r.x-cx,dy=r.y-cy;
      const duration=release?Math.round(Math.min(146,68+Math.hypot(dx,dy)*.34)):178;
      const scale=Math.min(1.3,Math.max(.7,r.width/w));
      return node.animate([
        {transform:`translate3d(${dx}px,${dy}px,0) scale(${scale}) rotate(${release?0:-4}deg)`},
        {transform:'translate3d(0,0,0) scale(1) rotate(0deg)'}
      ],{duration,delay:i*16,easing:'cubic-bezier(.18,.68,.25,1)',fill:'backwards'});
    });
  }
  function acknowledgeThrow(packet) {
    const t=localThrow;
    if (!t || (packet.matchId===t.match && packet.moves===t.moves && packet.phase==='playing')) return null;
    cancelThrow();
    const last=packet.lastCards||[];
    if (packet.matchId!==t.match || packet.moves!==t.moves+1 || last.length!==t.cards.length ||
        !last.every((c,i)=>!t.cards[i] || t.cards[i].id===c.id)) return null;
    return t;
  }
  function finishThrow(t) {
    if(!t) return;
    const targets=$('onlinePile').querySelectorAll('.playing:not(.blank)');
    // An early reply transfers the in-flight animation to the real card.
    // Once landed, replacing it is enough. Never replay a second throw.
    t.animations.forEach((animation,i)=>{
      const target=targets[targets.length-t.nodes.length+i];
      if (!animation || !target || animation.playState==='finished') return;
      if (animation.effect && 'target' in animation.effect) {
        try {
          animation.effect.target=target;
          target.classList.add('karmaLanding');
          const done=()=>target.classList.remove('karmaLanding');
          animation.finished.then(done,done);
        } catch (_) {}
      }
    });
  }
  function submitMove(body,release) {""")
edit(online,"    movePending = snapshot;", """    movePending = snapshot;
    try { startThrow(body,release); } catch (_) { cancelThrow(); }""")
edit(online,"      j = Number(node.dataset.slot);\n    return () => {",
            "      j = Number(node.dataset.slot);\n    return (release) => {")
edit(online,"submitMove({ kind: 'play', zone: 'hand', ids })", "submitMove({ kind: 'play', zone: 'hand', ids },release)")
edit(online,"return submitMove({ kind: 'play', zone, index: j });", "return submitMove({ kind: 'play', zone, index: j },release);")
edit(online,"    if (which !== 'onlineGame') { window.KarmaCards", "    if (which !== 'onlineGame') { cancelThrow(); window.KarmaCards")
edit(online,"    $('onlineEnd').hidden = true;\n  }\n  let finalRevealKey", "    $('onlineEnd').hidden = true;\n    paintThrow();\n  }\n  let finalRevealKey")
edit(online,"      if (!packet.op || packet.op === 'move') movePending = null;", """      if (!packet.op || packet.op === 'move') {
        cancelThrow();
        movePending = null;
      }""")
edit(online,"      const shot=restoring?null:boardSnapshot(previous,packet);", """      const confirmed=acknowledgeThrow(packet);
      const shot=restoring?null:boardSnapshot(previous,packet);
      if (confirmed && shot) shot.sources=[];""")
edit(online,"        revealFinished(previous, packet, restoring);\n      }", """        revealFinished(previous, packet, restoring, !!confirmed);
      }
      finishThrow(confirmed);""")
edit(online,'function revealFinished(previous, packet, restoring) {','function revealFinished(previous, packet, restoring, local=false) {')
edit(online,"      if (animationsOn())\n        $('onlinePile')","      if (!local && animationsOn())\n        $('onlinePile')")
edit(online,"    if (packet.type === 'left') {","    if (packet.type === 'left') {\n      cancelThrow();")
edit(online,"      if (sock !== ws) return;\n      joinPending = false;\n      serverStatus('Atsijungta');","      if (sock !== ws) return;\n      cancelThrow();\n      joinPending = false;\n      serverStatus('Atsijungta');")
# Keep the source's space reserved, even when another player's status refreshes.
with (pub/'gesture.css').open('a') as f:
    f.write("""
#onlineGame .centerplay:has(.karmaPendingThrow,.karmaLanding){overflow:visible!important;position:relative;z-index:5}
#onlinePile:has(.karmaPendingThrow,.karmaLanding){opacity:1!important;overflow:visible!important}
#onlinePile:has(.karmaPendingThrow)>.blank{visibility:hidden}
#onlineGame [data-throw-source],#onlineHandGrid [data-throw-source]{visibility:hidden!important;pointer-events:none!important}
#onlinePile>.karmaPendingThrow{pointer-events:none;will-change:transform;transition:none!important}
""")


# Local games use the same release point and a shorter flight for the player.
edit(game, 'function move(i, zone, j = null, ids = null) {',
           'function move(i, zone, j = null, ids = null, release = null, draggedId = null) {')
edit(game, "    const snapshot = captureSource(i, zone, j, ids);", """    const snapshot = captureSource(i, zone, j, ids);
    snapshot.duration = snapshot.owner ? (release ? 105 : 178) : 380;
    if (release && snapshot.owner && snapshot.sources.length) {
      const index = zone === 'hand' ? Math.max(0,ids.indexOf(draggedId)) : 0;
      snapshot.sources[index].from = release;
    }""")
s = game.read_text()
gesture = s[s.index('  function offlineGesture('):s.index('  window.KarmaPlayerLocal =')]
assert all(gesture.count(x)==1 for x in ('return () => {',"move(0, 'hand', null, ids);","move(0, zone, j);"))
edit(game, gesture, gesture.replace("return () => {","return (release) => {")
     .replace("move(0, 'hand', null, ids);","move(0, 'hand', null, ids, release, id);")
     .replace("move(0, zone, j);","move(0, zone, j, null, release, id);"))
edit(game, "delay: j * 48,\n      duration: 380,\n      rotation: j % 2 ? 9 : -9,",
           "delay: j * (snapshot.owner ? 16 : 48),\n      duration: snapshot.duration,\n      rotation: snapshot.owner ? 3 : (j % 2 ? 9 : -9),")
edit(game,"dy * 0.5 - 24","dy * 0.5 - Math.min(24, Math.hypot(dx, dy) * .09)")
edit(game,"function drop(i, cards, origin) {","function drop(i, cards, origin, flightMs) {")
edit(game,"const discardAt = audioFlight ? 0.38 : 0;","const discardAt = audioFlight ? flightMs / 1000 : 0;")
edit(game,"function applyMove(i, zone, j = null, ids = null) {",
          "function applyMove(i, zone, j = null, ids = null, flightMs = 0) {")
edit(game,"    drop(i, cards, zone);","    drop(i, cards, zone, flightMs);")
edit(game,"    applyMove(i, zone, j, ids);\n    if (g.ended)",
          "    applyMove(i, zone, j, ids, snapshot.duration);\n    if (g.ended)")
for p in (Path("app.py"),pub/"index.html",online,pub/"karma-config.js",pub/"sw.js"):
    data=p.read_text()
    assert "1.4.2" in data,p
    p.write_text(data.replace("1.4.2","1.4.3").replace("karma-v142","karma-v143"))
if shutil.which('node'):
    for path in (game,online,pub/'gesture.js',pub/'sw.js'):
        subprocess.run(['node','--check',str(path)],check=True)
print('1.4.3 responsive throw controls ready')
