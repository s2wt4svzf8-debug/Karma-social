"""KARMA 1.6.0 – server-owned seat recovery, turn and settlement safeguards."""
from pathlib import Path
import shutil
import subprocess

pub=Path("public")
def edit(old,new):
    global s
    if s.count(old)!=1:
        raise RuntimeError(f"{path}: unexpected input at {old[:70]!r}")
    s=s.replace(old,new)

path=Path("app.py")
s=path.read_text()
edit("RECONNECT_GRACE_SECONDS = 90","""RECONNECT_GRACE_SECONDS = 90
LOBBY_GRACE_SECONDS = 20
SEND_TIMEOUT = 1.5""")
# A result is final only after commit. A transient failure must be retried.
edit('    room["rankedSettled"] = True\n    outcomes = {}','    outcomes = {}')
edit('        room["ratingResults"] = outcomes','        room["ratingResults"] = outcomes\n        room["rankedSettled"] = True')
edit('        and r["phase"] in ("lobby", "playing")','        and (r["phase"] in ("lobby", "playing") or settlement_pending(r))')
# Do not leave a second active seat behind by restarting from an old results tab.
edit('                        votes = room.setdefault("rematchVotes", set())','''                        ensure_available(room,room["players"])
                        votes = room.setdefault("rematchVotes", set())''')
edit('                        # Do not let absent players occupy seats after a casual restart.','''                        ensure_available(room,[x for x in room["players"]
                                               if x.get("ws") is not None and not x["ws"].closed])
                        # Do not let absent players occupy seats after a casual restart.''')
edit('                room["players"][0].update(host=True, ready=True)', """                successor=next((x for x in room["players"] if x.get("ws") is not None and not x["ws"].closed),room["players"][0])
                successor.update(host=True, ready=True)""")
edit("def public_view(room, idx, balances=None):",'''def ensure_available(room, players):
    for seat in players:
        uid=seat.get("uid")
        if uid and (account_busy(uid,room) or accounts.rank_id(uid) in RANK_QUEUE):
            raise ValueError("Žaidėjas jau dalyvauja kitoje partijoje arba paieškoje")


def public_view(room, idx, balances=None):''')
# Keep a lost lobby seat briefly. Explicit leave still releases immediately.
edit('    if room["phase"] == "lobby" or forget:\n        if room["phase"] == "lobby":','''    if forget:
        if room["phase"] == "lobby":''')
edit('async def tick_room(room, t):','''def lobby_expired(player, t):
    lost=player.get("disconnectedAt")
    return player.get("ws") is None and lost is not None and t-lost>=LOBBY_GRACE_SECONDS


async def tick_room(room, t):
    if room["phase"]=="lobby" and not room.get("autoMatch"):
        remaining=[p for p in room["players"] if not lobby_expired(p,t)]
        if len(remaining)!=len(room["players"]):
            room["players"]=remaining
            if not remaining:
                if ROOMS.get(room["code"]) is room:
                    ROOMS.pop(room["code"])
                return
            if not any(p.get("host") for p in remaining):
                successor=next((p for p in remaining if p.get("ws") is not None),remaining[0])
                successor.update(host=True,ready=True)
            await broadcast(room)
        return''')
edit('                    if old and (not reconnect or reconnect.get("left")):', '''                    if room.get("autoMatch") and room["phase"]=="lobby" and now()-room["matchedAt"]>=MATCH_JOIN_TIMEOUT:
                        raise ValueError("Sesija nebegalioja")
                    if reconnect and room["phase"]=="lobby" and not room.get("autoMatch") and lobby_expired(reconnect,now()):
                        raise ValueError("Sesija nebegalioja")
                    if old and (not reconnect or reconnect.get("left")):''')
edit('                        old_ws = reconnect["ws"]','''                        # Never let reconnect race the server's forfeit deadline.
                        lost=reconnect.get("disconnectedAt")
                        if (room["phase"]=="playing" and lost is not None and
                            now()-lost>=RECONNECT_GRACE_SECONDS and not reconnect["out"]):
                            forfeit_player(room,room["players"].index(reconnect),"negrįžo po ryšio nutrūkimo")
                        if room.get("autoMatch") and room["phase"]=="lobby":
                            room["inviteSockets"][account]=ws
                        old_ws = reconnect["ws"]''')
edit('                        and len(room["players"]) == room["rules"]["max"]','''                        and len(room["players"]) == room["rules"]["max"]
                        and all(x.get("ws") is not None and not x["ws"].closed for x in room["players"])''')
