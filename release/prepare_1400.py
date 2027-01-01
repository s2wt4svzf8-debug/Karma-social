"""KARMA 1.40.0. Apply once to the generated 1.30.3 build."""
from pathlib import Path
import gzip

src=Path('release/v1400')
def part(name):
    return (src/name).read_text()
def once(old,new):
    global s
    assert s.count(old)==1,(old[:90],s.count(old))
    s=s.replace(old,new,1)
def save(filename):
    path=Path(filename)
    data=s.replace('1.30.3','1.40.0').replace('karma-v1303','karma-v1400').encode()
    path.write_bytes(data)
    if path.parent.name=='public' and path.name!='sw.js':
        Path(str(path)+'.gz').write_bytes(gzip.compress(data,mtime=0))

s=Path('app.py').read_text()
s=s[:s.index('def account_busy(')]+part('recovery.py')+'\n\n'+s[s.index('def ensure_available('):]
once('''                            account in r.get("autoAccounts", set())
                            or any(x.get("account") == account for x in r["players"])''',
'''                            occupies(r,uid) if uid else (
                                account in r.get("autoAccounts", set())
                                or any(x.get("account")==account for x in r["players"])
                            )''')
once('                    old = body.get("token")','''                    old = body.get("token")
                    if body.get("resumeOnly") is True:
                        # Re-check identity on the socket. The HTTP hint is not a credential.
                        if (room["phase"] not in ("playing","lobby") or
                            (body.get("resumeMatch") and body["resumeMatch"] != room.get("matchId"))):
                            raise ValueError("Sesija nebegalioja")
                        if uid:
                            old = next((p["token"] for p in room["players"]
                                        if p.get("uid")==uid and not p.get("bot")),None)
                        if not old or not isinstance(old,str):
                            raise ValueError("Sesija nebegalioja")''')
once('                    if reconnect:\n                        if (room', '''                    if reconnect:
                        if reconnect.get("uid") != uid:
                            raise ValueError("Sesija nebegalioja")
                        if body.get("resumeOnly") is True and room["players"].index(reconnect) in room.get("forfeits",()):
                            raise ValueError("Sesija nebegalioja")
                        if (room''')
once('''                await send(
                    ws,
                    {"type": "error", "message": str(exc)[:130], "op": op if isinstance(op, str) else None},
                )''','''                error={"type":"error","message":str(exc)[:130],"op":op if isinstance(op,str) else None}
                if not room and uid and op in ("create","solo","join","queue_join"):
                    hint=resume_hint(uid)
                    if hint:
                        error["activeRoom"]=hint
                await send(ws,error)''')
once('                if op == "move":\n                    move_started', '''                if op in ("move","peek","turn_ready","start","restart","rematch") and any(
                    key in body for key in ("winner","order","xp","bank","payout","accountResults","teamWinner","forfeits")
                ):
                    raise ValueError("Rezultatus apskaičiuoja serveris.")
                if op == "move":
                    move_started''')
save('app.py')

s=Path('accounts.py').read_text()
once('    mail=account_mail.config(uid)','''    if uid:
        hint=resume_hint(uid)
        if hint:
            data["activeRoom"]=hint
    mail=account_mail.config(uid)''')
save('accounts.py')

s=Path('rewards.py').read_text()
a=s.index('        and (',s.index('def in_match('))
s=s[:a]+'        and occupies(r,uid)\n'+s[s.index('        for r in ROOMS.values()',a):]
a=s.index('            credit(uid, SCHEDULE[s["index"]])')
b=s.index('        elif op == "start":',a)
s=s[:a]+'''            claimed=db.execute(
                "INSERT INTO karma_login_rewards VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE "
                "SET last_day=excluded.last_day,next_index=excluded.next_index "
                "WHERE karma_login_rewards.last_day < excluded.last_day",
                (uid, today, (s["index"] + 1) % 7),
            )
            if claimed.rowcount!=1:
                raise ValueError("Dienos dovana jau atsiimta.")
            credit(uid, SCHEDULE[s["index"]])
'''+s[b:]
save('rewards.py')

s=Path('karma_ops.py').read_text()
once("    order=room['order']", """    order=room['order']
    lost=room.get('forfeits',[])
    if (room.get('phase')!='finished' or not 2<=len(players)<=4 or
        any(type(i) is not int or not 0<=i<len(players) for i in lost) or
        len(set(lost))!=len(lost) or any(p.get('bot') and p.get('uid') for p in players)):
        raise ValueError('Neteisinga partijos pabaiga.')
    if 'deck' in room:
        cards=room['deck']+room['burned']+room['pile']+[
            card for player in players for zone in ('up','hand','down')
            for card in player[zone] if card]
        if len(cards)!=52 or len({c['id'] for c in cards})!=52 or any(
            c['r']+c['s']!=c['id'] for c in cards):
            raise ValueError('Nesutampa partijos kortos.')""")
