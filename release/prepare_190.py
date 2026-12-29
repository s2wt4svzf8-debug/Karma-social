"""KARMA 1.9.0. Mobile motion and private pass controls."""
from pathlib import Path
import gzip, re
pub=Path('public')
src=Path('release')
def sub(s,old,new):
    if s.count(old)!=1: raise ValueError((old[:72],s.count(old)))
    return s.replace(old,new)
def block(s,a,b,new):
    i=s.index(a)
    return s[:i]+new+s[s.index(b,i):]
def save(p,s):
    p.write_text(s)
    if p.parent==pub and p.name!='sw.js':
        p.with_suffix(p.suffix+'.gz').write_bytes(gzip.compress(s.encode(),mtime=0))
for p in [Path('app.py'),*(pub/f for f in ('index.html','online.js','karma-config.js','sw.js'))]:
    s=p.read_text()
    assert '1.8.0' in s
    save(p,s.replace('1.8.0','1.9.0').replace('karma-v180','karma-v190'))

# Reserve final slots during refills: surviving cards slide only once.
p=pub/'card-experience.js'
s=sub(p.read_text(),'function layout(h, n, measuredWidth)', 'function layout(h, n, measuredWidth, slots)')
s=sub(s,'const p=slot(i);','const p=slot(slots?.[i]??i);')
s=sub(s,"    job.countTimers.forEach(clearTimeout);","    job.stop();")
s=sub(s,"    job.anims.forEach((a) => a.cancel());","")
s=sub(s,"const countTimers = [], originalDeck", "const originalDeck")
s=sub(s,"const restoreDeck = () => { deck.innerHTML = originalDeck;", "const restoreDeck = () => { if(deck.innerHTML!==originalDeck)deck.innerHTML = originalDeck;")
s=sub(s,"      anims = [],","")
s=sub(s,'if (target && target.getBoundingClientRect().width)','if (target)')
s=sub(s,'      const angle=parseFloat(style.', '      if(!r.width)return null;\n      const angle=parseFloat(style.')
s=block(s,"    layer.append(...plan", "    const timer = setTimeout", r'''    // Keep only near-term flights mounted. One deadline for the entire deal,
    // including slow devices and returning from a background tab.
    const queue=plan.filter(Boolean), running=new Set();
    const start=performance.now(), lead=8;
    let next=0, wake, stopped=false;
    for(const item of queue)if(item.hide)item.target.classList.add('kAwaitDeal');
    const pose=(x,y,a,s,sx=1)=>'translate3d('+x+'px,'+y+'px,0) rotate('+a+'deg) scale('+s*sx+','+s+')';
    function launch(item,wait){
      const {target,ghost,angle,scale,dx,dy,hide,face}=item;
      const reveal=()=>{if(hide)target.classList.remove('kAwaitDeal');};
      if(wait<=-flight){reveal();return;}
      layer.append(ghost);
      const a=ghost.animate([
        {opacity:0,transform:pose(0,0,0,scale)},
        {opacity:1,transform:pose(dx*.12,dy*.12,angle*.12,scale),offset:.12},
        {opacity:1,transform:pose(dx*.82,dy*.82,angle*.82,scale),offset:.82},
        {opacity:hide?1:0,transform:pose(dx,dy,angle,scale)}
      ],{delay:wait,duration:flight,fill:'forwards',easing:'cubic-bezier(.27,.44,.44,1)'});
      running.add(a);
      a.onfinish=()=>{
        running.delete(a);
        if(!stopped)reveal();
        ghost.remove();
      };
    }
    function pump(){
      if(stopped)return;
      const elapsed=performance.now()-start;
      while(next<queue.length && next*step<=elapsed+lead){
        launch(queue[next],next*step-elapsed);
        next++;
      }
      if(next)paintCount(startCount-next);
      if(next<queue.length)wake=setTimeout(pump,Math.max(1,next*step-elapsed));
    }
    function stop(){
      stopped=true;
      clearTimeout(wake);
      for(const a of running){a.onfinish=null;a.cancel();}
      for(const item of queue)if(item.hide)item.target.classList.remove('kAwaitDeal');
    }
    pump();
''')
s=sub(s,'{ timer, anims, layer, countTimers, restoreDeck }','{ timer, stop, layer, restoreDeck }')
save(p,s)
p=pub/'card-experience.css'
save(p,p.read_text()+'''
.karmaDealing .kAwaitDeal{visibility:hidden!important}
#onlineGame .centerplay.kFlightOpen{overflow:visible!important;position:relative;z-index:5}
#onlineGame .kFlightOpen #onlinePile{overflow:visible!important}
.karmaOnlineFlight,.motionCard,#onlinePile>.karmaLanding{transition:none!important;pointer-events:none}
.karmaOnlineFlight,.motionCard{will-change:transform,opacity;backface-visibility:hidden}
''')

