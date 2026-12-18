"""Install commerce on the tested 1.6.0 build. Fail on source drift."""
from pathlib import Path
import shutil
import subprocess

src=Path('release')
def edit(name,old,new):
    p=Path(name)
    s=p.read_text()
    if s.count(old)!=1:
        raise RuntimeError(f'{p} unexpected source {old[:80]}')
    p.write_text(s.replace(old,new))

for path in ('app.py','public/index.html','public/online.js','public/karma-config.js','public/sw.js'):
    f=Path(path)
    assert '1.6.0' in f.read_text()
    f.write_text(f.read_text().replace('1.6.0','1.7.0').replace('karma-v160','karma-v170'))
for f in ('commerce.py','commerce.sql'):
    shutil.copyfile(src/f,f)
edit('app.py','rewards.routes(app)',"""rewards.routes(app)
import commerce
app.router.add_post('/api/commerce',commerce.handler)
app.router.add_post('/api/paysera',commerce.webhook)""")
edit('accounts.py','    redeem.init(db)','    redeem.init(db)\n    import commerce\n    commerce.init(db)')
edit('accounts.py','    if is_admin(uid):\n        data.update(admin=True,',"""    import commerce
    owner=is_admin(uid)
    data['checkout']=commerce.channel() if uid and (owner or commerce.channel()=='live') else 'off'
    data['passSeason']=karma_pass.season()
    if owner:
        data.update(admin=True,""")
edit('redeem.py','            elif op == "redeem":',"""                import commerce
                commerce.audit(uid,"promo:"+c)
            elif op == "redeem":""")
r='rewards.py'
edit(r,'import accounts as ac','import accounts as ac\nimport commerce, karma_pass, json')
edit(r,'    r = db.execute("SELECT last_day,next_index FROM karma_login_rewards WHERE user_id=?", (uid,)).fetchone()\n    last, idx = r if r else ("", 0)', '''    config=commerce.settings
    mode=MODE if config['enabled'] else 'off'
    row=db.execute("SELECT r.last_day,r.next_index,u.profile FROM karma_users u LEFT JOIN karma_login_rewards r ON u.id=r.user_id WHERE u.id=?", (uid,)).fetchone()
    last,idx,profile=row or ('',0,'{}')
    idx=idx or 0
    if mode!='off' and karma_pass.state(json.loads(profile))['premium']:
        mode='premium' ''')
edit(r,'        totalLimit=TOTAL_LIMIT,\n        mode=MODE,',"""        totalLimit=config['limit'],mode=mode,revision=config['revision'],
        amounts={'bank':config['bank'],'credits':config['credits']},""")
edit(r,'    if MODE == "off":','    if s["mode"] == "off":')
edit(r,'sum(s["counts"].values()) >= TOTAL_LIMIT','sum(s["counts"].values()) >= s["totalLimit"]')
edit(r,'def reward_amount(kind,s):','''def reward_amount(kind,s,snapshot=""):
    if ":" in snapshot:
        _,bank,credits=snapshot.split(":")
        return dict(bank=int(bank),credits=int(credits))
    if kind in ("bank","credits") and snapshot=="":
        value=s['amounts'][kind]
        return dict(bank=value if kind=='bank' else 0,credits=value if kind=='credits' else 0)''')
edit(r,'SELECT kind FROM karma_ad_attempts','SELECT kind,mode FROM karma_ad_attempts')
edit(r,'reward_amount(row[0],current)','reward_amount(row[0],current,row[1])')
edit(r,'            token = secrets.token_urlsafe(24)',"""            if b.get('revision',s['revision'])!=s['revision'] or b.get('mode',s['mode'])!=s['mode']:
                raise ValueError('Atlygis pasikeitė. Atnaujink pasiūlymą.')
            quote=reward_amount(kind,s)
            snapshot=f"{s['mode']}:{quote['bank']}:{quote['credits']}"
            token = secrets.token_urlsafe(24)""")
edit(r,'(token, uid, today, kind, MODE, now, now + 180)','(token, uid, today, kind, snapshot, now, now + 180)')
edit(r,'                if ad_day != today or expires < now or mode != MODE or now - created < (8 if mode=="house" else 2):',"""                snapshot=mode
                mode=mode.split(':')[0]
                if ad_day != today or expires < now or mode != s['mode'] or now-created < {'house':8,'premium':0}.get(mode,2):""")
edit(r,'                reward=reward_amount(kind,s)','                reward=reward_amount(kind,s,snapshot)')
edit(r,'                db.execute("UPDATE karma_ad_attempts SET used=2 WHERE token=?", (token,))',"""                if db.execute("UPDATE karma_ad_attempts SET used=2 WHERE token=? AND used=0", (token,)).rowcount!=1:
                    raise ValueError("Šis atlygis jau atsiimtas.")""")
