"""Append to a fresh 1.9.5.1 assembly. No schema migration or external dependencies."""
from pathlib import Path
import gzip,shutil
from v1100 import guides
v=Path('release/v1100')
pub=Path('public')
def save(p,s):
    p.write_text(s)
    if p.suffix in ('.html','.css','.js') and p.name!='sw.js':
        Path(str(p)+'.gz').write_bytes(gzip.compress(s.encode(),mtime=0))
def edit(p,*pairs):
    s=p.read_text()
    for before,after in pairs:
        assert s.count(before)==1,(p,before[:65],s.count(before))
        s=s.replace(before,after)
    save(p,s)
for p in [Path('app.py'),*(pub/f for f in ('sw.js','index.html','karma-config.js','online.js'))]:
    s=p.read_text()
    assert '1.9.5.1' in s
    save(p,s.replace('1.9.5.1','1.10.0').replace('karma-v1951','karma-v1100'))
shutil.copyfile(v/'ops.py','karma_ops.py')
guides.build(pub,save)
p=Path('app.py')
s=p.read_text().replace('("about","rules","privacy","terms","support","privacy-settings")','(*karma_ops.PAGES,"privacy","terms","support","privacy-settings")')
assert s.count('*karma_ops.PAGES')==2
save(p,s)
edit(p,('def karma_display_eligible(request):','import karma_ops\ndef karma_display_eligible(request):'),
     ('    if name in ("about","rules"):','    if name in karma_ops.PAGES:'),
     ('        suffix = "-display" if karma_display_eligible(request) else ""','''        try:
            eligible=karma_display_eligible(request) and karma_ops.display(name)
        except Exception:
            eligible=False
        suffix = "-display" if eligible else ""'''),
     ('"Referrer-Policy":"strict-origin-when-cross-origin"','"Referrer-Policy":"strict-origin-when-cross-origin","Content-Security-Policy":"frame-ancestors \'none\'","X-Frame-Options":"DENY","Vary":"Cookie, Accept-Encoding"'),
     ('    outcomes = {}\n    season = seasons.current()', '    karma_ops.validate_result(room)\n    outcomes = {}\n    season = seasons.current()'))
edit(Path('accounts.py'),
     ('def session(request, uid, response):','''def session(request, uid, response):
    from karma_ops import blocked
    if blocked(user(uid)['profile']):
        if isinstance(response,web.HTTPFound):
            return web.HTTPFound('/?account_error=1')
        return fail('Paskyros prieiga apribota.',403)'''),
     ('    bank_results = dict(room.get("bankResults",{}))','''    from karma_ops import validate_result
    validate_result(room)
    bank_results = dict(room.get("bankResults",{}))'''))
edit(Path('commerce.py'),
     ("        if sku==PASS:\n            v=kp.state(ac.user(uid)['profile'])", """        if method in ('live','test') and ac.DB.execute(
            "SELECT 1 FROM karma_orders WHERE user_id=? AND sku=? AND channel=? AND state='pending' AND created>? LIMIT 1",
            (uid,sku,method,now-90)).fetchone():
            raise ValueError('Jau yra pradėtas mokėjimas. Patikrink užsakymų istoriją.')
        if sku==PASS:
            v=kp.state(ac.user(uid)['profile'])"""),
     ("        if op=='checkout':","""        if op=='receipts':
            orders=ac.DB.execute('SELECT created,sku,cents,channel,state,id FROM karma_orders WHERE user_id=? ORDER BY created DESC,id DESC LIMIT 20',(uid,)).fetchall()
            return ac.respond(dict(orders=orders))
        if op=='checkout':"""),
     ("or b.get('cents')!=CAT[sku][2]", "or type(b.get('cents')) is not int or b.get('cents')!=CAT[sku][2]"),
     ("        if op=='overview':\n            return ac.respond(summary(uid,b.get('days',7)))", """        import karma_ops
        if op in ('players','restrict','grant','display'):
            return karma_ops.manage(uid,b)
        if op=='overview':
            return ac.respond(dict(summary(uid,b.get('days',7)),ops=karma_ops.metrics()))"""))
edit(Path('rewards.py'),
     ('    claimed = last == today',"""    if mode=='google-test' and not ac.is_admin(uid):
        mode='off'
    claimed = last == today"""),
     ('publisher=PUBLISHER if MODE == "google-test"','publisher=PUBLISHER if mode == "google-test"'),
     ('    ac.DB.execute("UPDATE karma_users SET bank=bank+?,credits=credits+? WHERE id=?", (*amount, uid))', '''    if ac.DB.execute("UPDATE karma_users SET bank=bank+?,credits=credits+? WHERE id=? AND bank<=? AND credits<=?",
                     (*amount,uid,10**9-amount[0],10**6-amount[1])).rowcount!=1:
        raise ValueError("Viršytas paskyros likučio limitas.")'''))
edit(pub/'accounts.js',
     ('  function ads(host,data){',(v/'desk.js').read_text()+'\n  function ads(host,data){\n    placements(host,data);'),
     ("['about',tr('Apie žaidimą','About','Об игре')]", "['about',tr('Apie žaidimą','About','Об игре')],...Object.entries(pages).slice(2)"),
     ("tr('Google reklamos išjungtos','Google ads off','Реклама Google выключена')","'AdSense · '+Object.values(data.ops.placements).filter(Boolean).length+'/5'"),
     ('    if(!tab)return;\n    const periods=', '    if(!tab)return;\n    if(tab===4)return players(host);\n    const periods='),
     ('    periods.append(reload);host.append(periods);','    if(tab===5)periods.replaceChildren();\n    periods.append(reload);host.append(periods);'),
     ('[null,sales,ads,activity][tab]', '[null,sales,ads,activity,players,economy][tab]'),
     ("tr('Istorija','History','История')].map","tr('Istorija','History','История'),tr('Žaidėjai','Players','Игроки'),tr('Ekonomika','Economy','Экономика')].map"))