p=pub/'card-experience.js'
save(p,sub(p.read_text(),'return {left:(trayWidth-full)/2+j*step,top,', '''const dpr=globalThis.devicePixelRatio||1;
      return {left:Math.round(((trayWidth-full)/2+j*step)*dpr)/dpr,top,'''))
p=pub/'gesture.css'
save(p,p.read_text().replace('scale(1.09)','scale(1)').replace('opacity:.94;','opacity:1!important;'))
p=pub/'gesture.js'
s=sub(p.read_text(),'  function cloneCard(','''  function devicePixel(v){
    const ratio=window.devicePixelRatio||1;
    return Math.round(v*ratio)/ratio;
  }
  function cloneCard(''')
s=s.replace('ghost.style.left = (','ghost.style.left = devicePixel(').replace('ghost.style.top = (','ghost.style.top = devicePixel(')
s=sub(s,"+d.tx+'px,'+d.ty+'px,0) scale('+d.scale+')'", "+devicePixel(d.tx)+'px,'+devicePixel(d.ty)+'px,0) scale(1)'")
s=re.sub(r'^ +d\.(?:zoom|scale)=.*\n','',s,flags=re.M)
save(p,s)

p=pub/'online.js'
s=sub(p.read_text(),'width:r.width}:null;', 'width:n.offsetWidth||r.width}:null;')
s=sub(s,'Math.min(166,88+Math.hypot(dx,dy)*.32)):178','Math.min(232,115+Math.hypot(dx,dy)*.36)):238')
s=sub(s,'Math.min(1.3,Math.max(.7,r.width/w))','Math.min(1.08,Math.max(.85,r.width/w))')
s=sub(s,'rotate(${release?0:-4}deg)','rotate(0deg)')
s=sub(s,"delay:i*16,easing:'cubic-bezier(.18,.68,.25,1)'","delay:i*16,easing:'cubic-bezier(.23,.44,.38,1)'")
s=block(s,'      return target.animate([\n        {translate:x+', '    }\n    const t=document.createElement', '''      const stage=target.closest('.centerplay');
      stage?.classList.add('kFlightOpen');
      target.classList.add('karmaLanding');
      const a=target.animate([
        {translate:x+'px '+y+'px'},
        {translate:'0px 0px'}
      ],{duration:290,delay,easing:'cubic-bezier(.23,.44,.38,1)',fill:'backwards'});
      const done=()=>{
        target.classList.remove('karmaLanding');
        if(!stage?.querySelector('.karmaLanding'))stage?.classList.remove('kFlightOpen');
      };
      a.finished.then(done,done);
      return a;
''')
s=sub(s,"n.style.padding=vars['--fan-pad'];","""n.style.padding=vars['--fan-pad'];
      n.style.borderRadius='7px';
      n.style.boxShadow='-2px 3px 7px #0007';
      n.querySelector('.corner').style.letterSpacing='-.06em';""")
s=block(s,"    const a=n.animate([{transform:'translate(0,0) rotate(-7deg)'","    // An early card",'''    const a=n.animate([
      {transform:'translate3d(0,0,0) rotate(0deg)',opacity:1},
      {transform:'translate3d('+dx+'px,'+dy+'px,0) rotate('+(to.angle||0)+'deg)',opacity:1}
    ],{duration:290,delay,easing:'cubic-bezier(.23,.44,.38,1)',fill:'forwards'});
''')
s=sub(s,'    const reposition=hand.length', '''    const full=arrival?.incoming.length&&!arrival.holding ? you.hand||[] : hand;
    const slots=full===hand ? undefined : hand.map(c=>full.findIndex(v=>v.id===c.id));
    const fanSize=window.innerWidth+'x'+window.innerHeight+':'+full.length+':'+(slots||'');
    const reposition=hand.length''')
