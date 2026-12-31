;(() => {
  'use strict';
  const tr=(lt,en,ru)=>({lt,en,ru})[window.KarmaI18n?.language || document.documentElement.lang]||lt;
  const labels={
    daily:['Diena','Daily','День'], weekly:['Savaitė','Weekly','Неделя'], badges:['Pasiekimai','Badges','Медали'],
    games:['Užbaik 10 partijų','Finish 10 games','Заверши 10 партий'],
    wins:['Laimėk 4 partijas','Win 4 games','Выиграй 4 партии'],
    online:['Užbaik 3 partijas internetu','Finish 3 multiplayer games','Заверши 3 сетевые партии'],
    special:['Panaudok 20 specialių kortų','Play 20 special cards','Сыграй 20 особых карт'],
    debut:['Pirma partija internetu','First multiplayer game','Первая сетевая партия'],
    victor:['5 pergalės internetu','5 multiplayer wins','5 побед по сети'],
    contender:['5 „Ranked“ partijos','5 ranked games','5 рейтинговых партий'],
    regular:['3 savaitės su visais atsiimtais atlygiais','Claim all weekly rewards in 3 weeks','Забери все недельные награды за 3 недели'],
    matches:['Užbaik 2 partijas','Finish 2 games','Заверши 2 партии'],
    burns:['Užversk 2 krūvas','Clear the pile twice','Сожги стопку дважды'],
    dWins:['Laimėk partiją','Win a game','Выиграй партию'],
    dSpecial:['Panaudok 3 specialias kortas','Play 3 special cards','Сыграй 3 особые карты']
  };
  const t=k=>tr(...labels[k]);
  const node=(tag,cls,text)=>{
    const el=document.createElement(tag);
    if(cls)el.className=cls;
    if(text!=null)el.textContent=text;
    return el;
  };
  function button(text,action,cls='kaBtn'){
    const el=node('button',cls,text);
    el.type='button';
    el.onclick=action;
    return el;
  }
  function bar(n,max){
    const track=node('div','kjBar'), fill=node('i');
    fill.style.width=Math.min(100,n*100/Math.max(1,max))+'%';
    track.append(fill);
    return track;
  }
  const dialog=node('dialog','kaDialog');
  dialog.id='kjDialog';
  dialog.setAttribute('data-no-i18n','');
  dialog.setAttribute('aria-labelledby','kjTitle');
  document.body.append(dialog);
  let tab='daily', inFlight=false;
  const account=()=>window.KarmaAccounts?.get();
  const day=()=>new Date().toISOString().slice(0,10);
  const stale=a=>a.daily.day!==day() || Date.parse(a.goals.week+'T00:00:00Z')+604800000<=Date.now();
  function menu(){
    const a=account(), el=document.querySelector('#dailyQuests strong');
    if(a?.goals && el){
      el.setAttribute('data-no-i18n','');
      el.textContent=tr('Misijos','Missions','Задания');
    }
  }
  function available(a,track){
    if(!a?.goals || stale(a))return [];
    return a.goals[track].filter(g=>!g.claimed && g.n>=g.target);
  }
  function daily(a){
    return [['matches',2,60],['special',3,40,'dSpecial'],['burns',2,70],['wins',1,100,'dWins']]
      .map(([id,target,xp,label])=>({id,target,xp,label,n:a.daily.progress[id]||0,claimed:a.daily.claimed.includes(id)}));
  }
  async function claim(g,b){
    if(inFlight)return;
    const a=account(), track=tab;
    if(stale(a)){await open(track);return;}
    inFlight=true;b.disabled=true;
    try{
      const ok=await window.KarmaAccounts.change(track==='daily'?'claim':'journey',
        {id:g.id,track,accountId:a.id,week:a.goals.week,day:a.daily.day});
      if(!ok)await window.KarmaAccounts.refresh();
      if(dialog.open && tab===track)render(ok?'+'+g.xp+' XP':tr('Patikrink progresą ir bandyk dar kartą.','Check progress and try again.','Проверь прогресс и повтори.'));
      window.KarmaNotifications?.update(true);
    }finally{inFlight=false;b.disabled=false;}
  }
  function header(title,caption,back){
    const head=node('header','kaHeader'), copy=node('div');
    const h=node('h2','',title);h.id='kjTitle';
    copy.append(node('div','kaEyebrow',caption),h);
    const close=button('×',()=>dialog.close(),'kaClose');
    close.setAttribute('aria-label',tr('Uždaryti','Close','Закрыть'));
    const prev=button('‹',back,'kjBack');
    prev.setAttribute('aria-label',tr('Atgal','Back','Назад'));
    head.append(prev,copy,close);
    return head;
  }
  function render(message=''){
    const a=account();if(!a?.goals)return;
    const panel=node('div','kaPanel'), tabs=node('div','kjTabs');
    panel.append(header(tr('Misijos','Missions','Задания'),'KARMA · '+a.profile.xp+' XP',()=>dialog.close()));
    const level=window.TrojkeDemo?.getLevelInfo?.();
    if(level){
      const progress=node('div','kjMeta');
      progress.append(node('small','',tr('Lygis','Level','Уровень')+' '+level.level+'  ·  '+level.remaining+' / '+level.need+' XP'),bar(level.remaining,level.need));
      panel.append(progress);
    }
    for(const k of ['daily','weekly','badges']){
      const b=button(t(k),()=>{tab=k;render();},'kaBtn');
      b.setAttribute('aria-pressed',String(tab===k));
      if(k!=='daily' && available(a,k).length)b.classList.add('kjDot');
      tabs.append(b);
    }
    panel.append(tabs);
    const goals=tab==='daily'?daily(a):a.goals[tab];
    const totals=a.profile.journey?.totals||{};
    const p=node('div','kjMeta');
    if(tab==='badges'){
      const rate=totals.games?Math.round(totals.wins*100/totals.games)+'%':'—';
      p.append(node('small','',tr('Nuo v1.20.0','Since v1.20.0','С v1.20.0')));
      const stats=node('div','kjStats');
      for(const [n,s] of [[totals.games||0,tr('Partijos','Games','Игры')],[rate,tr('Pergalės','Win rate','Победы')],[totals.burns||0,tr('Krūvos','Clears','Сожжено')]]){
        const item=node('div');item.append(node('b','',n),node('small','',s));stats.append(item);
      }
      p.append(stats);
    }else{
      const end=Date.parse((tab==='daily'?a.daily.day:a.goals.week)+'T00:00:00Z')+(tab==='daily'?1:7)*86400000;
      p.append(node('small','',tab==='daily'?tr('Paprastos partijos ir žaidimas už žetonus','Casual and chip games','Обычные игры и игры на фишки'):
        tr('Visos užbaigtos partijos, įskaitant „Ranked“','All completed games, including ranked','Все завершённые партии, включая рейтинг')));
      p.append(node('b','',tr('Iki ','Until ','До ')+new Date(end).toLocaleString(window.KarmaI18n?.language||'lt',{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'})));
    }
    panel.append(p);
    for(const g of goals){
      const card=node('div','kjGoal'),col=node('div'), ready=g.n>=g.target;
      const b=button(g.claimed?'✓':ready?tr('Atsiimti','Claim','Забрать'):'+'+g.xp+' XP',()=>claim(g,b),'kaBtn'+(ready&&!g.claimed?' primary':''));
      b.disabled=!ready||g.claimed;
      b.setAttribute('aria-label',t(g.label||g.id)+' · '+(g.claimed?tr('Atsiimta','Claimed','Получено'):b.textContent));
      col.append(node('strong','',t(g.label||g.id)),bar(g.n,g.target),
        node('small','',g.n+' / '+g.target+(ready?'  ·  +'+g.xp+' XP':'')));
      if(g.claimed)card.classList.add('kjDone');
      card.append(col,b);panel.append(card);
    }
    const status=node('div','kjStatus',message);
    status.setAttribute('role','status');
    panel.append(status,button(tr('Treniruotė','Practice','Тренировка')+'  ›',()=>practice(0,()=>render())));
    dialog.replaceChildren(panel);dialog.scrollTop=0;
  }
  async function open(track='daily'){
    if(!account()?.goals){window.KarmaAccounts?.open();return;}
    tab=track;
    if(stale(account()))await window.KarmaAccounts.refresh();
    if(!account()?.goals)return;
    if(stale(account())){
      window.TrojkeDemo?.notify?.(tr('Atnaujink ryšį ir bandyk dar kartą.','Reconnect and try again.','Проверь соединение и повтори.'));
      return;
    }
    render();
    if(!dialog.open)dialog.showModal();
  }
  const exercises=[
    ['8',['5','9','6'],'9',['Permušk aštuonetą','Beat the eight','Побей восьмёрку'],
     ['Rinkis aukštesnę kortą.','Choose a higher card.','Выбери карту старше.']],
    ['A',['7','2','J'],'2',['Pradėk vertes iš naujo','Reset the pile','Сбрось значение'],
     ['Po dvejeto tinka bet kuri korta.','Any card can follow a two.','После двойки подходит любая карта.']],
    ['Q',['3','6','8'],'3',['Perduok krūvą varžovui','Pass the pile to your opponent','Передай стопку сопернику'],
     ['Trejetas priverčia varžovą paimti krūvą ir praleisti ėjimą.','A three makes them take the pile and skip a turn.','Тройка заставляет забрать стопку и пропустить ход.']],
    ['K',['4','7','10'],'10',['Užversk krūvą','Clear the pile','Сожги стопку'],
     ['Dešimtukas pašalina visą krūvą.','A ten clears the whole pile.','Десятка сжигает всю стопку.']]
  ];
  function practice(step=0,back=()=>dialog.close()){
    const [top,hand,answer,title,hint]=exercises[step];
    const panel=node('div','kaPanel kjLesson');
    panel.append(header(tr('Treniruotė','Practice','Тренировка'),'KARMA · '+(step+1)+' / 4',()=>step?practice(step-1,back):back()),bar(step+1,4));
    const table=node('div','kjTable'),pile=node('div','kjCard',top+'♠'),cards=node('div','kjHand');
    const feedback=node('p','',tr('Pasirink kortą iš rankos.','Select a card from your hand.','Выбери карту из руки.'));
    feedback.setAttribute('role','status');
    table.append(pile);
    const last=step===3;
    const next=button(last?tr('Baigti','Finish','Готово'):tr('Toliau','Next','Далее'),()=>last?back():practice(step+1,back),'kaBtn primary');
    next.disabled=true;
    hand.forEach((value,i)=>{
      const face=value+['♥','♣','♦'][i];
      const b=button(face,()=>{
        if(value!==answer || !window.KarmaRules.valid({r:value},{r:top},true)){
          feedback.textContent=tr('Bandyk dar kartą. ','Try again. ','Попробуй ещё раз. ')+tr(...hint);
          b.disabled=true;return;
        }
        for(const x of cards.children)x.disabled=true;
        b.classList.add('kjPlayed');
        pile.textContent=step===3?'✓':step===2?'→':face;
        pile.classList.toggle('kjRed',i!==1 && step<2);
        feedback.textContent='✓ '+tr(...hint);next.disabled=false;
      },'kjCard'+(i!==1?' kjRed':''));
      cards.append(b);
    });
    panel.append(node('strong','',tr(...title)),table,cards,feedback,next);
    dialog.replaceChildren(panel);dialog.scrollTop=0;
    if(!dialog.open)dialog.showModal();
  }
  window.KarmaJourney={tr,open,practice,available,bar,menu};
  window.addEventListener('karma-account-ready',menu);
  window.addEventListener('karma-language-changed',menu);
  menu();
})();