edit('                        p["ready"] = bool(body.get("value"))','''                        if type(body.get("value")) is not bool:
                            raise ValueError("Neteisinga pasiruošimo būsena")
                        p["ready"] = body["value"]''')
edit('x["ready"] and x["ws"] is not None for x in room["players"]','x["ready"] and x["ws"] is not None and not x["ws"].closed for x in room["players"]')
edit('                and t - p["disconnectedAt"] > RECONNECT_GRACE_SECONDS','                and t - p["disconnectedAt"] >= RECONNECT_GRACE_SECONDS')
# Revision gate for stale broadcasts, including a reconnect to the same seat.
edit('    recipients = list(enumerate(room["players"]))','''    generation=room.get("_generation",0)+1
    room["_generation"]=generation
    recipients = list(enumerate(room["players"]))''')
edit('    for position, (i, p) in enumerate(recipients):','''    for position, (i, p) in enumerate(recipients):
        if room.get("_generation")!=generation:
            return''')
# A stalled socket must not stall other tables or keep the game alive forever.
edit('        await ws.send_json(payload)\n    except (ConnectionError,asyncio.TimeoutError):','''        async with asyncio.timeout(SEND_TIMEOUT):
            await ws.send_json(payload)
    except (ConnectionError,asyncio.TimeoutError):
        if not ws.closed:
            retire_socket(ws,4000,b"State sync needed")''')
edit("def retire_socket(ws):","def retire_socket(ws, code=4001, message=b'Session resumed'):")
edit('ws.close(code=4001, message=b"Session resumed")','ws.close(code=code, message=message)')
edit('async def tick(app):','''_room_jobs={}

async def run_room_tick(room):
    if ROOMS.get(room["code"]) is not room:
        return
    try:
        await tick_room(room,now())
    except Exception:
        log.exception("Room update failed")


def schedule_room_ticks():
    for key,room in list(ROOMS.items()):
        if key in _room_jobs:
            continue
        if room["phase"]=="lobby" and not room.get("autoMatch") and not any(
                p.get("disconnectedAt") for p in room["players"]):
            continue
        task=asyncio.create_task(run_room_tick(room))
        _room_jobs[key]=task
        task.add_done_callback(lambda done,k=key: _room_jobs.pop(k,None) if _room_jobs.get(k) is done else None)


async def tick(app):''')
edit('''            for room in list(ROOMS.values()):
                try:
                    await tick_room(room, now())
                except Exception:
                    log.exception("Room update failed")''','''            schedule_room_ticks()''')
edit('    if RANK_DB is not None:\n        RANK_DB.close()\n\n\nasync def index', '''    jobs=list(_room_jobs.values())+list(_retiring)
    for task in jobs:
        task.cancel()
    if jobs:
        await asyncio.gather(*jobs,return_exceptions=True)
    _room_jobs.clear()
    if RANK_DB is not None:
        RANK_DB.close()


async def index''')
# Bind empty responses too: retrying a free peek later cannot become a new charge.
edit('                        if p.get("credits", 0) < cost:\n                            raise ValueError("Nepakanka kreditų")\n                        if all(not q["hand"] for _, q in targets):','''                        if all(not q["hand"] for _, q in targets):
                            p.setdefault("peekRequests",[]).append(request_id)''')
edit('                            p["credits"] = accounts.debit(uid, cost) if uid else p["credits"] - cost','''                            if p.get("credits",0)<cost:
                                raise ValueError("Nepakanka kreditų")
                            if uid:
                                with accounts.DB:
                                    balance=accounts.debit(uid,cost,commit=False)
                                p["credits"]=balance
                            else:
                                p["credits"]-=cost''')
for target in ('[]','[\n'):
    literal='"type": "peek_result",\n                                    "targets": '+target
    edit(literal, '''"type": "peek_result",
                                    "requestId": request_id,
                                    "matchId": room["matchId"],
                                    "targets": '''+target)
# Keep the mover's acknowledgement first. Batch the other ready peers into
# a single database read. Invalidate on any yield so a logout cannot race it.
edit("async def broadcast(room, reveal_seat=None, reveal_card=None, *, sender=None, credits=None):",'''def peer_balances(recipients):
    keys={}
    for _,seat in recipients:
        peer=seat.get("ws")
        uid=seat.get("uid")
        if not uid or peer is None or peer.closed or getattr(peer,"karma_uid",None)!=uid:
            continue
        token=peer.karma_auth_request.cookies.get(accounts.COOKIE,"")
        if re.fullmatch(r"[A-Za-z0-9_-]{43}",token):
            keys[peer]=(accounts.digest(token),uid)
    if len(keys)<2:
        return {}
    marks=",".join("?" for _ in keys)
    rows=accounts.DB.execute(
        "SELECT s.digest,s.user_id,u.credits,s.expires FROM karma_sessions s "
        "JOIN karma_users u ON u.id=s.user_id WHERE s.digest IN ("+marks+")",
        tuple(digest for digest,_ in keys.values())).fetchall()
    active={(d,u):(n,end) for d,u,n,end in rows}
    values={peer:active.get(key,(None,0)) for peer,key in keys.items()}
    asyncio.get_running_loop().call_soon(values.clear)
    return values


async def broadcast(room, reveal_seat=None, reveal_card=None, *, sender=None, credits=None):''')
edit('    for position, (i, p) in enumerate(recipients):','''    batch=None
    for position, (i, p) in enumerate(recipients):''')
