"""KARMA 1.9.2: stable online turns under load."""
from pathlib import Path
import gzip

def write(p,s):
    p.write_text(s)
    if p.parent.name=='public' and p.name!='sw.js':
        p.with_suffix(p.suffix+'.gz').write_bytes(gzip.compress(s.encode(),mtime=0))

def change(old,new):
    global s
    if s.count(old)!=1:raise RuntimeError(('Unexpected release input',old[:80]))
    s=s.replace(old,new)

for p in [Path('app.py'),*(Path('public')/f for f in ('index.html','online.js','karma-config.js','sw.js'))]:
    s=p.read_text()
    assert '1.9.1' in s
    write(p,s.replace('1.9.1','1.9.2').replace('karma-v191','karma-v192'))

p=Path('app.py')
s=p.read_text()
# Compact JSON on the real transport. Keep test doubles on send_json.
change('async def _deliver(ws,payload):','''_state_json=json.JSONEncoder(separators=(",",":")).encode

async def _deliver(ws,payload):''')
change('            await ws.send_json(payload)','''            if isinstance(ws,web.WebSocketResponse) and payload.get("type")=="state":
                await ws.send_json(payload,dumps=_state_json)
            else:
                await ws.send_json(payload)''')
change('                move_credits = session_credits(ws, uid) if uid and op == "move" else None','''                # One snapshot for this move only. peer_balances clears itself
                # at the next loop turn, including on an intervening await.
                move_batch=None
                move_credits=None
                if uid and op=="move":
                    if (room and room["phase"]=="playing" and len(room["players"])>1
                            and not room["rules"].get("solo")):
                        move_batch=peer_balances(list(enumerate(room["players"])))
                    if move_batch and ws in move_batch:
                        amount,expiry=move_batch[ws]
                        move_credits=amount if expiry>int(time.time()) else None
                    else:
                        move_credits=session_credits(ws,uid)''')
change('await broadcast(room, i, private, sender=ws, credits=move_credits)',
       'await broadcast(room, i, private, sender=ws, credits=move_credits, checked=move_batch)')
change('*, sender=None, credits=None):','*, sender=None, credits=None, checked=None):')
change('    batch=None\n    for position, (i, p) in enumerate(recipients):','''    batch=checked if room["phase"]=="playing" else None
    pending=[]
    eager=getattr(asyncio,"eager_task_factory",None)
    for position, (i, p) in enumerate(recipients):''')
change('        await _deliver(ws,view)\n\n\ndef settlement_pending', '''        # Run through the actual send immediately, before yielding or
        # invalidating the auth snapshot. Only a blocked write stays pending.
        if eager and position+1<len(recipients):
            task=eager(asyncio.get_running_loop(),_deliver(ws,view))
            if task.done():
                task.result()
            else:
                pending.append(task)
        else:
            await _deliver(ws,view)
    if pending:
        await asyncio.gather(*pending)


def settlement_pending''')
write(p,s)

p=Path('public/online.js')
s=p.read_text()
change("  function serverStatus(v) {\n    $('onlineNetStatus').textContent = v;", """  function setLabel(id,value){
    const n=$(id), text=String(value);
    if(n.textContent!==text)n.textContent=text;
  }
  function serverStatus(v) {
    setLabel('onlineNetStatus',v);""")
# Reuse identical buttons and update state without building a template
# and copying classes when only the active seat or legal moves change.
change("    reconcileHand(tray,handMarkup);","""    if(!reposition){
      if(boardMarkup.get(tray)!==handMarkup){
        hand.forEach((c,i)=>{
          const classes=tray.children[i].classList;
          classes.toggle('selected',selected.has(c.id));
          classes.toggle('pickable',!!active && !!window.KarmaRules.valid(c,pile.at(-1),room.rules.equal));
          classes.toggle('chaosSpecial',!!chaosClass(c));
        });
        boardMarkup.set(tray,handMarkup);
      }
    }else reconcileHand(tray,handMarkup);""")
# Avoid replacing text nodes on every animation stage.
import re
for name in ('onlineGameRoom','onlineDeckLabel','onlinePileLabel','onlineStatusLabel',
             'onlineHandCount','onlineHandLabel','onlineHandHint','onlineOpenHand',
             'onlineRemain','onlineStep','onlineGameMode','onlinePowerCoins'):
    i=s.index('  function playView(')
    j=s.index('  let finalRevealKey',i)
    body=s[i:j]
    pattern=r"\$\('"+name+r"'\)\.textContent\s*=\s*([^;]+);"
    new,count=re.subn(pattern,lambda m:"setLabel('"+name+"',"+m[1]+");",body)
    if count<1:raise ValueError(name)
    s=s[:i]+new+s[j:]
change("    $('onlineGame').dataset.variant=room.rules?.layout||'';", """    const variant=room.rules?.layout||'';
    if($('onlineGame').dataset.variant!==variant)$('onlineGame').dataset.variant=variant;""")
change("    const dest=motionRect(tray);","    const dest=t.incoming.length ? motionRect(tray) : null;")
change("      const n = $('onlineHand').querySelectorAll('[data-online-card]').length;\n      const width=$('onlineHand').clientWidth;\n      onlineFitHand(n,width);\n      window.KarmaCards?.layout($('onlineHand'), n,width);","""      // A resize invalidates destinations measured before the viewport changed.
      if(arrival?.started){resetArrival();playView();return;}
      const tray=$('onlineHand');
      const nodes=Array.from(tray.querySelectorAll('[data-online-card]'));
      const hand=room.players[room.you].hand||[];
      const slots=arrival?.incoming.length&&!arrival.holding ?
        nodes.map(n=>hand.findIndex(c=>c.id===n.dataset.onlineCard)):undefined;
      const n=slots?hand.length:nodes.length, width=tray.clientWidth;
      onlineFitHand(n,width);
      window.KarmaCards?.layout(tray,n,width,slots);
      tray.dataset.fanSize=window.innerWidth+'x'+window.innerHeight+':'+n+':'+(slots||'');""")
write(p,s)
