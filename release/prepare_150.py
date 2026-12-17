"""KARMA 1.5.0. Apply to the tested 1.4.6 build."""
from pathlib import Path
import re,subprocess,shutil
P=Path('public')
ac=Path('accounts.py')
owner=Path('owner-panel.html')
cases=P/'cases.js'
game=P/'game.js'
online=P/'online.js'
def patch(p,a,b):
    s=p.read_text()
    if s.count(a)!=1: raise RuntimeError((str(p),a[:70],s.count(a)))
    p.write_text(s.replace(a,b))
def block(p,a,b,new):
    s=p.read_text()
    start=s.index(a)
    patch(p,s[start:s.index(b,start)],new)
# Owner can always open an existing tier. All other reward requirements remain intact.
patch(ac,'    pool = [x for x in pool if not owned(p, x["type"], x["value"])]','''    available = [x for x in pool if not owned(p, x["type"], x["value"])]
    if admin and pool and not available:
        return dict(secrets.choice(pool),duplicate=True)
    pool = available''')
patch(ac,'"case:"+b["id"]+":"+case_reward["id"]','"case:"+b["id"]+":"+case_reward["id"]+(":owned" if case_reward.get("duplicate") else "")')
patch(game,'window.KarmaAccounts?.isAdmin()===true&&left>0','window.KarmaAccounts?.isAdmin()===true&&items.length>0')
patch(game,"if(!el('menu').classList.contains('on')) return null;\n      return (async()=>{","if(!admin&&!el('menu').classList.contains('on')) return null;\n      return (async()=>{")
patch(owner,'<strong>Mano paskyros valdymas</strong>', '''<strong>Mano paskyros valdymas</strong><section class="kaChests">
<b>Atidaryti skrynią</b><div>''' + ''.join(f'<button class="kaBtn" type="button" data-owner-chest="{k}" style="--tier:{color}"><img width="50" height="44" src="./assets/cases/{k}-closed.webp" alt="">{label}</button>' for k,label,color in [('classic','Classic','#70c7ff'),('royal','Royal','#c68aff'),('legendary','Legendary','#ffca69'),('joker','Mythic','#ff786e')])+'''</div><small>Progresas nesikeis. Surinkus visą rinkinį, jau turimas prizas nebus pridėtas antrą kartą.</small></section>''')
patch(P/'accounts.js','  function bindPrivateActions(){',"""  function bindPrivateActions(){
    $('kaAdminPanel').addEventListener('click',e=>{
      const b=e.target.closest('[data-owner-chest]');
      if(!b || !current || !adminAllowed || busy)return;
      if(!window.KarmaCases?.openOwner?.(b.dataset.ownerChest))
        $('kaAdminStatus').textContent='Skrynia nepasiekiama. Atnaujink puslapį.';
    });""")
with (P/'accounts.css').open('a') as f:f.write("""
.kaChests{display:grid;gap:8px;padding:12px 0;border-block:1px solid #d5b87933}
.kaChests>div{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
#kaAdminPanel .kaChests button{display:flex;align-items:center;justify-content:center;flex-direction:column;gap:2px;color:var(--tier);background:linear-gradient(150deg,#1c303f,#101d28);border:1px solid #ffffff24;border-radius:12px;padding:8px 2px;font-size:14px;touch-action:manipulation}
.kaChests img{object-fit:contain}
.kaChests button:active{transform:scale(.97)}
.kaChests button:focus-visible{outline:2px solid var(--tier);outline-offset:1px}
""")
patch(cases,'  let fromShop=false;',"""  let fromShop=false,ownerPanel=false;
  const language=()=>window.KarmaI18n?.language||document.documentElement.lang;
  const words=(lt,en,ru)=>({lt,en,ru}[language()]||en);
  const already=()=>words('Jau turi','Already owned','Уже есть');
  function openOwner(id){
    if(d.open||!window.KarmaAccounts?.isAdmin?.()||!cases().some(c=>c.id===id&&c.adminOpen))return false;
    ownerPanel=true;fromShop=false;detail(id);d.showModal();opening(false,true);
    return true;
  }""")
