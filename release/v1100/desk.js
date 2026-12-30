  const pages={rules:'Taisyklės',about:'Apie žaidimą',strategy:'Taktika',modes:'Režimai','collection-guide':'Skrynių gidas'};
  function placements(host,data){
    const box=section(host,'AdSense · turinio puslapiai');
    box.append(el('small',data.ops.disabled?'Reklamos išjungtos serveryje.':'Po vieną vietą puslapyje. „Premium“ paskyroms nerodoma. Pakeitimai galioja nuo kito atidarymo.'));
    for(const [page,value] of Object.entries(data.ops.placements)){
      let enabled=value;
      const row=el('div',null,'koRow'),sw=button('',async()=>{
        if(sw.disabled||!api().isAdmin())return;
        sw.disabled=true;
        try{
          const answer=await send('display',{page,enabled:!enabled});
          enabled=answer.enabled;invalidate();paint();
        }catch(e){window.alert(problem(e));}finally{sw.disabled=false;}
      });
      function paint(){
        sw.textContent=enabled?'Įjungta':'Išjungta';
        sw.setAttribute('aria-pressed',String(enabled));
        sw.setAttribute('aria-label',pages[page]);
      }
      sw.disabled=data.ops.disabled;paint();row.append(el('span',pages[page]),sw);box.append(row);
    }
    box.append(el('small','H5 · tik testavimo režimas. „AdSense“ parodymai nesuteikia žaidimo atlygio.'));
  }
  function economy(host,data){
    const m=data.ops,grid=el('div',null,'kmGrid');
    for(const [label,key] of [['Paskyros','users'],['Žaidėjai kambariuose','players'],['Kambariai','rooms'],['Laukia „Ranked“','queue'],['Žetonai ◆','bank'],['Kreditai ◈','credits']])
      grid.append(metric(label,num(m[key])));
    host.append(grid);
    const card=section(host,'Balansai ir užsakymai');
    entry(card,'Paysera · '+method(data.mode),num(m.review)+' užsakymų reikia patikrinti');
    const a=data.settings;
    entry(card,'Dienos premijų ribos',a.enabled?'Iki '+num(Math.min(a.limit,3)*a.bank)+' ◆ arba '+num(Math.min(a.limit,2)*a.credits)+' ◈ pagal rūšį. Bendrai iki '+a.limit+' kartų, įskaitant ×2.':'Premijos išjungtos');
    card.append(el('small','Paskyrų likučiai ir kambariai rodomi užklausos metu. Pardavimų laikotarpį rinkis skiltyje „Pardavimai“.'));
  }
  function players(host){
    const box=section(host,'Žaidėjų valdymas'),q=el('input'),note=el('small'),out=el('div',null,'koList');
    q.type='search';q.maxLength=32;q.placeholder='Slapyvardis arba visas žaidėjo ID';q.id='koSearch';
    q.setAttribute('aria-label',q.placeholder);note.setAttribute('role','status');
    const go=button('Ieškoti',lookup);
    box.append(q,go,note,out);
    q.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();lookup();}};
    async function lookup(){
      if(go.disabled)return;
      go.disabled=true;out.replaceChildren();note.textContent='Ieškoma…';
      try{
        const r=await send('players',{q:q.value});
        if(!host.contains(box)||!api().isAdmin())return;
        note.textContent=r.more?'Rodoma 20 paskyrų. Patikslink paiešką.':'Rasta paskyrų · '+r.players.length;
        for(const p of r.players)out.append(person(p));
      }catch(e){note.textContent=problem(e);}finally{go.disabled=false;}
    }
    function person(p){
      const card=el('details',null,'koPerson'),s=el('summary',p.name+' · '+p.id.slice(-6)+(p.until?' · Blokuota':p.premium?' · Premium':''));
      card.append(s,el('small',p.id),el('b',num(p.bank)+' ◆   '+num(p.credits)+' ◈   '+num(p.xp)+' XP'));
      if(p.owner){card.append(el('small','Savininkas'));return card;}
      if(p.until)card.append(el('small',p.until===-1?'Neribotam laikui':'Iki '+new Date(p.until*1000).toLocaleString('lt-LT')));
      const reason=el('input'),act=el('select'),line=el('div',null,'kmGrid'),msg=el('small');
      reason.placeholder='Priežastis, matoma istorijoje';reason.maxLength=80;reason.setAttribute('aria-label',reason.placeholder);
      act.setAttribute('aria-label','Veiksmas');
      for(const [key,label] of p.until?[[0,'Atblokuoti']]:[['gift','Pridėti žetonų arba kreditų'],[86400,'Blokuoti parai'],[604800,'Blokuoti savaitei'],[-1,'Blokuoti neribotai']])act.add(new Option(label,key));
      const fields=[100000,100].map((max,i)=>{
        const title=i?'Kreditai':'Žetonai',lab=el('label',title),v=el('input');
        Object.assign(v,{type:'number',inputMode:'numeric',min:0,max,value:0,required:true});lab.append(v);line.append(lab);return v;
      });
      act.onchange=()=>{line.hidden=act.value!=='gift';};act.onchange();
      const run=button('Patvirtinti',async()=>{
        const gift=act.value==='gift',bank=+fields[0].value,credits=+fields[1].value;
        if(reason.value.trim().length<3){msg.textContent='Įrašyk priežastį.';return;}
        if(gift&&(fields.some(v=>!v.reportValidity())||!(bank||credits))){msg.textContent='Patikrink sumas.';return;}
        if(run.disabled||!confirm(p.name+' · '+p.id.slice(-6)+'\n'+(gift?'+'+bank+' ◆ / +'+credits+' ◈':act.selectedOptions[0].text)+'?'))return;
        run.disabled=true;
        try{
          const r=await send(gift?'grant':'restrict',{target:p.id,revision:p.revision,reason:reason.value,bank,credits,seconds:gift?0:+act.value});
          invalidate();card.replaceWith(person(r.player));note.textContent='Išsaugota · '+p.name;
        }catch(e){msg.textContent=problem(e);}finally{run.disabled=false;}
      });
      msg.setAttribute('role','status');card.append(act,line,reason,run,msg);return card;
    }
    lookup();
  }
  async function receipts(box){
    const who=api()?.get()?.id;
    if(!who||box.dataset.request)return;
    box.dataset.request='1';
    const list=box.querySelector('div');list.textContent=tr('Įkeliama…','Loading…','Загрузка…');
    try{
      const data=await send('receipts');
      if(!box.isConnected||api()?.get()?.id!==who)return;
      list.textContent=data.orders.length?'':tr('Užsakymų dar nėra.','No orders yet.','Пока нет заказов.');
      for(const [at,sku,cents,ch,state,id] of data.orders)
        entry(list,title(sku)+' · '+eur(cents),when(at)+' UTC · '+method(ch)+' · '+status(state)+' · #'+id.slice(-8));
    }catch(e){list.textContent=problem(e);}finally{delete box.dataset.request;}
  }
  document.addEventListener('toggle',event=>{
    if(event.target.id==='koReceipts'&&event.target.open)receipts(event.target);
  },true);