save('karma_ops.py')

s=Path('public/accounts.js').read_text()
once("window.dispatchEvent(new Event('karma-account-ready'));",
     "window.dispatchEvent(new CustomEvent('karma-account-ready',{detail:{activeRoom:data.activeRoom}}));")
once("      ready = true;\n      available = false;", """      ready = true;
      if(!initialComplete && ++bootAttempts<=4){
        setTimeout(()=>{if(!initialComplete && !busy)refresh();},1500*bootAttempts);
      }
      available = false;""")
once('  async function readAccount() {','  let initialComplete=false,bootAttempts=0;\n  async function readAccount() {')
once('      ready = true;\n      error =', '      initialComplete=true;\n      ready = true;\n      error =')
save('public/accounts.js')

s=Path('public/online.js').read_text()
once('  const stored = savedSession();',part('online.js')+'  const stored = savedSession();')
once('      resuming = !!token;', '      resuming = !!token || !!job?.automatic;')
once('        ...(token ? { token } : {}),','''        ...(token ? { token } : {}),
        ...(job?.automatic ? {resumeOnly:true,resumeMatch:job.session.matchId||null} : {}),''')
once("    if (packet.type === 'error') {","""    if (packet.type === 'error') {
      if(packet.op==='join' && reconnectJob?.automatic){
        if(packet.activeRoom && packet.activeRoom.code!==reconnectJob.session.code){
          cancelReconnect();
          if(autoReturn(packet.activeRoom))return;
        }
        if(/Sesija nebegalioja|Kambarys nerastas|kitai paskyrai/.test(packet.message||'')){
          cleanSession();
          resuming=false;
          $('onlineResume').hidden=true;
          show('menu');
          toast(({lt:'Ankstesnė partija baigėsi.',en:'Previous game ended.',ru:'Предыдущая игра завершена.'})[document.documentElement.lang]||'Previous game ended.');
          return;
        }
      }
      if(packet.activeRoom && !reconnectJob && !room && autoReturn(packet.activeRoom))return;""")
once('session = { code: packet.code, token: packet.token,','session = { account:!!window.KarmaAccounts?.active(), code: packet.code, token: packet.token,')
once('      const restoring = !!reconnectJob;',"""      const restoring = !!reconnectJob;
      if(reconnectJob?.automatic){
        window.TrojkeDemo?.closeModal?.();
        document.querySelectorAll('dialog[open]').forEach(d=>d.close());
      }
      if(session && (packet.phase==='finished' || packet.forfeited)){
        if(savedSession()?.token===session.token){
          try{localStorage.removeItem(SESSION_KEY);}catch{}
        }
        $('onlineResume').hidden=true;
      }else if(session && session.matchId!==packet.matchId){
        session.matchId=packet.matchId;
        storageSet(SESSION_KEY,session);
      }""")
for header in ['solo(config)','create()','queueJoin()','open()']:
    once('  function '+header+' {','  function '+header+' {\n    if(reconnectJob?.automatic)return;')
once('    if(job && reconnectJob!==job)return;', '    if(!job && reconnectJob?.automatic)return;\n    if(job && reconnectJob!==job)return;')
once('    getRoom: () => room,','    restoring:()=>!!reconnectJob?.automatic,\n    getRoom: () => room,')
save('public/online.js')
for name in ['public/index.html','public/sw.js','public/karma-config.js']:
    s=Path(name).read_text()
    save(name)

s=Path('public/game.js').read_text()
once('  function newGame(config = { mode: \'free\', stake: 0 }) {',part('practice.js')+"""  function newGame(config = { mode: 'free', stake: 0 }) {
    if(window.TrojkeOnline?.restoring?.())return;""")
once('    powerCoins = wallet.credits;\n    const d = deck();', """    practiceId=Date.now().toString(36)+'-'+Math.random().toString(36).slice(2);
    lastCheckpoint=-1;
    powerCoins = wallet.credits;
    const d = deck();""")
once('    newGame,\n','    newGame,\n    restorePractice,\n')
once('    syncTurnClock();\n    if(gridOpen)', '    syncTurnClock();\n    checkpoint();\n    if(gridOpen)')
once('    const profileResult = recordMatchProfile(rank);', '    forgetPractice();\n    const profileResult = recordMatchProfile(rank);')
once('    g.ended=true; // prevent', '    forgetPractice();\n    g.ended=true; // prevent')
save('public/game.js')
print("KARMA 1.40.0 recovery and settlement checks ready")
s=Path('social.py').read_text()
a=s.index('                if ac.rank_id(uid) in QUEUE or any(',s.index('if op == "join_invite"'))
b=s.index('                    raise ValueError("Pirmiausia užbaik',a)
s=s[:a]+'                if rewards.in_match(uid):\n'+s[b:]
save('social.py')
