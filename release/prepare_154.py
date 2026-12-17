"""KARMA 1.5.4. Apply to the assembled 1.5.3 cloud client and server."""
from pathlib import Path
import shutil
import subprocess


def edit(before, after):
    global s
    if s.count(before) != 1:
        raise RuntimeError(f"{path}: unexpected build input at {before[:60]!r}")
    s = s.replace(before, after)


path = Path("accounts.py")
s = path.read_text()
edit('''    r = DB.execute(
        "SELECT id,email,external_id,profile,bank,credits,password FROM karma_users WHERE id=?", (uid,)
    ).fetchone()''', '''    day = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    r = DB.execute(
        "SELECT u.id,u.email,u.external_id,u.profile,u.bank,u.credits,u.password IS NOT NULL,d.state "
        "FROM karma_users u LEFT JOIN karma_daily d ON d.user_id=u.id AND d.day=? WHERE u.id=?",
        (day, uid)
    ).fetchone()''')
edit('        daily=daily(uid),', '''        daily=json.loads(r[7]) if r[7] else dict(day=day, progress={k: 0 for k in QUESTS}, claimed=[]),''')
edit('    return user(uid)["wallet"]["credits"]', '''    return DB.execute("SELECT credits FROM karma_users WHERE id=?", (uid,)).fetchone()[0]''')
path.write_text(s)

path = Path('app.py')
s = path.read_text()
# One authenticated lookup for the sender of a normal move. Deliver to that
# socket first, with no intervening await. Revalidate every other recipient.
edit('async def broadcast(room, reveal_seat=None, reveal_card=None):', '''def session_credits(ws, uid):
    token = ws.karma_auth_request.cookies.get(accounts.COOKIE, "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        return None
    row = accounts.DB.execute(
        "SELECT u.credits FROM karma_sessions s JOIN karma_users u ON u.id=s.user_id "
        "WHERE s.digest=? AND s.expires>? AND s.user_id=?",
        (accounts.digest(token), int(time.time()), uid)).fetchone()
    return row[0] if row else None


async def broadcast(room, reveal_seat=None, reveal_card=None, *, sender=None, credits=None):''')
edit('''    for i, p in enumerate(room["players"]):
        ws=p.get("ws")''','''    recipients = list(enumerate(room["players"]))
    if sender is not None:
        recipients.sort(key=lambda pair: pair[1].get("ws") is not sender)
    for position, (i, p) in enumerate(recipients):
        if i >= len(room["players"]) or p is not room["players"][i]:
            continue
        ws=p.get("ws")''')
i = s.index('            # One fresh session')
j = s.index('        view=public_view(room,i,balances)', i)
s = s[:i]+'''            if position == 0 and ws is sender and room["phase"] == "playing":
                balance = credits
            else:
                balance = session_credits(ws, uid)
            if balance is None:
                await ws.close(code=1008, message=b"Account session expired")
                continue
            balances = {uid: balance}
'''+s[j:]
edit('''                if (uid and accounts.identity(request) != uid) or (
                    body.get("accountRequired") is True and not uid
                ):''','''                move_credits = session_credits(ws, uid) if uid and op == "move" else None
                valid_session = move_credits is not None if op == "move" else (
                    not uid or accounts.identity(request) == uid
                )
                if (uid and not valid_session) or (body.get("accountRequired") is True and not uid):''')
edit('                        await broadcast(room, i, private)', '''                        await broadcast(room, i, private, sender=ws, credits=move_credits)''')
# The replacement already owns the seat. A stalled close handshake must not
# hold up the new connection or let the old handler detach the replacement.
edit('                            await old_ws.close()', '''                            retire_socket(old_ws)''')
edit('async def ws_handler(request):','''_retiring = set()


def retire_socket(ws):
    async def close():
        try:
            await asyncio.wait_for(ws.close(code=4001, message=b"Session resumed"), 2)
        except (ConnectionError, asyncio.TimeoutError):
            pass
        except Exception as exc:
            log.warning("KARMA socket cleanup: %s", type(exc).__name__)
    task = asyncio.create_task(close())
    _retiring.add(task)
    task.add_done_callback(_retiring.discard)


async def ws_handler(request):''')
edit('                            p["credits"] = accounts.user(p["uid"])["wallet"]["credits"]',
     '''                            p["credits"] = accounts.DB.execute(
                                "SELECT credits FROM karma_users WHERE id=?", (uid,)).fetchone()[0]''')
