from pathlib import Path
import shutil, subprocess
def edit(path,old,new):
 p=Path(path);s=p.read_text();assert s.count(old)==1,(path,old[:120],s.count(old));p.write_text(s.replace(old,new,1))
for f in ("app.py","public/index.html","public/online.js","public/karma-config.js","public/sw.js"):
 p=Path(f);p.write_text(p.read_text().replace("1.3.1-rc1","1.3.2-rc1").replace("karma-v131-accounts-rc1","karma-v132-stability-rc1"))
# Make the link action match the other signed-in actions.
with Path("public/accounts.css").open("a") as f:f.write("\n#kaLinkGoogle{box-sizing:border-box;width:100%;margin:0;min-height:45px;padding:10px;font-size:14px;font-weight:700;border-radius:10px}\n")
# Fetch reward state once on account initialization; do not include large profile on state-only refresh.
edit("rewards.py",'    if op == "state":\n        return {"state": state(uid, today), "account": ac.user(uid)}','''    if op == "state":
        return {"state": state(uid, today), **({} if b.get("compact") is True else {"account": ac.user(uid)})}''')
edit("rewards.py",'        b = await request.json()\n        return ac.respond(action(uid, b.get("op"), b))','''        b = await request.json()
        if ac.identity(request)!=uid:return ac.fail("Prisijunk iš naujo.",401)
        return ac.respond(action(uid, b.get("op"), b))''')
edit("public/accounts.js","      ready = true;\n      error = '';\n      paint();","""      ready = true;
      error = '';
      paint();
      window.dispatchEvent(new Event('karma-account-ready'));""")
edit("public/rewards.js","    requestId = 0;","""    requestId = 0;
  let cache=null, pending=null, cacheRevision=0;
  const accountKey=()=>window.KarmaAccounts?.get()?.id||null;
  const freshCache=()=>cache&&cache.uid===accountKey()&&cache.value.day===utc()&&Date.now()-cache.at<30000;
  function remember(value,uid=accountKey()){
    if(!value||uid!==accountKey()||value.day!==utc()||value.guest)return;
    cache={uid,value,at:Date.now()};
  }
  async function loadState(force=false){
    if(!active())return guestState();
    const uid=accountKey();
    if(!force&&freshCache())return cache.value;
    if(pending?.uid===uid)return pending.promise;
    const generation=cacheRevision;
    const promise=api('state',{compact:true}).then(r=>{
      if(uid!==accountKey()||generation!==cacheRevision)throw Error(tr('notReady'));
      remember(r.state,uid);return r.state;
    }).finally(()=>{if(pending?.promise===promise)pending=null;});
    pending={uid,promise};return promise;
  }
  function preload(){
    if(!active()||!menu()||busy||freshCache())return;
    loadState().catch(()=>{});
  }""")
edit("public/rewards.js","    if (a.account) window.KarmaAccounts.receive(a.account);","""    if (a.account) window.KarmaAccounts.receive(a.account);
    if(a.state&&op!=='state'){cacheRevision++;remember(a.state);}""")
edit("public/rewards.js","""    state = null;
    message('');
    draw();
    try {""","""    state=active()&&freshCache()?cache.value:(!active()&&window.KarmaAccounts?.ready()?guestState():null);
    message('');
    draw();
    try {""")
edit("public/rewards.js","      const value = active() ? (await api('state')).state : guestState();","      const value=await loadState(false);")
edit("public/rewards.js","    if (!d.open) d.showModal();\n    refresh();","    if (!d.open) d.showModal();\n    refresh();")
edit("public/rewards.js","  $('krRefresh').onclick = refresh;","  $('krRefresh').onclick = ()=>{cache=null;refresh();};")
edit("public/rewards.js","  window.KarmaRewards = { open, guestStatus: guestState };","""  window.addEventListener('karma-account-ready',preload);
  window.addEventListener('focus',preload);
  window.addEventListener('pageshow',preload);
  window.addEventListener('online',preload);
  queueMicrotask(preload);
  window.KarmaRewards = { open, guestStatus: guestState };""")
# Strong replay protection at the actual network boundary, without changing internal bot turn calls.
edit("app.py",'''                    elif op == "move":
                        if room["phase"]''','''                    elif op == "move":
                        if body.get("matchId")!=room.get("matchId") or type(body.get("expectedMoves")) is not int or body["expectedMoves"]!=room.get("moves"):
                            raise ValueError("Partija arba ėjimas jau pasikeitė")
                        if room["phase"]''')
edit("app.py",'''                        if body.get("matchId", room["matchId"]) != room["matchId"]:''','''                        if body.get("matchId") != room["matchId"]:''')
edit("app.py",'''                        if request_id is not None:
                            if not isinstance(request_id, str) or not re.fullmatch(''','''                        if request_id is None:
                            raise ValueError("Reikalingas užklausos identifikatorius")
                        if request_id is not None:
                            if not isinstance(request_id, str) or not re.fullmatch(''')
edit("app.py",'''                            if request_id in p.get("peekRequests", []):
                                raise ValueError("Peržiūra jau panaudota.")''','''                            if request_id in p.get("peekRequests", []):
                                raise ValueError("Peržiūra jau panaudota.")
                            if len(p.get("peekRequests", []))>=512:
                                raise ValueError("Partijos peržiūrų limitas pasiektas.")''')
edit("app.py",'''p["peekRequests"] = [*p.get("peekRequests", [])[-63:], request_id]''','''p["peekRequests"] = [*p.get("peekRequests", []), request_id]''')
# Session revocation during request body read: check immediately before a mutating operation.
edit("accounts.py",'''        b = await request.json()
        op = b.get("op")''','''        b = await request.json()
        if identity(request)!=uid:return fail("Prisijunk iš naujo.",401)
        if not mutation_limit(uid):return fail("Per daug veiksmų.",429)
        op = b.get("op")''')
edit("accounts.py","async def change(request):","""MUTATION_RATE={}
def mutation_limit(uid):
    t=time.monotonic()
    if len(MUTATION_RATE)>3000:
        for k,q in list(MUTATION_RATE.items()):
            if not q or q[-1]<t-60:MUTATION_RATE.pop(k,None)
        if len(MUTATION_RATE)>5000 and uid not in MUTATION_RATE:return False
    q=MUTATION_RATE.setdefault(uid,deque())
    while q and q[0]<t-60:q.popleft()
    if len(q)>=60:return False
    q.append(t)
    return True

async def change(request):""")
for f in ("public/accounts.js","public/rewards.js"):
 if shutil.which("node"):subprocess.run(["node","--check",f],check=True)
print("KARMA stability: compact link button, reward prefetch/cache, strict move and peek replay checks, account mutation limits",flush=True)