edit('                balance = session_credits(ws, uid)','''                if batch is None and room["phase"]=="playing" and len(recipients)-position>=2:
                    batch=peer_balances(recipients[position:])
                if batch and ws in batch:
                    amount,expiry=batch[ws]
                    balance=amount if expiry>int(time.time()) else None
                else:
                    balance=session_credits(ws,uid)''')
edit('            await ws.close(code=1008, message=b"Account mismatch")','            retire_socket(ws,1008,b"Account mismatch")')
edit('                await ws.close(code=1008, message=b"Account session expired")\n                continue','                retire_socket(ws,1008,b"Account session expired")\n                continue')

path.write_text(s)

path=Path("accounts.py")
s=path.read_text()
edit('            db.execute("UPDATE karma_users SET bank=bank+? WHERE id=?", (stake, uid))','''            if not db.execute("SELECT 1 FROM karma_matches WHERE match_id=? AND user_id=?",
                              (match_id,uid)).fetchone():
                db.execute("UPDATE karma_users SET bank=bank+? WHERE id=?", (stake, uid))''')
edit('                    if not reserved:\n                        raise ValueError("Missing stake reservation")','''                    if not reserved or reserved[0]!=stake:
                        raise ValueError("Missing or inconsistent stake reservation")''')
edit('                    DB.execute("DELETE FROM karma_stakes WHERE match_id=?", (room["matchId"],))','''                    if DB.execute("DELETE FROM karma_stakes WHERE match_id=? AND user_id=? AND stake=?",
                                  (room["matchId"],uid,stake)).rowcount!=1:
                        raise ValueError("Stake already settled")''')
edit('    bank_results = {}', '    bank_results = dict(room.get("bankResults",{}))')
path.write_text(s)

path=pub/"online.js"
s=path.read_text()
edit("  let reconnectJob = null,", """  let awaitingState=false, peekTicket=null, watchedTurn=null, firstStateTimer=null;
  function waitForState(active){
    clearTimeout(firstStateTimer);
    awaitingState=active;
    if(!active)return;
    const peer=sock;
    firstStateTimer=setTimeout(()=>{
      if(awaitingState && peer===sock && !menuExit)peer.karmaRecover('Initial state timeout');
    },6500);
  }
  function clearPeekTicket(){
    clearTimeout(peekTicket?.timer);
    peekTicket=null;
    peekPending=false;
  }
  function watchPeek(requestId){
    const job=peekTicket={requestId,socket:sock,match:room.matchId};
    job.timer=setTimeout(()=>{
      if(peekTicket!==job || sock!==job.socket || room?.matchId!==job.match)return;
      clearPeekTicket();
      // Ask for the authoritative balance. Never resubmit a purchase.
      job.socket.karmaRecover('Peek confirmation timeout');
    },6500);
  }
  let reconnectJob = null,""")
edit("    session = null;\n    try {","    session = null;\n    waitForState(false);\n    try {")
edit("    sock.send(JSON.stringify({ op, ...other, accountRequired: !!window.KarmaAccounts?.active() }));","""    try{
      sock.send(JSON.stringify({ op, ...other, accountRequired: !!window.KarmaAccounts?.active() }));
    }catch(_){
      sock.karmaRecover?.('Connection unavailable');
      return false;
    }""")
edit("      const replaced = event.code === 4001;", """      const replaced = event.code === 4001;
      const denied = event.code === 1008;
      clearPeekTicket();
      watchedTurn=null;""")
edit("""      if (room) {
        const recover = !replaced && room.phase === 'playing' && (session || savedSession());
        if (!replaced && room.phase === 'lobby') cleanSession();""","""      if (room || awaitingState || (denied && reconnectJob)) {
        const lobby=room?.phase==='lobby';
        const recover=!replaced && !denied && !menuExit && !preview &&
          (awaitingState || lobby || room?.phase==='playing') && (session || savedSession());
        waitForState(false);
        if(denied)cancelReconnect();""")