# A numbered recovery request can immediately follow a mobile foreground sync.
# Keep the normal throttle but never silently lose the first recovery response.
edit('''                        if now()-getattr(ws,"karma_sync_at",0) >= 1:
                            ws.karma_sync_at=now()
                            view=public_view(room,i)
                            sync_id=body.get("syncId")
                            if type(sync_id) is int and 0 < sync_id <= 9007199254740991:
                                view["syncId"]=sync_id
                            await send(ws,view)''','''                        sync_id = body.get("syncId")
                        numbered = type(sync_id) is int and 0 < sync_id <= 9007199254740991
                        bucket = "karma_recovery_at" if numbered else "karma_sync_at"
                        stamp = time.monotonic()
                        if stamp - getattr(ws, bucket, -1) >= 1:
                            setattr(ws, bucket, stamp)
                            view = public_view(room, i)
                            if numbered:
                                view["syncId"] = sync_id
                            await send(ws, view)''')
path.write_text(s)

pub = Path("public")
path = pub / "online.js"
s = path.read_text()
edit("    ws.addEventListener('close', () => {\n      if (sock !== ws) return;", """    function disconnected(event) {
      if (sock !== ws) return;
      clearProbe();
      if (soloStarting) endSoloStart();
      const replaced = event.code === 4001;
      if (replaced) {cancelReconnect();session=null;}""")
edit("""    });
  }
  let soloStarting=""", """    }
    ws.addEventListener('close', disconnected);
    // A close event can itself be delayed on a dead mobile network.
    ws.karmaRecover = reason => {
      if (sock !== ws) return;
      disconnected({code:4000});
      ws.close(4000, reason);
    };
  }
  let soloStarting=""")
edit("if(pending())peer.close(4000,'Move confirmation timeout');",
     "if(pending())peer.karmaRecover('Move confirmation timeout');")
edit("if (room.phase === 'lobby') cleanSession();","if (!replaced && room.phase === 'lobby') cleanSession();")
edit("const recover = room.phase === 'playing' && (session || savedSession());",
     "const recover = !replaced && room.phase === 'playing' && (session || savedSession());")
edit("        } else toast('Ryšys nutrūko. Bandyk „Prisijungti iš naujo“.');", """        } else if (replaced) {
          toast(({lt:'Partija tęsiama kitame lange.',en:'Game resumed in another window.',ru:'Игра продолжена в другом окне.'})[document.documentElement.lang] || 'Game resumed in another window.');
        } else toast('Ryšys nutrūko. Bandyk „Prisijungti iš naujo“.');""")
edit('      if(menuExit)return;\n      if(soloStarting', '''      if(menuExit)return;
      if (probe?.socket === sock && probe.match === packet.matchId) clearProbe();
      if(soloStarting''')
edit("    if(toMenu)show('menu');", """    clearProbe();
    if(toMenu)show('menu');""")
edit("""  function checkVisibleRoom(){
    if(!document.hidden && room?.phase==='playing' && $('onlineGame').classList.contains('on') &&
       sock?.readyState===WebSocket.OPEN)send('sync_state');
  }""", """  let probe=null, lastProbe=-Infinity;
  function clearProbe(){
    clearTimeout(probe?.timer);
    probe=null;
  }
  function checkVisibleRoom(){
    if(document.hidden){clearProbe();return;}
    if(room?.phase!=='playing' || !$('onlineGame').classList.contains('on') ||
       sock?.readyState!==WebSocket.OPEN || probe || movePending) return;
    const wait=Math.max(0,1100-(performance.now()-lastProbe));
    const job=probe={socket:sock,match:room.matchId};
    const current=()=>probe===job && sock===job.socket && room?.matchId===job.match &&
      room?.phase==='playing' && !document.hidden && sock.readyState===WebSocket.OPEN;
    job.timer=setTimeout(()=>{
      if(!current() || movePending){if(probe===job)clearProbe();return;}
      lastProbe=performance.now();
      send('sync_state');
      // Mobile radios can wake with a half-open connection. Never replay a move.
      job.timer=setTimeout(()=>{
        if(current())job.socket.karmaRecover('State confirmation timeout');
        if(probe===job)clearProbe();
      },5000);
    },wait);
  }""")
edit("  window.addEventListener('online',checkVisibleRoom);", """  window.addEventListener('online',checkVisibleRoom);
  window.addEventListener('pageshow',checkVisibleRoom);""")
path.write_text(s)

# Coalesce competing reads (startup, focus, account dialog). A newer wallet
# revision invalidates a read, even if the network response arrives late.
path = pub / "accounts.js"
s = path.read_text()
edit('const controller=chest?new AbortController():null;', "const controller=chest||route==='me'?new AbortController():null;")
edit('  async function refresh() {', '''  let pendingAccount = null;
  function refresh() {
    if (pendingAccount?.key === revision) return pendingAccount.promise;
    const promise = readAccount().finally(() => {
      if (pendingAccount?.promise === promise) pendingAccount = null;
    });
    pendingAccount = {key:revision, promise};
    return promise;
  }
  async function readAccount() {''')