s=sub(s,"tray.dataset.fanSize!==window.innerWidth+'x'+window.innerHeight","tray.dataset.fanSize!==fanSize")
s=sub(s,"tray.dataset.fanSize=window.innerWidth+'x'+window.innerHeight","tray.dataset.fanSize=fanSize")
s=sub(s,'onlineFitHand(hand.length,fanWidth);','onlineFitHand(full.length,fanWidth);')
s=sub(s,'layout(tray,hand.length,fanWidth);','layout(tray,full.length,fanWidth,slots);')
s=sub(s,"  function showHand() {", """  let drawerMarkup='';
  function showHand() {
    reconcileHand($('onlineHandGrid'),drawerMarkup);
    if(room)paintSelection(room.players[room.you].hand||[]);
    paintThrow();""")
s=sub(s,"    reconcileHand($('onlineHandGrid'),handMarkup);","    drawerMarkup=handMarkup;\n    if(prevScroll!==null)reconcileHand(drawer,handMarkup);")
save(p,s)

p=pub/'game.js'
s=sub(p.read_text(),"    const app = rectOf('.app');\n    if (!app) return 0;", "    const app = layer.appRect ||= rectOf('.app');\n    if (!app) return 0;")
s=block(s,"    node.animate(\n      [\n        { transform: 'translate(0px,0px) scale(1) rotate(-5deg)'","    return delay + duration;",'''    node.style.opacity='0';
    node.animate([
      {transform:'translate3d(0,0,0) scale(1)',opacity:1},
      {transform:`translate3d(${dx}px,${dy}px,0) scale(${scaled})`,opacity:1}
    ],{duration,delay,easing:'cubic-bezier(.23,.44,.38,1)',fill:'forwards'});
''')
s=sub(s,"  function openHand() {", """  const zoneCache=new WeakMap();
  function mountZone(node,html){
    if(zoneCache.get(node)===html && node.firstChild)return;
    node.innerHTML=html;
    zoneCache.set(node,html);
  }
  function openHand() {""")
for zone,marker in [('opponents',"    el('deck').innerHTML = shownDeckCount"),('deck',"    el('deckcount').textContent = `Kaladė · ${shownDeckCount}"),('myTable',"    el('hand').innerHTML = visibleHand")]:
    a=f"    el('{zone}').innerHTML = "
    i=s.index(a,s.index('    const shownDeckCount = motionBusy'))
    j=s.index(marker,i)
    assert s[j-2:j]==';\n'
    s=s[:i]+f"    mountZone(el('{zone}'),"+s[i+len(a):j-2]+');\n'+s[j:]
s=sub(s,"    el('handGrid').innerHTML = visibleHand.length","    if(el('handOverlay').classList.contains('visible'))el('handGrid').innerHTML = visibleHand.length")
s=sub(s,'fitHand(visibleHand.length,handWidth);', 'fitHand(p.hand.length,handWidth);\n    const slots=p.hand.length===visibleHand.length?undefined:visibleHand.map(c=>p.hand.findIndex(v=>v.id===c.id));')
s=sub(s,"layout(el('hand'), visibleHand.length,handWidth)","layout(el('hand'),p.hand.length,handWidth,slots)")
save(p,s)

# Owner-only pass suspension. Keep progress and claims on the existing season row.
p=Path('accounts.py')
save(p,sub(p.read_text(),'            elif op == "pass_admin":','''            elif op == "pass_admin_pause":
                if not is_admin(uid):
                    return fail("Prieiga negalima.", 403)
                current_pass = karma_pass.validate_season(p, b)
                if current_pass["premium"]:
                    current_pass.update(premium=False,paused=True)
                    DB.execute(
                        "INSERT INTO karma_admin_audit(user_id,created,bank,credits,skin) VALUES(?,?,?,?,?)",
                        (uid, int(time.time()), 0, 0, "pass-paused"),
                    )
            elif op == "pass_admin":'''))
p=Path('karma_pass.py')
save(p,sub(p.read_text(),'    validate_season(p, b)["premium"] = True','''    v = validate_season(p,b)
    v.pop("paused",None)
    v["premium"] = True'''))
p=Path('commerce.py')
s=sub(p.read_text(),"""            if type(season) is not int or season!=kp.season() or kp.state(ac.user(uid)['profile'])['premium']:""","""            v=kp.state(ac.user(uid)['profile'])
            if type(season) is not int or season!=kp.season() or v['premium'] or v.get('paused'):""")
s=sub(s,"ok=season==kp.season() and not kp.state(profile)['premium']","v=kp.state(profile)\n            ok=season==kp.season() and not v['premium'] and not v.get('paused')")
save(p,s)