edit("          reconnectJob = { session: recover, attempts: 0, until: Date.now() + 65000 };","""          reconnectJob ??= { session: recover, attempts: 0, limit:lobby?7:16, until: Date.now() + (lobby?20000:85000) };""")
edit("      session = { code: packet.code,", "      waitForState(true);\n      session = { code: packet.code,")
edit("      if(menuExit)return;\n      if (probe?.socket","""      if(menuExit || (session?.code && packet.code!==session.code))return;
      waitForState(false);
      if (probe?.socket""")
edit("    if (peekPending) {\n      $('onlinePowerOne')","    if (peekPending) {\n      watchPeek(requestId);\n      $('onlinePowerOne')")
edit("      if (!packet.op || packet.op === 'peek') peekPending = false;","      if (!packet.op || packet.op === 'peek') clearPeekTicket();")
edit("    if (packet.type === 'peek_result') {\n      peekPending = false;", """    if (packet.type === 'peek_result') {
      if(!peekTicket || peekTicket.socket!==sock || peekTicket.match!==room?.matchId ||
         (packet.matchId && packet.matchId!==peekTicket.match) ||
         (packet.requestId && packet.requestId!==peekTicket.requestId))return;
      clearPeekTicket();""")
edit("        peekPending = false;\n        selected.clear();","        clearPeekTicket();\n        selected.clear();")
edit("    resuming = false;\n    peekPending = false;","    resuming = false;\n    waitForState(false);\n    clearPeekTicket();")
edit("      peekPending = false;\n      closeOverlays();","      clearPeekTicket();\n      closeOverlays();")
# A timeout or a sleeping tab must never replay a move. One state probe per
# overdue turn, plus an immediate retry when the network comes back.
edit("    if($('onlineClockSeconds').textContent!==String(left))","""    const turnId=room.matchId+':'+room.moves;
    if(!left && room.deadline && Date.now()-offset-room.deadline>1250 &&
       watchedTurn!==turnId && !document.hidden && !probe && !movePending && sock?.readyState===WebSocket.OPEN){
      watchedTurn=turnId;
      checkVisibleRoom();
    }
    if($('onlineClockSeconds').textContent!==String(left))""")
edit("    if(room?.phase!=='playing' || !$('onlineGame').classList.contains('on') ||","""    const visible=room?.phase==='playing' ? $('onlineGame').classList.contains('on')
      : room?.phase==='lobby' && $('onlineHub').classList.contains('on');
    if(!visible ||""")
edit("    const job=probe={socket:sock,match:room.matchId};","    const job=probe={socket:sock,match:room.matchId,code:room.code,phase:room.phase};")
edit("      room?.phase==='playing' && !document.hidden && sock.readyState===WebSocket.OPEN;","      room?.phase===job.phase && room.code===job.code && !document.hidden && sock.readyState===WebSocket.OPEN;")
edit("  window.addEventListener('online',checkVisibleRoom);","""  window.addEventListener('online',()=>{
    if(reconnectJob && !sock && !menuExit && Date.now()<reconnectJob.until){
      reconnectTry(true);
    }else checkVisibleRoom();
  });""")
# Keep the existing function name for compatibility with the timer regression harness.
edit("  function reconnectTry() {\n    if (!reconnectJob) return;","""  function reconnectTry() {
    const immediate=arguments[0]===true;
    if (!reconnectJob) return;""")
edit("Date.now() > reconnectJob.until || reconnectJob.attempts >= 7",
     "Date.now() >= reconnectJob.until || reconnectJob.attempts >= (reconnectJob.limit ?? 7)")
edit("      Math.min(700 * 2 ** job.attempts, 6500),","      immediate ? 0 : Math.min(700 * 2 ** job.attempts, 6500, job.until-Date.now()),")
edit("        if (reconnectJob !== job) return;\n        if (sock?.readyState","""        if (reconnectJob !== job) return;
        if(Date.now()>=job.until || globalThis.navigator?.onLine===false){reconnectTry();return;}
        if (sock?.readyState""")
path.write_text(s)

for path in (Path("app.py"),pub/"index.html",pub/"online.js",pub/"karma-config.js",pub/"sw.js"):
    s=path.read_text()
    if "1.5.7" not in s:raise RuntimeError(f"Incorrect base release in {path}")
    path.write_text(s.replace("1.5.7","1.6.0").replace("karma-v157","karma-v160"))
if shutil.which("node"):
    for path in pub.glob("*.js"):
        subprocess.run(["node","--check",str(path)],check=True)
