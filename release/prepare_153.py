"""KARMA 1.5.3. Apply after the 1.5.2 build."""
from pathlib import Path
import shutil, subprocess
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
p=Path('rewards.py')
s=p.read_text()
edit('    if op == "state":','''    if "accountId" in b and b["accountId"] != uid:
        raise ValueError("Paskyra pasikeitė.")
    if op == "state":''')
edit('    if in_match(uid):','''    # used=0 pending, 1 cancelled or legacy, 2 paid. Read-only recovery.
    if op == "receipt":
        token=b.get("token")
        if not isinstance(token,str) or len(token)!=32:
            raise ValueError("Neteisingas reklamos kodas.")
        row=db.execute("SELECT kind FROM karma_ad_attempts WHERE token=? AND user_id=? AND day=? AND used=2",
                       (token,uid,today)).fetchone()
        if not row:
            raise ValueError("Atlygis nepatvirtintas.")
        current=state(uid,today)
        return dict(state=current,account=ac.user(uid),reward=reward_amount(row[0],current))
    if in_match(uid):''')
edit('def action(uid, op, b):','''def reward_amount(kind,s):
    bank,credits={"bank":(500,0),"credits":(0,1),"double":SCHEDULE[s["index"]]}[kind]
    return dict(bank=bank,credits=credits)


def action(uid, op, b):
    reward=None''')
edit('''                amount = {"bank": (500, 0), "credits": (0, 1), "double": SCHEDULE[s["index"]]}[kind]
                credit(uid, amount)
                db.execute("UPDATE karma_ad_attempts SET used=1 WHERE token=?", (token,))''','''                reward=reward_amount(kind,s)
                db.execute("UPDATE karma_ad_attempts SET used=2 WHERE token=?", (token,))
                credit(uid, (reward["bank"],reward["credits"]))''')
edit('    return {"state": state(uid, today), "account": ac.user(uid)}','    return {"state": state(uid, today), "account": ac.user(uid), "reward":reward}')
p.write_text(s)
p=Path('public/rewards.js')
s=p.read_text()
edit('  async function api(op, b = {}) {',"""  const uncertain=()=>({lt:'Nepavyko patvirtinti atlygio. Atnaujink balansą.',en:'Reward unconfirmed. Refresh your balance.',ru:'Награда не подтверждена. Обновите баланс.'}[document.documentElement.lang]||'Reward unconfirmed. Refresh your balance.');
  async function api(op, b = {}) {
    const uid=accountKey();
    if(!uid)throw Error(tr('notReady'));
    const controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),8000);
    try {""")
edit("body: JSON.stringify({ op, ...b }),","signal:controller.signal, body: JSON.stringify({ op, ...b, accountId:uid }),")
edit("    if (!r.ok) throw Error(a.error || tr('error'));","""    if(uid!==accountKey() || (a.account&&a.account.id!==uid))throw Error(tr('notReady'));
    if (!r.ok) throw Object.assign(Error(a.error || tr('error')),{rejected:r.status<500});""")
edit('    return a;\n  }\n  function message',"""    return a;
    } finally {clearTimeout(timeout);}
  }
  async function settle(op,body,uid,day){
    try {return await api(op,body);}
    catch(e){
      cache=null;pending=null;cacheRevision++;
      if(e.rejected||uid!==accountKey())throw e;
      try {
        const r=await api(op==='finish'?'receipt':'state',body);
        if(op==='finish'?r.reward:r.state.day===day&&r.state.claimed)return r;
      } catch(_) {}
      throw Error(uncertain());
    }
  }
  function message""")
edit("state = active() ? (await api('daily')).state : guestGrant('daily');","state = active() ? (await settle('daily',{},accountKey(),state.day)).state : guestGrant('daily');")
edit('if (done) return;\n        done = true;', 'if (done || (settled && ring.disabled)) return;\n        done = true;')
edit('        cancel.hidden = true;',"""        cancel.hidden = true;
        number.textContent='…';
        ring.setAttribute('aria-label',tr('loading'));
        status.replaceChildren(E('small',tr('loading')));""")
edit('        ring.disabled = false;',"""        number.textContent='×';
        ring.setAttribute('aria-label',tr('close'));
        ring.disabled = false;""")
edit("          const before=window.KarmaAccounts.get().wallet;","          submitted=true;")
edit("const r=await api('finish',{token});state=r.state;","const r=await settle('finish',{token},account,adDay);state=r.state;")
edit("return {bank:r.account.wallet.bank-before.bank,credits:r.account.wallet.credits-before.credits};","return r.reward;")
edit('      completed = false;', '      completed = false, submitted=false, failure=null;')
edit("          status.classList.add('krHouseReceiptError');","          failure=e.message||tr('error');\n          status.classList.add('krHouseReceiptError');")
edit('function demo(grant,houseAccount=null)', 'function demo(grant,houseAccount=null,onError=()=>{})')
edit("failure=e.message||tr('error');","onError(e.message||tr('error'));")
edit("E('b', tr('noReward')), E('small', e.message || tr('error'))","E('b', e.message || tr('error'))")
edit("},account);\n        message(tr(completed?'saved':'noReward'));return;", """},account,msg=>{failure=msg;});
        message(failure||tr(completed?'saved':'noReward'),!!failure);return;""")
edit('if (token && !completed)', 'if (token && !completed && !submitted && account===accountKey())')
edit("        token = r.token;", """        token = r.token;
        if(account!==accountKey())throw Error(tr('notReady'));""")
edit("      busy = false;\n      draw();\n    }\n  }\n  $('krClose')","""      busy = false;
      if(account!==window.KarmaAccounts.get()?.id){state=null;refresh();}
      else draw();
    }
  }
  $('krClose')""")
edit("  $('krRefresh').onclick = ()=>{cache=null;refresh();};","""  $('krRefresh').onclick = async ()=>{
    cache=null;
    try{if(active())await api('state');}catch(_){}
    refresh();
  };""")
p.write_text(s)
if shutil.which('node'):subprocess.run(['node','--check',str(p)],check=True)
for path in ('app.py','public/index.html','public/online.js','public/karma-config.js','public/sw.js'):
    f=Path(path)
    f.write_text(f.read_text().replace('1.5.2','1.5.3').replace('karma-v152','karma-v153'))
