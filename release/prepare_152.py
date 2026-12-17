"""Apply to v1.5.1 after the earlier build checks."""
from pathlib import Path
import shutil,subprocess
a=Path('app.py')
pub=Path('public')
s=a.read_text()
start=s.index('    balances = None\n',s.index('async def broadcast('))
end=s.index('\n\ndef settlement_pending',start)
s=s[:start]+'''    for i, p in enumerate(room["players"]):
        ws=p.get("ws")
        if ws is None or ws.closed:
            continue
        uid=getattr(ws,"karma_uid",None)
        if p.get("uid")!=uid:
            await ws.close(code=1008, message=b"Account mismatch")
            continue
        balances=None
        if uid:
            # One fresh session + credit lookup per recipient. Never cache authorization
            # across an await, including when a previous recipient was slow.
            token=ws.karma_auth_request.cookies.get(accounts.COOKIE,"")
            row=None
            if re.fullmatch(r"[A-Za-z0-9_-]{43}",token):
                row=accounts.DB.execute(
                    "SELECT u.credits FROM karma_sessions s JOIN karma_users u ON u.id=s.user_id "
                    "WHERE s.digest=? AND s.expires>? AND s.user_id=?",
                    (accounts.digest(token),int(time.time()),uid)).fetchone()
            if not row:
                await ws.close(code=1008,message=b"Account session expired")
                continue
            balances={uid:row[0]}
        view=public_view(room,i,balances)
        if i==reveal_seat and reveal_card:
            view["privateReveal"]=reveal_card
        await _deliver(ws,view)
''' + s[end:]
i=s.index('        try:\n            await ws.send_json(payload)')
j=s.index('async def broadcast',i)
s=s[:i]+'''        await _deliver(ws,payload)


async def _deliver(ws,payload):
    try:
        await ws.send_json(payload)
    except (ConnectionError,asyncio.TimeoutError):
        return
    except Exception as exc:
        log.warning("KARMA delivery failed: %s",type(exc).__name__)


'''+s[j:]
# Only fixed categories. Never accept free-form error details or account fields.
s=s.replace('app.router.add_get("/health", health)','''app.router.add_get("/health", health)
_quality_counts={}
_quality_minute=-1
_quality_allowed=frozenset(("script","promise","asset","reconnect","move_wait","loop"))
def quality_count(kind):
    global _quality_minute
    minute=int(time.monotonic()//60)
    if minute!=_quality_minute:
        _quality_counts.clear()
        _quality_minute=minute
    n=min(_quality_counts.get(kind,0)+1,1000000)
    _quality_counts[kind]=n
    if n in (1,5,20,100,500,2000):
        log.warning("KARMA quality version=%s kind=%s count_in_minute=%d",VERSION,kind,n)

async def report_quality(request):
    accounts.guard(request)
    kind=request.headers.get("X-Karma-Event","")
    if (kind not in _quality_allowed or kind=="loop" or request.can_read_body
            or request.headers.get("X-Karma-Version")!=VERSION):
        return web.Response(status=400)
    quality_count(kind)
    return web.Response(status=204,headers={"Cache-Control":"no-store"})

app.router.add_post("/api/quality",report_quality)''')
s=s.replace('            await asyncio.sleep(0.3)\n            if RANK_QUEUE:', '''            due=time.monotonic()+0.3
            await asyncio.sleep(0.3)
            if time.monotonic()-due>0.25:
                quality_count("loop")
            if RANK_QUEUE:''')
a.write_text(s)
client="""<script>
(()=>{
  const seen=new Set();
  function note(kind){
    if(seen.has(kind)||!navigator.onLine||!/^https?:$/.test(location.protocol))return;
    seen.add(kind);
    fetch('/api/quality',{method:'POST',credentials:'omit',referrerPolicy:'no-referrer',
      headers:{'X-Karma-Event':kind,'X-Karma-Version':'1.5.2'},keepalive:true}).catch(()=>{});
  }
  window.addEventListener('error',e=>{
    if(e.target===window)note('script');
    else if(['SCRIPT','LINK','IMG'].includes(e.target?.tagName)){
      const path=e.target.src||e.target.href;
      if(path&&path.startsWith(location.origin+'/'))note('asset');
    }
  },true);
  window.addEventListener('unhandledrejection',()=>note('promise'));
  window.addEventListener('karma-move-wait',()=>note('move_wait'));
  window.addEventListener('karma-reconnect-failed',()=>note('reconnect'));
})();
</script>"""
p=pub/'index.html'
p.write_text(p.read_text().replace('<head>','<head>\n'+client,1))
o=pub/'online.js'
s=o.read_text()
for old,extra in [("snapshot.syncId=++moveSyncSequence;","karma-move-wait"),("reconnectJob.attempts >= 7) {","karma-reconnect-failed")]:
    assert s.count(old)==1
    s=s.replace(old,old+"\n      window.dispatchEvent(new Event('"+extra+"'));")
o.write_text(s)
for p in (a,pub/'index.html',o,pub/'karma-config.js',pub/'sw.js'):
    s=p.read_text()
    assert '1.5.1' in s
    p.write_text(s.replace('1.5.1','1.5.2').replace('karma-v151','karma-v152'))
compile(a.read_text(),str(a),'exec')
if shutil.which('node'):subprocess.run(['node','--check',str(o)],check=True)
# Focus and visibility events can fire together when returning to mobile Safari.
social=pub/'social.js'
s=social.read_text()
a=s.index('  async function refresh()')
b=s.index('  async function act(',a)
s=s[:a]+"""  let pendingRead=null, generation=0, lastRead=null;
  async function refresh(event) {
    if (!active() || busy || document.hidden) return;
    const uid=window.KarmaAccounts.get()?.id;
    if(!uid || pendingRead?.uid===uid)return;
    const manual=event?.type==='click';
    if(!manual && lastRead?.uid===uid && performance.now()-lastRead.time<1500)return;
    const read=pendingRead={uid,generation};
    try {
      const r=await api('state',{visible:true});
      if (busy || pendingRead!==read || generation!==read.generation || uid!==window.KarmaAccounts.get()?.id)return;
      lastRead={uid,time:performance.now()};
      state=r;
      paint();
    } catch (e) {
      if(pendingRead!==read || generation!==read.generation || uid!==window.KarmaAccounts.get()?.id)return;
      window.dispatchEvent(new Event('karma-social-error'));
      if (d.open) message(e.message);
    } finally {
      if(pendingRead===read)pendingRead=null;
    }
  }
"""+s[b:]
s=s.replace('  async function act(op, body, success) {\n    if (busy) return;', '''  async function act(op, body, success) {
    if (busy) return;
    generation++;
    pendingRead=lastRead=null;''')
social.write_text(s)
if shutil.which('node'):subprocess.run(['node','--check',str(social)],check=True)