patch(cases,'window.KarmaCases={open,shopMarkup','window.KarmaCases={open,openOwner,shopMarkup')
patch(cases,'if(fromShop)close();else list();','if(ownerPanel||fromShop)close();else list();')
patch(cases,'if(fromShop)refreshShop();fromShop=false;', 'if(fromShop)refreshShop();fromShop=false;ownerPanel=false;')
patch(cases,"body.querySelector('#kcCasesTitle').textContent=l.ready;","body.querySelector('#kcCasesTitle').textContent=result.duplicate?already():l.ready;")
patch(cases,'${esc(isDemo?l.notAdded:l.added)}','${esc(reward.duplicate?words("Kolekcija jau pilna","Collection complete","Коллекция собрана"):l.added)}')
patch(cases,"${isDemo?'':`<button class=\"kcGoldButton\" data-case-action=\"inventory\">",'''${ownerPanel?`<button class="kcGoldButton" data-case-action="again-owner">${esc(words("Atidaryti dar kartą","Open again","Открыть ещё раз"))}</button>`:`<button class="kcGoldButton" data-case-action="inventory">''')
patch(cases,'${esc(l.again)}</button>',"${esc(ownerPanel?l.back:l.again)}</button>")
patch(cases,"case 'skip':reveal();break;", """case 'again-owner':if(ownerPanel&&phase==='result'){detail(selected);opening(false,true);}break;case 'skip':reveal();break;""")
patch(cases,'ADMIN · Atidaryti be progreso','Atidaryti kaip administratoriui')
cases.write_text(cases.read_text().replace('ADMIN · Open without progress','Open as administrator'))
patch(cases,'ADMIN · Открыть без прогресса','Открыть как администратор')
patch(cases,"  function prepare(id){return loadArt(id,'motion');}", """  function prepare(id){
    // Retain at most one decoded animation atlas on mobile.
    for(const k of preloads.keys())if(k.endsWith('-motion')&&k!==id+'-motion')preloads.delete(k);
    return loadArt(id,'motion');
  }""")
patch(cases,'img.onerror=()=>{preloads.delete(key);resolve(false);}', 'img.onerror=()=>{if(preloads.get(key)?.image===img)preloads.delete(key);resolve(false);}')
block(cases,'    const ready=await prepare(id);','    let reward=null;',"""    const trigger=body.querySelector(admin?'[data-case-action=admin-open]':'[data-case-action=open]');
    if(trigger)trigger.textContent=t().opening;
    body.setAttribute('aria-busy','true');
    const artReady=Promise.race([prepare(id),new Promise(resolve=>setTimeout(()=>resolve(false),1800))]);
""")
patch(cases,"    if(!reward){detail(id);", """    body.removeAttribute('aria-busy');
    if(!reward){detail(id);""")
patch(cases,"    demo=isDemo;result=reward;phase='opening';", """    const ready=await artReady;
    if(!d.open||phase!=='loading'||token!==loadingToken||selected!==id)return;
    demo=isDemo;result=reward;phase='opening';""")
patch(cases,"    chime('charge');animateScene(id,seq,reduced);","""    const staticResult=()=>{
      finishMotion=null;
      body.querySelector('.kc319Shell').classList.add('kcStatic');
      reveal();
    };
    if(!ready||reduced||document.hidden){staticResult();return;}
    try {chime('charge');animateScene(id,seq,false);}
    catch(_){staticResult();}
    if(phase==='opening')timer=setTimeout(()=>{if(seq===token&&phase==='opening')staticResult();},4500);""")
for old in ['Atidaryti nepavyko. Patikrink progresą ir vietinę saugyklą.','Could not open. Check progress and local storage.','Не удалось открыть. Проверь прогресс и хранилище.']:
    if old in cases.read_text(): patch(cases,old,{'A':'Nepavyko patvirtinti atidarymo. Patikrink ryšį ir kolekciją.','C':'Opening could not be confirmed. Check your connection and collection.','Н':'Не удалось подтвердить открытие. Проверьте соединение и коллекцию.'}[old[0]])