# Minimal receipt-only fixture in test_153.py has no profile column.
edit('release/test_153.py','bank INTEGER,credits INTEGER)','bank INTEGER,credits INTEGER,profile TEXT)')
edit('release/test_153.py',"VALUES('a',100,0)","VALUES('a',100,0,'{}')")
j='public/rewards.js'
edit(j,"        E('p', tr('prompt')),","""        E('p',s.mode==='premium'?'KARMA PASS · Premium':tr('prompt')),""")
edit(j,'`+${tr(kind)}`',"`+${s.amounts?s.amounts[kind].toLocaleString('lt-LT')+(kind==='bank'?' ◆':' ◈'):tr(kind)}`")
edit(j,"btn(s.mode === 'house' ?", "btn(s.mode==='premium'?noAds():s.mode === 'house' ?")
edit(j,"if (tab === 'ads') root.append", "if (tab === 'ads' && s.mode!=='premium') root.append")
edit(j,"${tr('remaining')}","${s.mode==='premium'?'Premium':tr('remaining')}")
edit(j,"  async function ad(kind) {","""  const noAds=()=>({lt:'Atsiimti be reklamos',en:'Claim without ads',ru:'Забрать без рекламы'}[document.documentElement.lang]||'Premium');
  window.addEventListener('karma-rewards-reset',()=>{cache=null;pending=null;cacheRevision++;if(d.open&&!busy)refresh();});
  async function ad(kind) {""")
edit(j,"await api('start', { kind })","await api('start', {kind,mode,revision:state.revision})")
edit(j,"      if(mode==='house' && account){","""      if(mode==='premium' && account){
        submitted=true;
        const r=await settle('finish',{token},account,adDay);
        state=r.state;completed=true;message('✓ +'+amount(r.reward));return;
      }
      if(mode==='house' && account){""")
edit(j,"      } else if (mode === 'demo') {","      } else if (mode === 'demo' && !account) {")
edit(j,"      if(mode==='house' && account){","      if((mode==='house'||mode==='demo') && account){")
edit(j,"        state = account ? (await api('finish', { token })).state : guestGrant(kind);","""        submitted=true;
        state = account ? (await settle('finish',{token},account,adDay)).state : guestGrant(kind);""")
# Preserve all original account functions, grant inputs and chest handlers.
panel=Path('owner-panel.html')
p=panel.read_text()
start=p.index('<strong>')
chests=p[p.index('<section class="kaChests">'):p.index('<small id="kaAdminSummary"')]
grant=p[p.index('<small id="kaAdminSummary"'):p.rindex('</section>')]
panel.write_text(p[:start]+'''<div class="kmHead"><small>KARMA / ADMIN</small><span id="kmBalance"></span></div>
<nav id="kmNav"></nav><div id="kmPersonal"><strong>Mano paskyros valdymas</strong>'''+grant+chests+'''</div>
<div id="kmBusiness" hidden></div></section>''')
a='public/accounts.js'
edit(a,'      adminAllowed = data.admin === true;',"""      adminAllowed = data.admin === true;
      window.KarmaShop?.session(data);""")
edit(a,'      ownerLabels();describeOwner();','      ownerLabels();describeOwner();window.KarmaShop?.panel();')
edit(a,"      describeOwner();\n      for(const id", "      describeOwner();window.KarmaShop?.balance();\n      for(const id")
edit(a,'    current = { ...current, ...a };',"""    if(current?.profile?.pass?.premium!==a.profile?.pass?.premium)window.dispatchEvent(new Event('karma-rewards-reset'));
    current = { ...current, ...a };
    window.KarmaShop?.balance();""")
edit(a,'    const controls=[...host.querySelectorAll(\'input,select,button\')];',"""    const controls=[...host.querySelectorAll('input:not(:disabled),select:not(:disabled),button:not(:disabled)')];""")
for ext in ('js','css'):
    with open('public/accounts.'+ext,'a') as out:
        out.write('\n'+(src/('commerce.'+ext)).read_text())
g='public/game.js'
edit(g,'    pendingTopupId = id;',"""    if(window.KarmaShop?.enabled())return window.KarmaShop.buy(pack.sku);
    pendingTopupId = id;""")
edit(g,'Rodomos siūlomos paketų kainos. Pirkti dar negalima: mokėjimai neįjungti.',"""${window.KarmaShop?.enabled()?window.KarmaShop.label():'Rodomos siūlomos paketų kainos. Pirkti dar negalima: mokėjimai neįjungti.'}""")
edit(g,' Galutines kainas rodys programėlių parduotuvė.','')
edit('public/index.html',' Tikri mokėjimai dar neįjungti.</p><div id="kaPrivateActions"', '</p><div id="kaPrivateActions"')
p='public/pass.js'
edit(p,'(!preview() && !window.KarmaAccounts?.isAdmin?.())','(!preview() && !window.KarmaAccounts?.isAdmin?.() && !window.KarmaShop?.enabled())')
edit(p,"!p.premium && !preview() ? ' · '","!p.premium && !preview() && !window.KarmaShop?.enabled() ? ' · '")
edit(p,'<p class="kpNote">${tr(\'Pergalė',"""<p class="kpNote">${tr('Premium iki sezono pabaigos · atlygiai be reklamų','Premium until season end · ad-free rewards','Premium до конца сезона · награды без рекламы')}</p><p class="kpNote">${tr('Pergalė""")
edit(p,"      } else if (signed() && window.KarmaAccounts?.isAdmin?.()) {","""      } else if (signed() && window.KarmaShop?.enabled() && !window.KarmaAccounts.isAdmin()) {
        window.KarmaShop.buy('karma.pass.premium');
      } else if (signed() && window.KarmaAccounts?.isAdmin?.()) {""")
edit(a,"      $('kaAdminSkin').value='';","""      $('kaAdminSkin').value='';
      const filter=$('kmFilter');
      if(filter?.value){filter.value='';filter.oninput();}""")
if shutil.which('node'):
    for path in Path('public').glob('*.js'):
        subprocess.run(['node','--check',str(path)],check=True)