save(pub/'accounts.css',(pub/'accounts.css').read_text()+'\n'+(v/'desk.css').read_text())
edit(pub/'game.js',
     ('Tikrų mokėjimų nėra.</p>\x60,','''</p><p><a class="koGuide" target="_blank" rel="noopener" href="/modes">${cxText('Režimų gidas','Mode guide','Режимы')} ↗</a><a class="koGuide" target="_blank" rel="noopener" href="/strategy">${cxText('Žaidimo taktika','Strategy','Тактика')} ↗</a></p>`,'''),
     (" ${profileResult.seriesResult?seriesResultMarkup(profileResult.seriesResult):''}",''' ${profileResult.seriesResult?seriesResultMarkup(profileResult.seriesResult):''}
 <a class="koGuide" href="/strategy" target="_blank" rel="noopener">${cxText('Kada taupyti specialias kortas?','When to save special cards','Когда беречь особые карты?')} ↗</a>'''),
     ('<small>${r.price}</small></button>', '''<small>${r.price}</small>${r.amount%(type==='bank'?10000:10)===0&&r.amount>(type==='bank'?10000:10)?'<span class="koSaving">−'+(r.amount===(type==='bank'?20000:20)?'9,6':'16,2')+'%</span>':''}</button>'''),
     ('<div class="shopTopupFooter">Tai virtualus', '''<small>${cxText('Sutaupymas lyginant su tokios pačios sumos mažais paketais.','Savings compared with buying the same amount in small packs.','Экономия по сравнению с малыми пакетами.')}</small>
        ${window.KarmaAccounts?.active()?\x60<details id="koReceipts"><summary>${cxText('Užsakymų istorija','Order history','История заказов')}</summary><div></div></details>\x60:''}
        <div class="shopTopupFooter">Tai virtualus'''))
edit(pub/'cases.js',
     ('<small>${esc(l.free)}</small>', '''<small>${esc(l.free)}</small><a class="koGuide" href="/collection-guide" target="_blank" rel="noopener">${words('Kaip atrakinti skrynias?','How to unlock cases','Как открыть сундуки?')} ↗</a>'''),
     ('<p>${esc(l.odds)}</p>', '''<p>${esc(l.odds)}</p><p>${words('Surinkta','Collected','Собрано')} · ${c.items.length-c.left}/${c.items.length}</p>'''),
     ('<p class="kcCaseNote">${esc(c.enabled?progressNote(l):l.locked)}</p>', '''<p class="kcCaseNote">${esc(c.enabled?progressNote(l):l.locked)} ${['classic','royal'].includes(id)?words('Savaitė atsinaujina','Weekly reset','Сброс недели')+' · '+new Date((Math.floor((Date.now()+259200000)/604800000)+1)*604800000-259200000).toLocaleString(language(),{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}):''}</p>'''))
edit(pub/'pass.js',('    body.dataset.season = String(p.season);','''    const benefits=document.createElement('small');
    benefits.textContent=tr('Premium iki sezono pabaigos · papildomi prizai ir gidai be reklamų','Premium until season end · extra rewards and ad-free guides','Premium до конца сезона · награды и гайды без рекламы');
    body.querySelector('.kpHero').append(benefits);
    body.dataset.season = String(p.season);'''))
print('KARMA 1.10.0 built')
edit(pub/'accounts.js',('    const save=button(tr(\'Išsaugoti\',','''    const estimate=el('small');
    function updateEstimate(){
      const n=+fields.limit.value;
      estimate.textContent=flag.value==='0'?'Premijos sustabdytos.':
        'Per 7 dienas iki '+num(7*Math.min(n,3)*fields.bank.value)+' ◆ arba '+num(7*Math.min(n,2)*fields.credits.value)+' ◈ vienam žaidėjui. Dienos dovanos ir ×2 skaičiuojamos atskirai.';
    }
    const presets=el('div',null,'kmGrid');
    for(const [name,bank,credits,limit] of [['Saikingas',250,1,3],['Standartinis',500,1,5]]){
      presets.append(button(name,()=>{
        if(working)return;
        fields.bank.value=bank;fields.credits.value=credits;fields.limit.value=limit;
        updateEstimate();
      }));
    }
    form.oninput=updateEstimate;updateEstimate();
    form.append(el('small','Premijų variantai · pradeda galioti tik išsaugojus'),presets,estimate);
    const save=button(tr('Išsaugoti','''))
edit(pub/'reward-ads.js',('    await load(publisher);',"""    if(!['bank','credits','double'].includes(kind)||document.hidden)return false;
    await load(publisher);
    if(document.hidden)return false;"""),
     ('        dismissed = false;', '        offered = false, started = false, dismissed = false;'),
     ('            if (!done)\n              ask(','''            if (done||offered||document.hidden)return end(false);
            offered=true;
            ask('''),
     ('                  if (!done) showAdFn();', '''                  if(done||started)return;
                  if(document.hidden)return end(false);
                  started=true;
                  try{showAdFn();}catch(_){end(false);}'''),
     ('            viewed = true;', '            viewed = started && !dismissed;'))