with (P/'cases.css').open('a') as f:f.write("""
#kcCasesDialog{overscroll-behavior:contain}
#kcCasesDialog button{touch-action:manipulation}
#kcCasesDialog [data-case-action="admin-open"]{min-height:44px;color:#ffdb97;border:1px solid #e4b97966;background:#26333e}
#kcCasesDialog .kcStatic .kc319Chest,#kcCasesDialog .kcStatic .kc319Burst{display:none}
#kcCasesDialog .kcStatic .kc319RewardClip{clip-path:none!important;overflow:visible}
#kcCasesDialog .kcStatic .kc319Reward{opacity:1!important;top:50%;transform:translate(-50%,-50%)!important}
#kcCasesDialog .kcCaseError{overflow-wrap:anywhere}
""")
# A failed or slow asset request must not lock the dialog or issue a second grant.
patch(P/'accounts.js',"    const r = await fetch('/api/accounts/' + route, {","""    const chest=route==='change' && ['case_open','case_admin_open'].includes(body.op);
    const controller=chest?new AbortController():null;
    const timeout=controller?setTimeout(()=>controller.abort(),12000):null;
    try {
    const r = await fetch('/api/accounts/' + route, {
      signal:controller?.signal,""")
patch(P/'accounts.js',"    return data;\n  }\n", """    return data;
    }finally{if(timeout)clearTimeout(timeout);}
  }
""")
patch(P/'accounts.js',"      window.TrojkeDemo?.notify?.(msg(e));\n      return false;", """      if(e.name==='AbortError' && (op==='case_open'||op==='case_admin_open')){
        refresh();
      }else window.TrojkeDemo?.notify?.(msg(e));
      return false;""")
patch(cases,"if(!reward){detail(id);body.insertAdjacentHTML('beforeend',", "if(!reward){detail(id);body.querySelector('.kcCaseHeader').insertAdjacentHTML('afterend',")
# Panel language uses the selected game language; no reload needed.
patch(P/'accounts.js',"  function describeOwner(){","""  const ownerWords=(lt,en,ru)=>({lt,en,ru}[window.KarmaI18n?.language||document.documentElement.lang]||lt);
  function ownerLabels(){
    const area=$('kaAdminPanel');
    if(!area)return;
    const label=(selector,lt,en,ru)=>{
      const node=area.querySelector(selector);
      if(node?.firstChild?.nodeType===3)node.firstChild.nodeValue=ownerWords(lt,en,ru);
    };
    label('strong','Mano paskyros valdymas','My account controls','Управление аккаунтом');
    label('.kaChests b','Atidaryti skrynią','Open a chest','Открыть сундук');
    label('.kaChests small','Progresas nesikeis. Jau turimas prizas nepridedamas antrą kartą.','Progress stays the same. Owned items are never added twice.','Прогресс сохранится. Повторный приз не дублируется.');
    label('label:has(#kaAdminBank)','Žetonai ◆','Chips ◆','Фишки ◆');
    label('label:has(#kaAdminCredits)','Kreditai ◈','Credits ◈','Кредиты ◈');
    label('label:has(#kaAdminXP)','Patirtis · XP','Experience · XP','Опыт · XP');
    label('label:has(#kaAdminSkin)','Kolekcija','Collection','Коллекция');
    label('label:has(#kaAdminSkin)+small','Įjungus visą kosmetiką galima naudoti visus dizainus, avatarus ir titulus. Išjungus išliks tavo daiktai.','All cosmetics unlocks every design, avatar and title. Your own items remain when switched off.','Доступны все стили, аватары и титулы. После отключения ваши предметы сохранятся.');
    label('[data-kx-open]','Dovanų kodai','Gift codes','Подарочные коды');
    label('#kaAdminGrant','Taikyti pakeitimus','Apply changes','Применить');
  }
  function describeOwner(){""")