# Owner preview uses the same slot placement, without ad code or requests.
for name in ('rules','about'):
    html=(pub/f'info-{name}-display.html').read_text()
    html=re.sub(r'<script\b.*?</script>', '',html,flags=re.S|re.I)
    html,n=re.subn(r'<ins\b.*?</ins>', '''<div id="preview-slot" style="min-height:180px;display:grid;place-items:center;text-align:center;border:1px dashed #d2b579;border-radius:12px;background:#1a303c;color:#ffe1a3">Reklamos vieta · peržiūra<br>Reklama neužklausiama</div>''',html,flags=re.S)
    assert n==1 and 'googlesyndication.com' not in html and '<script' not in html
    Path(f'owner-{name}.html').write_text(html)
p=Path('app.py')
save(p,sub(p.read_text(),'        suffix = "-display" if karma_display_eligible(request) else ""','''        if getattr(request,"query",{}).get("preview") == "slot":
            uid=accounts.identity(request)
            if not uid or not accounts.is_admin(uid):
                raise web.HTTPForbidden()
            import karma_pass
            if karma_pass.state(accounts.user(uid)["profile"])["premium"]:
                raise web.HTTPForbidden(text="Pirmiausia išjunk „Premium“.")
            return web.FileResponse(PUBLIC.parent / ("owner-"+name+".html"),
                headers={"Cache-Control":"private, no-store","X-Robots-Tag":"noindex"})
        suffix = "-display" if karma_display_eligible(request) else ""'''))

p=Path('owner-panel.html')
save(p,sub(p.read_text(),'<div id="kmPersonal">','''<section id="kmAccess"></section><div id="kmPersonal">'''))
p=pub/'accounts.js'
s=sub(p.read_text(),"  function balance(){","  function balance(){\n    paintAccess();")
s=sub(s,"const labels={'pass-premium':","const labels={'pass-paused':tr('Premium išjungtas','Premium off','Premium выключен'),'pass-premium':")
s=sub(s,"  async function show(tab,note=''){",r'''  let passBusy=false;
  function paintAccess(){
    const box=$('kmAccess');
    if(!box||!api()?.isAdmin())return;
    const pass=api().get()?.profile?.pass;
    const active=!!pass?.premium && pass.season===season;
    const row=el('div',null,'kmAccessHead');
    row.append(el('b','KARMA PASS'),el('span',active?'Premium':tr('Standartinė','Standard','Стандарт')));
    const hint=el('p',active ?
      tr('Reklamos paslėptos. Išjungus išliks XP ir prizai.','Ads hidden. Switching off keeps XP and rewards.','Реклама скрыта. Опыт и награды сохранятся.') :
      tr('Gali tikrinti reklamos vietas. Keiti tik savo paskyrą.','Check ad placements. Only your account changes.','Проверь места для рекламы. Только для твоего аккаунта.'));
    const on=tr('Įjungti „Premium“','Enable Premium','Включить Premium');
    const off=tr('Išjungti „Premium“','Disable Premium','Отключить Premium');
    const toggle=button(passBusy?tr('Saugoma…','Saving…','Сохранение…'):active?off:on,async()=>{
      if(passBusy||!api().isAdmin())return;
      passBusy=true;paintAccess();
      let saved=false;
      try{saved=await api().change(active?'pass_admin_pause':'pass_admin',{season});}
      finally{passBusy=false;paintAccess();}
      if(!saved)box.querySelector('p').textContent=tr('Nepavyko išsaugoti. Atnaujink paskyrą.','Save failed. Refresh your account.','Ошибка. Обнови аккаунт.');
      else $('kmPremium')?.focus({preventScroll:true});
    });
    toggle.id='kmPremium';toggle.disabled=passBusy;
    toggle.setAttribute('aria-pressed',String(active));toggle.setAttribute('aria-label','Premium');
    box.dataset.active=String(active);
    hint.setAttribute('role','status');
    box.replaceChildren(row,hint,toggle);
    if(!active){
      const links=el('div',null,'kmPreview');
      for(const [path,label] of [['rules',tr('Taisyklės','Rules','Правила')],['about',tr('Apie žaidimą','About','Об игре')]]){
        const a=el('a',label+' ↗');a.href='/'+path+'?preview=slot#preview-slot';
        a.target='_blank';a.rel='noopener';links.append(a);
      }
      box.append(el('small',tr('Vietų peržiūra be tikrų reklamų','Preview without live ads','Просмотр без рекламы')),links);
    }
  }
  async function show(tab,note=''){''')