edit("  window.addEventListener('focus', () => {", """  window.addEventListener('online', () => {
    if (hosted && !busy && !available) refresh();
  });
  window.addEventListener('focus', () => {""")
path.write_text(s)

# Don't block the refresh button indefinitely after an interrupted request.
for name in ('social.js','competitive.js'):
    path = pub / name
    s = path.read_text()
    edit("    const r = await fetch('/api/social', {", """    const controller = new AbortController();
    const timeout = setTimeout(()=>controller.abort(), 10000);
    try {
    const r = await fetch('/api/social', {
      signal: controller.signal,""")
    i = s.index("    const r = await fetch('/api/social'")
    j = s.index('    return a;', i)
    s = s[:i] + ''.join('  '+line for line in s[i:j].splitlines(True)) + '''      return a;
    } catch (e) {
      if(e.name !== 'AbortError') throw e;
      throw Error(({lt:'Ryšys užtruko. Atnaujink duomenis.',en:'Connection timed out. Refresh to check.',ru:'Время ожидания истекло. Обновите данные.'})[document.documentElement.lang] || 'Connection timed out.');
    } finally { clearTimeout(timeout); }
  }
''' + s[s.index('  function', j):]
    if name == 'social.js':
        edit("  setInterval(syncRoom, 200);","""  setInterval(()=>{if(!document.hidden)syncRoom();}, 200);""")
        edit("""    $('ksInviteFriends').hidden = !active() || !canInvite();
    $('ksLocalReactionOpen').hidden = current !== 'local';
    $('ksReactionOpen').hidden = current !== 'online' && current !== 'solo';
    $('ksLocalReactionOpen').disabled = false;
    $('ksReactionOpen').disabled = false;""","""    const hidden = (id, value) => {
      const node=$(id);
      if(node.hidden!==value)node.hidden=value;
    };
    hidden('ksInviteFriends', !active() || !canInvite());
    hidden('ksLocalReactionOpen', current !== 'local');
    hidden('ksReactionOpen', current !== 'online' && current !== 'solo');
    for (const id of ['ksLocalReactionOpen','ksReactionOpen']) {
      if($(id).disabled)$(id).disabled=false;
    }""")
    path.write_text(s)

path = pub / "rewards.js"
s = path.read_text()
edit("""  $('krRefresh').onclick = async ()=>{
    cache=null;
    try{if(active())await api('state');}catch(_){}
    refresh();
  };""","""  $('krRefresh').onclick = async ()=>{
    const button=$('krRefresh');
    if(busy || button.disabled)return;
    const id=++requestId;
    const uid=accountKey();
    button.disabled=true;
    cache=null;
    pending=null;
    const generation=++cacheRevision;
    try {
      if(!uid){await refresh();return;}
      const r=await api('state');
      if(id!==requestId || !d.open || generation!==cacheRevision || uid!==accountKey())return;
      remember(r.state, uid);
      state=r.state;
      message('');
      draw();
    } catch(e) {
      if(id===requestId && d.open)message(e.message,true);
    } finally {button.disabled=false;}
  };""")
edit("    const uid=accountKey();\n    if(!uid)throw Error(tr('notReady'));","""    const uid=accountKey();
    const generation=cacheRevision;
    if(!uid)throw Error(tr('notReady'));""")
edit('    if(uid!==accountKey() || (a.account&&a.account.id!==uid))',"""    if(op==='state' && generation!==cacheRevision)throw Error(tr('notReady'));
    if(uid!==accountKey() || (a.account&&a.account.id!==uid))""")
path.write_text(s)

path = pub / 'sw.js'
s = path.read_text()
# Fetch each large animation atlas only on demand. The existing cache handler
# stores it after a successful fetch, and the chest controller has a fallback.
edit('ASSETS.map((p) => new Request', "ASSETS.filter(p=>!p.endsWith('-motion.webp')).map((p) => new Request")
path.write_text(s)
for path in (Path('app.py'),pub/'index.html',pub/'online.js',pub/'karma-config.js',pub/'sw.js'):
    s = path.read_text()
    if '1.5.3' not in s:
        raise RuntimeError(f"Incorrect base release in {path}")
    s = s.replace('1.5.3','1.5.4').replace('karma-v153','karma-v154')
    path.write_text(s.replace('Compatibility for clients still running 1.5.4.', 'Compatibility for older clients.'))
if shutil.which('node'):
    for path in pub.glob('*.js'):
        subprocess.run(['node','--check',str(path)],check=True)