patch(P/'accounts.js',"      describeOwner();\n      const select", "      ownerLabels();describeOwner();\n      const select")
patch(P/'accounts.js',"+' XP · Visa kosmetika '+(current.profile.fullWardrobe?'įjungta':'išjungta')", """+' XP · '+(current.profile.fullWardrobe?ownerWords('Visa kosmetika įjungta','All cosmetics on','Все стили включены'):ownerWords('Visa kosmetika išjungta','All cosmetics off','Все стили выключены'))""")
p=P/'accounts.js'
for lt,en,ru in [('Nepridėti','No item','Не добавлять'),('Įjungti visą kosmetiką','Enable all cosmetics','Включить все стили'),('Išjungti visą kosmetiką','Disable all cosmetics','Отключить все стили'),('Pridėti visus parduotuvės daiktus','Add all shop items','Добавить все предметы магазина'),('Saugoma…','Saving…','Сохранение…'),('Išsaugota. ','Saved. ','Сохранено. '),('. Balansas ','. Balance ','. Баланс '),('Skrynia nepasiekiama. Atnaujink puslapį.','Chest unavailable. Refresh the page.','Сундук недоступен. Обновите страницу.'),('Pasirink daiktą arba įvesk kiekį. Iki 1 000 000 žetonų ar XP ir 10 000 kreditų.','Choose an item or enter up to 1,000,000 chips or XP and 10,000 credits.','Выберите предмет или введите до 1 000 000 фишек или XP и 10 000 кредитов.')]:
    patch(p,repr(lt),f'ownerWords({lt!r},{en!r},{ru!r})')
patch(p,"submit.textContent='Taikyti pakeitimus';","submit.textContent=ownerWords('Taikyti pakeitimus','Apply changes','Применить');")
# Move a composited drag layer, keeping release coordinates identical to the last touch.
gesture=P/'gesture.js'
patch(gesture,"""    d.ghost.style.left=e.clientX-d.ox+'px';
    d.ghost.style.top=e.clientY-d.oy+'px';""","""    d.ghost.style.setProperty('transform','translate3d('+(e.clientX-d.ox)+'px,'+(e.clientY-d.oy)+'px,0)','important');""")
patch(gesture,"      ghost.classList.add('karmaDragGhost');","""      ghost.classList.add('karmaDragGhost');
      Object.assign(ghost.style,{left:'0px',top:'0px',willChange:'transform',transition:'none',animation:'none'});""")
cards=P/'card-experience.js'
patch(cards,'available = Math.max(60, h.clientWidth - 24);','trayWidth = h.clientWidth, available = Math.max(60, trayWidth - 24);')
patch(cards,'(h.clientWidth - full)','(trayWidth - full)')
patch(cards,'          const chars = Array.from(text);','          if(corner.children.length===2)return;\n          const chars = Array.from(text);')
patch(cards,'    for (const n of cards(h)) {\n      const old = before?.get(key(n));\n      const r = n.getBoundingClientRect();',"""    const positions=cards(h).map(n=>[n,n.getBoundingClientRect()]);
    for (const [n,r] of positions) {
      const old = before?.get(key(n));""")
# Reuse unchanged stacks and seats instead of rebuilding them on every hand selection.
patch(online,'  function reconcileHand(host, markup) {',"""  const boardMarkup=new WeakMap();
  function paintZone(node,html){
    if(boardMarkup.get(node)===html && node.childElementCount)return;
    node.innerHTML=html;boardMarkup.set(node,html);
  }
  function reconcileHand(host, markup) {""")
for zone in ('onlineOpponents','onlineOwnTable'):
    s=online.read_text()
    a=s.index(f"    $('{zone}').innerHTML = ")
    b=s.index(".join('');",a)+len(".join('');")
    patch(online,s[a:b],f"    paintZone($('{zone}'),"+s[a:b].split(' = ',1)[1][:-1]+");")
lang=P/'i18n.js'
patch(lang,'  function listen() {\n    observer.observe(document.body, {',"""  function listen() {
    // Lithuanian is the source. apply() still restores original text on language switches.
    if(lang==='lt')return;
    observer.observe(document.body, {""")
