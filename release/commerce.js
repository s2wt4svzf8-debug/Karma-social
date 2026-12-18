/* Shop and private account tools. Private markup comes from the authenticated /me response. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const api = () => window.KarmaAccounts;
  const tr = (lt,en,ru) => ({lt,en,ru}[window.KarmaI18n?.language || document.documentElement.lang]||lt);
  const num = n => Number(n).toLocaleString('lt-LT');
  const eur = n => (n/100).toFixed(2).replace('.',',')+' €';
  const when = n => new Date(n*1000).toISOString().slice(5,16).replace('T',' ');
  const el = (tag,txt,cls) => {
    const n=document.createElement(tag);
    if(txt!=null)n.textContent=txt;
    if(cls)n.className=cls;
    return n;
  };
  function button(label,action,style='kaBtn'){
    const b=el('button',label,style);
    b.type='button'; b.onclick=action;return b;
  }
  const key=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('');
  const pass='karma.pass.premium';
  const packs={};
  for(const [type,unit,icon] of [['bank',10000,'◆'],['credits',10,'◈']]){
    [99,179,249].forEach((c,i)=>{
      const n=(i+1)*unit;
      packs['karma.'+type+'.'+n]=[num(n)+' '+icon,c];
    });
  }
  packs[pass]=['KARMA PASS · Premium',299];
  const title=sku=>packs[sku]?.[0]||sku;
  const label=()=>mode==='test'?tr('Paysera · Bandymas','Paysera · Test','Paysera · Тест'):'Paysera';
  const enabled=()=>!!api()?.active() && ['test','live'].includes(mode);
  const notify=msg=>window.TrojkeDemo?.notify?.(msg);
  let mode='off', season, days=7, epoch=0, working=false;
  async function send(op,values={}){
    const who=api().get()?.id;
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),op==='checkout'?32000:12000);
    try{
      const response=await fetch('/api/commerce',{method:'POST',credentials:'same-origin',cache:'no-store',
        headers:{'Content-Type':'application/json'},signal:controller.signal,body:JSON.stringify({...values,op,accountId:who})});
      const data=await response.json();
      if(!response.ok||who!==api().get()?.id)throw Error(data.error||tr('Patikrink paskyrą.','Check account.','Проверьте аккаунт.'));
      return data;
    }finally{clearTimeout(timer);}
  }
  const problem=e=>e.name==='AbortError'||e.name==='TypeError'||e.name==='SyntaxError'?
    tr('Ryšys nutrūko. Patikrink istoriją.','Connection lost. Check history.','Связь потеряна. Проверьте историю.'):e.message;
  async function buy(sku){
    if(!enabled()||!packs[sku]||working)return;
    const price=packs[sku][1];
    if(!window.confirm(label()+' · '+title(sku)+' · '+eur(price)+'\n'+
      (mode==='test'?tr('Bandomasis mokėjimas. Pinigai nebus nuskaičiuoti.','Test only. No charge.','Тест без оплаты.'):
      tr('Tęsti mokėjimą per „Paysera“?','Continue to Paysera?','Перейти к оплате?'))))return;
    working=true;
    try{
      const r=await send('checkout',{sku,id:key(),mode,season,cents:price});
      location.assign(r.url);
    }catch(e){window.alert(problem(e));}finally{working=false;}
  }
  async function returned(){
    const u=new URL(location.href);
    const id=u.searchParams.get('order');
    if(!/^[a-f0-9]{32}$/.test(id||'')||!api().active())return;
    try{
      for(let i=0;i<6;i++){
        const r=await send('receipt',{id});
        if(r.state!=='pending'||u.searchParams.has('back')||i===5){
          if(r.state==='paid')api().receive(r.account);
          const msg=r.state==='paid'?tr('Gauta','Received','Получено'):r.state==='pending'?
            tr('Mokėjimas nepatvirtintas','Payment unconfirmed','Оплата не подтверждена'):
            status(r.state);
          notify(msg+' · '+title(r.sku));
          u.searchParams.delete('order');u.searchParams.delete('back');history.replaceState(null,'',u);
          return;
        }
        await new Promise(resolve=>setTimeout(resolve,2000));
      }
    }catch(e){notify(problem(e));}
  }
  window.addEventListener('karma-account-ready',returned,{once:true});
  function balance(){
    const w=api().get()?.wallet;
    if(w&&$('kmBalance'))$('kmBalance').textContent=num(w.bank)+' ◆   ·   '+num(w.credits)+' ◈';
  }
  function status(s){
    return ({
      paid:tr('Įskaityta','Credited','Зачислено'),pending:tr('Laukiama','Pending','Ожидание'),
      failed:tr('Nepavyko','Failed','Ошибка'),canceled:tr('Atšaukta','Canceled','Отменено'),
      review:tr('Patikrinti','Review','Проверить'),refund_review:tr('Grąžinimo patikra','Review refund','Проверка возврата')
    })[s]||s;
  }
  function method(ch){
    return ({live:'Paysera',off:tr('Išjungta','Off','Выкл.'),simulation:tr('Bandymas','Simulation','Тест'),test:'Paysera TEST'})[ch]||ch;
  }
  function metric(k,v){
    const box=el('div',null,'kmMetric');
    box.append(el('small',k),el('b',v));return box;
  }
  function entry(host,top,line){
    const row=el('div',null,'kmLine');
    row.append(el('b',top),el('small',line));host.append(row);
  }
  function section(host,heading){
    const card=el('section',null,'kmCard');
    card.append(el('b',heading));host.append(card);return card;
  }
  function sales(host,data){
    const total=(test)=>data.sales.filter(([ch,state])=>test(ch,state)).reduce((a,r)=>a+r[2],0);
    const gross=data.sales.filter(([ch,state])=>ch==='live'&&state==='paid').reduce((n,r)=>n+r[3],0);
    const grid=el('div',null,'kmGrid');
    grid.append(metric(tr('Bruto pardavimai','Gross sales','Валовые продажи'),eur(gross)),
      metric(tr('Apmokėta','Paid','Оплачено'),total((c,s)=>c==='live'&&s==='paid')),
      metric(tr('Bandymų','Tests','Тестов'),total((c,s)=>c!=='live'&&s==='paid')),
      metric(tr('Patikrinti','Review','Проверить'),total((c,s)=>s.includes('review'))));
    host.append(grid,el('small','Paysera · '+method(data.mode)+'   /   '+tr('Google reklamos išjungtos','Google ads off','Реклама Google выключена')));
    const trial=section(host,tr('Išbandyti paketą','Test a pack','Проверить пакет'));
    trial.append(el('small',tr('Prizas bus pridėtas tik tau. Pinigai nenuskaičiuojami.','Only your account gets the reward. No charge.','Награда только на ваш аккаунт. Без оплаты.')));
    const sel=el('select');sel.id='kmSku';sel.setAttribute('aria-label',tr('Paketas','Pack','Пакет'));
    for(const [sku,[name,cents]] of Object.entries(packs))sel.add(new Option(name+' · '+eur(cents),sku));
    const msg=el('small');msg.setAttribute('role','status');
    let id=key();
    sel.onchange=()=>{id=key();msg.textContent='';};
    const run=button(tr('Pridėti bandymo prizą','Grant test reward','Начислить тестовую награду'),async()=>{
      if(working||!confirm(title(sel.value)+' · '+tr('Pridėti sau nemokamai?','Grant to yourself for free?','Добавить бесплатно?')))return;
      working=run.disabled=sel.disabled=true;
      try{
        const r=await send('simulate',{sku:sel.value,id,season});
        api().receive(r.account);balance();id=key();
        if(sel.isConnected&&!$('kmBusiness').hidden)await show(1,status(r.state)+' · '+title(sel.value));
      }catch(e){msg.textContent=problem(e);}
      finally{working=run.disabled=sel.disabled=false;}
    },'kaBtn primary');
    run.id='kmTry';trial.append(sel,run,msg);
    if(mode==='test')trial.append(button('Paysera TEST',()=>buy(sel.value)));
    const orders=section(host,tr('Paskutiniai užsakymai','Latest orders','Последние заказы'));
    if(!data.orders.length)orders.append(el('small',tr('Užsakymų dar nėra.','No orders yet.','Пока нет заказов.')));
    for(const [at,sku,cents,ch,state,id] of data.orders)
      entry(orders,title(sku)+' · '+eur(cents),when(at)+' · '+method(ch)+' · '+status(state)+' · #'+id.slice(-8));
  }
  function ads(host,data){
    const a=data.settings, claims=data.claims;
    const box=section(host,tr('Atsiimti atlygiai','Rewards claimed','Полученные награды'));
    entry(box,num(claims.bank||0)+' ◆   /   '+num(claims.credits||0)+' ◈   /   '+num(claims.double||0)+' ×2',
      tr('Kartai, įskaitant „Premium“.','Claims including Premium.','Включая Premium.'));
    const form=section(host,tr('Atlygis už peržiūrą','Reward per view','Награда за просмотр'));
    const flag=el('select');flag.id='kmEnabled';
    flag.add(new Option(tr('Įjungta','On','Вкл.'),'1'));flag.add(new Option(tr('Išjungta','Off','Выкл.'),'0'));
    flag.value=String(+a.enabled);
    const lab=el('label',tr('Reklamos ir „Premium“ premijos','Ads and Premium rewards','Реклама и бонусы Premium'));lab.append(flag);
    form.append(el('small',tr('Šaltinis','Source','Источник')+' · '+(data.adMode==='house'?'Juokingoji šaika':data.adMode)),lab);
    const fields={};
    for(const [k,name,max] of [['bank',tr('Žetonai ◆','Chips ◆','Фишки ◆'),10000],['credits',tr('Kreditai ◈','Credits ◈','Кредиты ◈'),10],['limit',tr('Dienos limitas','Daily limit','Лимит в день'),5]]){
      const label=el('label',name+' (1–'+num(max)+')'),input=el('input');
      Object.assign(input,{id:'km'+k,type:'number',inputMode:'numeric',min:1,max,value:a[k],required:true});
      label.append(input);form.append(label);fields[k]=input;
    }
    const msg=el('small');msg.setAttribute('role','status');
    const save=button(tr('Išsaugoti','Save changes','Сохранить'),async()=>{
      if(working||Object.values(fields).some(i=>!i.reportValidity()))return;
      if(!confirm(tr('Taikyti visiems žaidėjams?','Apply to all players?','Применить для всех игроков?')))return;
      working=save.disabled=true;flag.disabled=true;Object.values(fields).forEach(i=>i.disabled=true);
      try{
        const r=await send('configure',{revision:a.revision,enabled:flag.value==='1',bank:+fields.bank.value,credits:+fields.credits.value,limit:+fields.limit.value});
        a.revision=r.settings.revision;
        window.dispatchEvent(new Event('karma-rewards-reset'));
        msg.textContent=tr('Išsaugota visiems žaidėjams.','Saved for all players.','Сохранено для всех.');
      }catch(e){msg.textContent=problem(e);}
      finally{working=save.disabled=false;flag.disabled=false;Object.values(fields).forEach(i=>i.disabled=false);}
    },'kaBtn primary');
    save.id='kmSave';form.append(el('small',tr('Dviguba dovana priklauso nuo dienos prizo.','Double follows the daily prize.','Удвоение зависит от приза дня.')),save,msg);
  }
  function activity(host,data){
    const box=section(host,tr('Mano veiksmai','My actions','Мои действия'));
    if(!data.history.length)box.append(el('small',tr('Veiksmų nėra.','No activity.','Нет действий.')));
    for(const [at,bank,credits,detail] of data.history){
      const [action,xp]=detail.split('|xp='),[k,v,c,limit]=action.split(':');
      const labels={'pass-premium':'KARMA PASS · Premium',promo:tr('Dovanų kodas','Gift code','Промокод')+' · '+v,ads:tr('Reklamos','Ads','Реклама')+' · '+(v==='1'?'ON':'OFF')+' · '+c+' ◆ / '+limit+' ◈ / '+action.split(':')[4],
        simulation:method(k)+' · '+title(v),test:'Paysera TEST · '+title(v),'case':(v==='joker'?'Mythic':v)+' · '+c,
        'wardrobe-on':tr('Visa kosmetika įjungta','All cosmetics on','Все стили включены'),
        'wardrobe-off':tr('Visa kosmetika išjungta','All cosmetics off','Все стили выключены')};
      const items=[bank?'+'+num(bank)+' ◆':'',credits?'+'+num(credits)+' ◈':'',xp?'+'+num(xp)+' XP':'',labels[k]||action];
      entry(box,items.filter(Boolean).join(' · '),when(at)+' UTC');
    }
  }
  async function show(tab,note=''){
    const host=$('kmBusiness'),n=++epoch;
    $('kmPersonal').hidden=tab!==0;host.hidden=tab===0;
    [...$('kmNav').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(i===tab)));
    host.replaceChildren();balance();
    if(!tab)return;
    const periods=el('div',null,'kmPeriods');
    for(const d of [1,7,30]){
      const b=button(d===1?tr('Šiandien','Today','Сегодня'):d+tr(' d.',' days',' д.'),()=>show(tab));
      b.onclick=()=>{days=d;show(tab);};b.setAttribute('aria-pressed',String(d===days));periods.append(b);
    }
    const reload=button('↻',()=>show(tab));reload.setAttribute('aria-label',tr('Atnaujinti','Refresh','Обновить'));
    periods.append(reload);host.append(periods);
    const info=el('small',note||tr('Įkeliama…','Loading…','Загрузка…'),'kmInfo');
    info.setAttribute('role','status');host.append(info);
    try{
      const data=await send('overview',{days});
      if(epoch!==n||!host.isConnected||!api().isAdmin())return;
      info.textContent=note||tr('Laikotarpis pagal UTC','Period in UTC','Период по UTC');
      [null,sales,ads,activity][tab](host,data);
    }catch(e){info.textContent=problem(e);}
  }
  function panel(){
    const nav=$('kmNav');if(!nav)return;
    if(!$('kmFilter')){
      const filter=el('input');filter.type='search';filter.id='kmFilter';
      filter.placeholder=tr('Ieškoti pagal pavadinimą','Search items','Поиск по названию');
      filter.setAttribute('aria-label',filter.placeholder);
      const select=$('kaAdminSkin');
      select.before(filter);
      filter.oninput=()=>{
        const q=filter.value.trim().toLowerCase();
        if(!q||!filter.saved)filter.saved??=[...select.options];
        const filtered=filter.saved.filter((o,i)=>!i||!q||o.textContent.toLowerCase().includes(q));
        select.replaceChildren(...filtered);
        select.selectedIndex=0;
      };
    }
    $('kmFilter').value='';$('kmFilter').saved=null;
    nav.replaceChildren(...[tr('Paskyra','Account','Аккаунт'),tr('Pardavimai','Sales','Продажи'),tr('Reklamos','Ads','Реклама'),tr('Istorija','History','История')].map((s,i)=>button(s,()=>show(i))));
    show(0);
    requestAnimationFrame(()=>$('kaAdmin')?.scrollIntoView({block:'start'}));
  }
  window.KarmaShop={enabled,label,buy,balance,panel,session(data){mode=data.checkout||'off';season=data.passSeason;}};
})();
