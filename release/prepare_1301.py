"""Start the human decision clock when the hand becomes interactive."""
from pathlib import Path
import gzip

def edit(path,*pairs):
    p=Path(path)
    s=p.read_text()
    for old,new in pairs:
        assert s.count(old)==1,(path,old[:70],s.count(old))
        s=s.replace(old,new)
    p.write_text(s)
    if p.parent.name=='public' and p.name!='sw.js':
        Path(str(p)+'.gz').write_bytes(gzip.compress(s.encode(),mtime=0))

for name in ['app.py','public/index.html','public/online.js','public/karma-config.js','public/sw.js']:
    p=Path(name)
    s=p.read_text()
    assert '1.30.0' in s
    edit(p,(s,s.replace('1.30.0','1.30.1').replace('karma-v1300','karma-v1301')))

edit('app.py',
('''        room["endAt"] = now() + (
            0.9 if room["players"][room["turn"]].get("bot") else room["rules"]["timer"]
        )''','''        bot = room["players"][room["turn"]].get("bot")
        room["turnPending"] = not bot
        # The deadline starts as a hard cap. Only the current seat can
        # shorten it, once, after its UI unlocks. Never trust a client time.
        effects = room.get("soundEvents", ())
        transfer = "draw" in effects or "pickup" in effects
        allowance = 1.1 if transfer else 0.4
        room["endAt"] = now() + (0.9 if bot else room["rules"]["timer"] + allowance)


def start_decision(room, i, body):
    if (room["phase"] != "playing" or room["turn"] != i or not room.get("turnPending")
            or room["players"][i].get("bot") or room["players"][i].get("out")
            or body.get("matchId") != room["matchId"]
            or type(body.get("expectedMoves")) is not int or body["expectedMoves"] != room["moves"]):
        return
    stamp = now()
    if stamp < max(room.get("introUntil", 0), room.get("specialUntil", 0)) or stamp >= room["endAt"]:
        return
    room["turnPending"] = False
    room["endAt"] = min(room["endAt"], stamp + room["rules"]["timer"])
    return dict(type="turn_clock", matchId=room["matchId"], moves=room["moves"],
                turn=i, deadline=int(room["endAt"] * 1000), now=int(stamp * 1000))'''),
('        room["endAt"] += max(0, room.get("introUntil", 0) - now())',
 '        room["endAt"] += max(0, max(room.get("introUntil", 0), room.get("specialUntil", 0)) - now())'),
('        "deadline": int(room.get("endAt", 0) * 1000),','''        "deadline": int(room.get("endAt", 0) * 1000),
        "turnPending": room["phase"] == "playing" and room.get("turnPending", False),'''),
('        "introUntil",\n        "specialUntil",','        "introUntil",\n        "turnPending",\n        "specialUntil",'),
('elif op in ("sync_state", "ready",','elif op in ("turn_ready", "sync_state", "ready",'),
('                    if op == "sync_state":\n                        sync_id', '''                    if op == "turn_ready":
                        update = start_decision(room, i, body)
                        if update:
                            # No hand, account data or extra state render. Each recipient
                            # ignores packets from a previous move or match.
                            peers = [q["ws"] for q in room["players"] if q.get("ws") is not None
                                     and not q["ws"].closed]
                            await asyncio.gather(*(_deliver(peer, update) for peer in peers))
                        continue
                    if op == "sync_state":
                        sync_id'''))

edit('public/online.js',
("    $('onlineClockWrap').hidden = !!(room.introUntil", "    $('onlineClockWrap').hidden = !!arrival || !!(room.introUntil"),
("    if(!$('onlineClockWrap').hidden && room.deadline)paintRoomClock(secondsLeft());", """    if(!$('onlineClockWrap').hidden && room.deadline){
      if(active)signalPlayable();
      paintRoomClock(secondsLeft());
    }"""),
("  function onMessage(packet) {","""  const clockKey=r=>r.matchId+':'+r.moves+':'+r.turn;
  let clockTurn='', localEnd=0, readyTurn='';
  function syncClock(packet){
    const key=clockKey(packet);
    const end=performance.now()+Math.max(0,packet.deadline-packet.now);
    // Remounts, presence and re-sync packets cannot restart a turn.
    localEnd=clockTurn===key ? Math.min(localEnd,end) : end;
    clockTurn=key;
  }
  function signalPlayable(){
    if(!room.turnPending || document.hidden || !room.deadline ||
       readyTurn===clockTurn || !sock || sock.readyState!==WebSocket.OPEN)return;
    if(send('turn_ready',{matchId:room.matchId,expectedMoves:room.moves})){
      readyTurn=clockTurn;
      localEnd=Math.min(localEnd,performance.now()+room.rules.timer*1000);
    }
  }
  function onMessage(packet) {
    if(packet.type==='turn_clock'){
      if(room?.phase==='playing' && clockKey(packet)===clockKey(room)){
        room.turnPending=false;
        room.deadline=Math.min(room.deadline,packet.deadline);
        syncClock(packet);
      }
      return;
    }"""),
("      offset = Date.now() - (packet.now || Date.now());","""      offset = Date.now() - (packet.now || Date.now());
      if(packet.phase==='playing')syncClock(packet);"""),
("    return Math.max(0,Math.ceil((room.deadline-(Date.now()-offset))/1000));","""    return Math.min(room.rules.timer,Math.max(0,Math.ceil((localEnd-performance.now())/1000)));"""),
("    if(arrival?.holding || specialVisual || (room.specialUntil", "    if(arrival || specialVisual || (room.specialUntil"),
("    if ($('onlineClockWrap').hidden) playView();\n    const left = secondsLeft();","""    if ($('onlineClockWrap').hidden) playView();
    if(myTurn())signalPlayable();
    const left = secondsLeft();"""),
("Date.now()-offset-room.deadline>1250","performance.now()-localEnd>1250"))

edit('public/game.js',
('    if (performance.now() < turnClockState.deadline - 2) return;', '''    const wait = turnClockState.deadline - performance.now();
    if (wait > 0) {
      clearTimeout(turnClockAlarm);
      turnClockAlarm = setTimeout(() => expireTurn(key), Math.ceil(wait));
      return;
    }'''))
print('KARMA 1.30.1 interactive turn clocks ready')