s=sub(s,"    $('kmPersonal').hidden=tab!==0;", "    if($('kmAccess'))$('kmAccess').hidden=tab!==0&&tab!==2;\n    $('kmPersonal').hidden=tab!==0;")
save(p,s)
p=pub/'accounts.css'
save(p,p.read_text()+'''
#kaAdminPanel #kmAccess:not([hidden]){display:grid;gap:9px;padding:13px;border-radius:14px;background:linear-gradient(125deg,#203f4b,#132b39);border:1px solid #47707a}
#kmAccess .kmAccessHead{display:flex;align-items:center;justify-content:space-between;font-size:13px;letter-spacing:1px;color:#ffdf9c;flex-wrap:wrap;gap:6px}
#kmAccess .kmAccessHead span{letter-spacing:0;border-radius:20px;padding:4px 10px;background:#13303b;color:#c3dfec;font-size:12px}
#kmAccess[data-active=true] .kmAccessHead span{background:#154c44;color:#95f5ce}
#kaAdminPanel #kmAccess p{margin:0;color:#e5f3f5;font-size:13px;line-height:1.4}
#kaAdminPanel #kmPremium{width:100%;min-height:44px;background:#f8d99e;color:#132733;border:none;border-radius:10px;font-weight:800}
#kaAdminPanel #kmPremium[aria-pressed=true]{background:#10232f;border:1px solid #698895;color:#fff4db}
#kaAdminPanel #kmNav button{min-height:40px}
#kaAdminPanel #kmAccess small{color:#c4d7df;font-size:12px;line-height:1.3}
#kmAccess .kmPreview{display:flex;gap:8px}
#kmAccess .kmPreview a{flex:1;display:grid;place-items:center;background:#102633;color:#c2ebfd;font-size:13px;text-decoration:none;text-align:center;border-radius:9px;padding:5px;min-height:38px}
''')

# Aim local draws at the sorted slot. Never show the faces of opponents' draws.
p=pub/'game.js'
s=sub(p.read_text(),"snapshot.duration = snapshot.owner ? (release ? 105 : 178) : 380;",'''snapshot.duration = !snapshot.owner ? 290 : release && snapshot.pile
      ? Math.round(Math.min(232,115+Math.hypot(release.x-snapshot.pile.x,release.y-snapshot.pile.y)*.36))
      : 238;''')
s=sub(s,"    const drawn = snapshot.oldDeck - g.deck.length;",'''    const drawn = snapshot.oldDeck - g.deck.length;
    const local=drawn && snapshot.owner && !el('handOverlay').classList.contains('visible');
    const cards=g.players[0].hand;
    const incoming=local?cards.filter(c=>!snapshot.oldHand.includes(c.id)):[];
    const tray=local && rectOf(el('hand'));
    const fan=tray && window.KarmaCards?.fanGeometry?.(el('hand').clientWidth,cards.length);
    const landing=c=>{
      const slot=fan.slot(cards.indexOf(c));
      return {...slot,fan,x:tray.x+slot.left+slot.width/2,y:tray.y+slot.top+slot.height/2};
    };''')
s=sub(s,"        to: hand,\n        html: back(),\n        delay: lastDiscardArrival + 55 + j * 100,",'''        to: fan && incoming[j] ? landing(incoming[j]) : hand,
        html: fan && incoming[j] ? card(incoming[j]) : back(),
        delay: lastDiscardArrival + 24 + j * 80,''')
s=sub(s,"    const w = Math.max(48, Math.min(68, from.width || 62)),\n      h = w * 1.44;",'''    const w = to.fan ? to.width : Math.max(48, Math.min(68, from.width || 62)),
      h = to.fan ? to.height : w * 1.44;
    if(to.fan){
      const vars=to.fan.vars;
      node.style.transformOrigin='50% 85%';
      node.style.padding=vars['--fan-pad'];
      node.querySelector('.corner').style.fontSize=vars['--fan-corner'];
      node.querySelector('.corner').style.letterSpacing='-.06em';
      node.querySelector('.centerSuit').style.fontSize=vars['--fan-suit'];
      node.querySelector('.lowcorner').style.fontSize=vars['--fan-low'];
      if(to.fan.compact)node.querySelector('.lowcorner').style.visibility='hidden';
    }''')
s=sub(s,"{transform:'translate3d(0,0,0) scale(1)',opacity:1}","{transform:'translate3d(0,0,0) scale(1) rotate(0deg)',opacity:1}")
s=sub(s,'scale(${scaled})`,opacity:1}', 'scale(${scaled}) rotate(${to.angle||0}deg)`,opacity:1}')
save(p,s)
print('KARMA 1.9.0 mobile motion and private pass tools built')