patch(lang,'  const observer = new MutationObserver((records) => {',"""  Object.assign(translations,{
    'ATVERČIAMA KORTA…':{en:'REVEALING CARD…',ru:'ОТКРЫТИЕ КАРТЫ…'},
    'Palauk, kol baigsis kortų veiksmas.':{en:'Wait for the cards to settle.',ru:'Дождитесь завершения хода.'},
    'KORTOS DALINAMOS…':{en:'DEALING…',ru:'РАЗДАЧА…'},
    'Atkuriamas ryšys…':{en:'Reconnecting…',ru:'Восстановление связи…'}
  });
  const observer = new MutationObserver((records) => {""")
# Only the matching sync response can release an unconfirmed move at the same revision.
app=Path('app.py')
patch(app,"                            await send(ws,public_view(room,i))\n                        continue\n                    if op == \"reaction\":",'''                            view=public_view(room,i)
                            sync_id=body.get("syncId")
                            if type(sync_id) is int and 0 < sync_id <= 9007199254740991:
                                view["syncId"]=sync_id
                            await send(ws,view)
                        continue
                    if op == "reaction":''')
patch(app,'                            raise ValueError("Partija arba ėjimas jau pasikeitė")','''                            await send(ws,{"type":"error","op":"move","message":"Partija arba ėjimas jau pasikeitė"})
                            await send(ws,public_view(room,i))
                            continue''')
patch(online,'  function stopMoveWait(){','  let moveSyncSequence=0;\n  function stopMoveWait(){')
patch(online,"      send('sync_state');\n    },1600);","      snapshot.syncId=++moveSyncSequence;\n      send('sync_state',{syncId:snapshot.syncId});\n    },1600);")
patch(online,"      if (\n        movePending &&\n        (packet.moves", """      if(movePending?.syncId && packet.syncId===movePending.syncId &&
         packet.matchId===movePending.matchId && packet.moves===movePending.moves){
        cancelThrow();
        stopMoveWait();
      }
      if (
        movePending &&
        (packet.moves""")

patch(game, """    p.hand.push(c, ...g.pile.splice(0));
    sort(p.hand);
    sel = [];""", """    const source=i===0 && opts.animations && !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
      ? centerOf('#pile') : null;
    const visible=[...g.pile.slice(-6),c];
    if(source)startMotion();
    p.hand.push(c, ...g.pile.splice(0));
    sort(p.hand);
    sel = [];""")
patch(game,"    ai();\n  }\n  function invalidHiddenCard", """    if(source)animatedPickup(i,visible,source);
    else ai();
  }
  function invalidHiddenCard""")
patch(game, "    privateReveal = { epoch, player: i };\n    closeHand();",
           "    privateReveal = { epoch, player: i };\n    closeHand();\n    render();")
patch(game,"myturn = !g.ended && !p.out && !pendingSpecial && g.turn === 0;",
          "myturn = !g.ended && !p.out && !privateReveal && !pendingSpecial && g.turn === 0;")

# Only cache-first for versioned, explicitly allowlisted static bundles.
sw=P/'sw.js'
patch(sw,"      const cache = await caches.open(CACHE);","""      const cache = await caches.open(CACHE);
      const assetURL=new URL(req.url);
      if(assetURL.searchParams.get('v')==='1.5.0' && /\\.(?:js|css)$/.test(assetURL.pathname)){
        const hit=await cache.match(req);
        if(hit)return hit;
      }""")
for p in (Path('app.py'),P/'index.html',online,P/'karma-config.js',sw):
    p.write_text(p.read_text().replace('1.4.6','1.5.0').replace('karma-v146','karma-v150'))
for p in (ac,Path('app.py')):compile(p.read_text(),str(p),'exec')
if shutil.which('node'):
    for path in (game,online,cases,gesture,cards,lang,sw,P/'accounts.js'):
        subprocess.run(['node','--check',str(path)],check=True)
print('KARMA 1.5.0 Polish Update assembled')
