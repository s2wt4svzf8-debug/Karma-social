  function renderCup(data){
    const t=tr,me=data.me;
    const tabs=E('div',null,'kjSwitch');
    for(const [prev,label] of [[false,t('Šią savaitę','This week','Эта неделя')],[true,t('Praėjusią','Last week','Прошлая')]]){
      const b=button(label,()=>{if(previousCup!==prev){previousCup=prev;load();}});
      b.setAttribute('aria-pressed',String(data.previous===prev));tabs.append(b);
    }
    const card=E('section',null,'kcSelf kWeeklyScore');
    card.append(E('small',data.week+' · RANKED'),E('strong',(me.position?'#'+me.position+'  ·  ':'')+fmt(me.points)+' / 60 '+t('tšk.','pts','очк.')),
      window.KarmaJourney.bar(me.played,10),
      E('span',me.played+' / 10 '+t('partijų','games','игр')+' · '+t('Pergalės','Wins','Победы')+' '+me.wins));
    root.append(tabs,card);
    if(!data.previous){
      root.append(E('small',t('Iki ','Ends ','До ')+new Date(data.ends).toLocaleString(window.KarmaI18n?.language||'lt',{weekday:'long',hour:'2-digit',minute:'2-digit',timeZoneName:'short'})));
      if(me.played<10)root.append(button(t('Žaisti Ranked','Play ranked','Играть в рейтинге'),()=>{
        d.close();window.TrojkeDemo.closeModal();window.TrojkeOnline.openRanked();
      },'kaBtn primary'));
    }
    const info=E('details',null,'kcSection');
    info.append(E('summary',t('Kaip skaičiuojami taškai?','How scoring works','Как начисляются очки')),
      E('p',t('Skaičiuojamos pirmos 10 per savaitę užbaigtų automatiškai parinktų Ranked partijų. Nauja taurė pirmadienį 00:00 UTC.','Your first 10 ranked matchmaking results count. A new cup starts Monday at 00:00 UTC.','Учитываются первые 10 результатов автоподбора Ranked. Начало в понедельник в 00:00 UTC.')),
      E('p','2 → 6 / 0  ·  3 → 6 / 3 / 0  ·  4 → 6 / 4 / 2 / 0'),
      E('p',t('Pasitraukus partija įskaitoma už 0 taškų. Surinkus po lygiai lemia pergalės. Jei ir jų po lygiai, vieta dalijamasi.','Leaving counts as a zero. Wins break ties, then players share the rank.','Выход приносит 0 и засчитывается. При равенстве сравниваются победы, затем место делится.')));
    root.append(info,E('b','TOP 100 · '+t('Dalyviai','Players','Игроки')+' '+fmt(data.total)));
    if(!data.items.length)root.append(E('p',t('Dar nėra rezultatų.','No results yet.','Пока нет результатов.'),'kcEmpty'));
    const list=E('div',null,'kcList');
    for(const p of data.items){
      const row=button('',()=>open('profile',p.id,'cup'),'kcPlayer');
      if(p.id===me.id)row.classList.add('kjSelf');
      const details=E('span',null,'kcInfo');
      details.append(E('strong',p.name),E('small',p.played+'/10 · '+t('Pergalės','Wins','Победы')+' '+p.wins));
      row.append(E('span','#'+p.position,'kcPosition'),avatar(p),details,E('b',fmt(p.points),'kcRP'));list.append(row);
    }
    root.append(list);
  }
  function profileExtras(data){
    const t=tr;
    if(['none','incoming'].includes(data.relationship)){
      const incoming=data.relationship==='incoming';
      const action=button(incoming?t('Priimti užklausą','Accept request','Принять заявку'):t('Pridėti į draugus','Add friend','Добавить в друзья'),async()=>{
        action.disabled=true;
        const key=seq;
        try{
          await api(incoming?'accept':'request',data.player.id);
          window.KarmaSocial.refresh();
          if(key===seq)load();
        }catch(e){if(key===seq){$('kcStatus').textContent=e.message;action.disabled=false;}}
      },'kaBtn primary');
      root.append(action);
    }else if(data.relationship==='outgoing')root.append(E('p',t('Užklausa išsiųsta','Request sent','Заявка отправлена')));
    if(!data.modes?.length)return;
    const panel=E('div',null,'kcSection');
    panel.append(E('h3',t('Pergalės pagal režimą','Wins by mode','Победы по режимам')));
    for(const m of data.modes){
      const line=E('div',null,'kcVersus');
      line.append(E('span',m.mode.toUpperCase()),E('strong',m.wins+' / '+m.played),E('small',Math.round(m.wins*100/m.played)+'%'));
      panel.append(line);
    }
    root.append(panel);
  }
