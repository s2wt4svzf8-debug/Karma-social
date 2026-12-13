(() => {
  'use strict';
  const d=document.getElementById('kcCasesDialog'), body=document.getElementById('kcCasesBody');
  if(!d||!body) return;
  const game=()=>window.TrojkeDemo;
  const spec={classic:{name:'Classic Case',rarity:'Rare',color:'#70c7ff'},royal:{name:'Royal Case',rarity:'Epic',color:'#c68aff'},legendary:{name:'Legendary Case',rarity:'Legendary',color:'#ffca69'},joker:{name:"Joker’s Case",rarity:'Mythic',color:'#ff6f66'}};
  const copy={
    lt:{title:'KARMA skrynios',sub:'Atrask išskirtinius kolekcinius daiktus.',hub:'Skrynios',hubSub:'Savaitiniai iššūkiai ir retos kolekcijos',free:'Tik už žaidimą · jokių mokamų raktų',local:'Bandomoji sistema · svečio įrenginyje. Įskaitomos tik užbaigtos nemokamos partijos prieš botus nuo šio atnaujinimo.',locked:'Atlygius bus galima gauti prijungus serverio sistemą. Demonstracija veikia.',classic:'10 partijų per UTC savaitę',royal:'5 pergalės per UTC savaitę',legendary:'Kas 25 pergales',joker:'Kas 50 pergalių',available:'Galima atidaryti',collected:'Šią savaitę atidaryta',complete:'Visi daiktai surinkti',progress:'Progresas',back:'Atgal',open:'Atidaryti dėžę',demo:'Išbandyti atidarymą',demoNote:'Demonstracija · atlygis nepridedamas',possible:'Galimi daiktai ir tikimybės',odds:'Tikimybės vienodos visiems dar neturimiems šios dėžės daiktams. Jau turimų daiktų negausi.',owned:'Turima',exclusive:'Tik iš dėžių',ready:'Naujas daiktas!',demoReady:'Atidarymo demonstracija',added:'Pridėta į inventorių',notAdded:'Demonstracija – inventorius nepakeistas',inventory:'Į inventorių',again:'Grįžti į dėžes',opening:'Dėžė atidaroma…',skip:'Praleisti animaciją',error:'Atidaryti nepavyko. Patikrink progresą ir vietinę saugyklą.',cards:'Kortų skinas',tables:'Stalo skinas',frames:'Rėmelis',sound:'Garsas',close:'Uždaryti'},
    en:{title:'KARMA Cases',sub:'Discover exclusive collectible cosmetics.',hub:'Cases',hubSub:'Weekly challenges and exclusive skins',free:'Earn by playing · no paid keys',local:'Test system · saved on this guest device. Only completed free games against bots count from this update.',locked:'Rewards require the server integration. Preview is available.',classic:'10 games per UTC week',royal:'5 wins per UTC week',legendary:'Every 25 wins',joker:'Every 50 wins',available:'Ready to open',collected:'Opened this week',complete:'Collection complete',progress:'Progress',back:'Back',open:'Open case',demo:'Preview opening',demoNote:'Preview only · no reward granted',possible:'Possible items and odds',odds:'Each unowned item in this case has an equal chance. Owned items cannot drop.',owned:'Owned',exclusive:'Case exclusive',ready:'New item!',demoReady:'Opening preview',added:'Added to inventory',notAdded:'Preview only – inventory unchanged',inventory:'Go to inventory',again:'Back to cases',opening:'Opening case…',skip:'Skip animation',error:'Could not open. Check progress and local storage.',cards:'Card skin',tables:'Table skin',frames:'Frame',sound:'Sound',close:'Close'},
    ru:{title:'Кейсы KARMA',sub:'Открой уникальные коллекционные предметы.',hub:'Кейсы',hubSub:'Еженедельные задания и уникальные скины',free:'За игру · без платных ключей',local:'Тестовая система · на устройстве гостя. Учитываются завершённые бесплатные игры против ботов с этого обновления.',locked:'Для наград нужна серверная интеграция. Доступна демонстрация.',classic:'10 игр за неделю UTC',royal:'5 побед за неделю UTC',legendary:'Каждые 25 побед',joker:'Каждые 50 побед',available:'Можно открыть',collected:'Открыт на этой неделе',complete:'Коллекция собрана',progress:'Прогресс',back:'Назад',open:'Открыть кейс',demo:'Демо открытия',demoNote:'Демонстрация · без награды',possible:'Предметы и вероятности',odds:'Все ещё не полученные предметы имеют равные шансы. Повторы исключены.',owned:'Есть',exclusive:'Только из кейсов',ready:'Новый предмет!',demoReady:'Демонстрация открытия',added:'Добавлено в инвентарь',notAdded:'Демонстрация – инвентарь не изменился',inventory:'В инвентарь',again:'К списку кейсов',opening:'Открываем кейс…',skip:'Пропустить анимацию',error:'Не удалось открыть. Проверь прогресс и хранилище.',cards:'Скин карт',tables:'Скин стола',frames:'Рамка',sound:'Звук',close:'Закрыть'}
  };
  const t=()=>copy[window.KarmaI18n?.language||document.documentElement.lang]||copy.lt;
  const progressNote=l=>window.KarmaAccounts?.active()?({lt:'Paskyros progresą ir atlygį saugo serveris. Įskaitomos tik užbaigtos nemokamos klasikinės partijos prieš botus nuo šio atnaujinimo.',en:'Account progress and rewards are saved on the server. Only completed free classic games against bots count from this update.',ru:'Прогресс и награды аккаунта сохраняются на сервере. Учитываются завершённые бесплатные классические игры против ботов с этого обновления.'}[window.KarmaI18n?.language||document.documentElement.lang]||l.local):l.local;
  const art=(id,state='closed')=>`./assets/cases/${id}-${state}.webp`;
  const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const cases=()=>game()?.getCases?.()||[];
  const typeName=r=>t()[r.type==='back'?'cards':r.type==='table'?'tables':'frames'];
  const preview=r=>r.type==='back'?`<div class="profilePreviewBack ${esc(r.value)} kcRewardBack"></div>`:r.type==='table'?`<div class="profilePreviewTable ${esc(r.value)} kcRewardTable"></div>`:`<div class="collectionFrame ${esc(r.value)}">♠</div>`;
  const rarityColor=r=>({Common:'#b1c1cf',Rare:'#70c7ff',Epic:'#c68aff',Legendary:'#ffca69',Mythic:'#ff6f66'}[r]||'#e3c48c');
  const demoBags=new Map(), demoLast=new Map();
  function pickDemo(c){
    const pool=c.items; if(!pool.length)return null;
    let bag=demoBags.get(c.id)||[];
    if(!bag.length){bag=pool.slice();for(let i=bag.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[bag[i],bag[j]]=[bag[j],bag[i]];}
      if(bag.length>1&&bag[bag.length-1].id===demoLast.get(c.id)){[bag[0],bag[bag.length-1]]=[bag[bag.length-1],bag[0]];}}
    const item=bag.pop();demoBags.set(c.id,bag);demoLast.set(c.id,item.id);return item;
  }
  let selected='', phase='list', result=null, demo=false, token=0, timer=0, audio=null, motionFrame=0;
  const sound=()=>window.KarmaExperience?.get()?.sound!==false;
  const preloads=new Map();
  function loadArt(id,state){const key=id+'-'+state;if(preloads.has(key))return preloads.get(key);const img=new Image();const promise=new Promise(resolve=>{img.onload=()=>{if(img.decode)img.decode().then(()=>resolve(true),()=>resolve(img.naturalWidth>0));else resolve(true);};img.onerror=()=>{preloads.delete(key);resolve(false);};});promise.image=img;preloads.set(key,promise);img.src=art(id,state);return promise;}
  function preload(){for(const id of Object.keys(spec))loadArt(id,'closed');}
  function prepare(id){return loadArt(id,'motion');}
  if('requestIdleCallback' in window)requestIdleCallback(preload,{timeout:1600});else setTimeout(preload,750);
  function header(title,back=false,closable=true){return `<header class="kcCaseHeader">${closable?`<button type="button" class="kcCaseIcon karmaHeaderBack" data-case-action="${back?'list':'close'}" aria-label="${esc(t().back)}">‹</button>`:''}<div><small>KARMA · CASES</small><h2 id="kcCasesTitle">${esc(title)}</h2></div>${closable?`<button class="kcCaseIcon" data-case-action="close" aria-label="${esc(t().close)}">×</button>`:''}</header>`;}
  function progress(c){return `<div class="kcCaseProgress"><span>${esc(t().progress)}</span><b>${Math.min(c.progress,c.target)}/${c.target}</b><div><i style="width:${Math.min(100,c.progress/c.target*100)}%"></i></div></div>`;}
  let fromShop=false;
  function listMarkup(){
    const cs=cases(), l=t();
    return `<div class="kcCaseIntro"><span>✦</span><p>${esc(l.sub)}</p><small>${esc(l.free)}</small></div><div class="kcCaseGrid">${cs.map(c=>{const s=spec[c.id];return `<button type="button" class="kcCaseTile" data-case-select="${c.id}" style="--kc:${s.color}"><span class="kcCaseTier">${s.rarity}</span><div class="kcTileArt"><img src="${art(c.id)}" alt="" decoding="async">${twinkles(true)}</div><strong>${s.name}</strong><small>${esc(l[c.id])}</small>${progress(c)}<span class="kcCaseAvailability ${c.count&&c.enabled?'kcReady':''}">${esc(c.left===0?l.complete:c.claimed?l.collected:c.count&&c.enabled?`${l.available} · ${c.count}`:l.possible)} <b>›</b></span></button>`;}).join('')}</div><p class="kcCaseNote">${esc(cs[0]?.enabled?progressNote(l):l.locked)}</p>`;
  }
  function shopMarkup(){return `<div class="kcShopCases" data-no-i18n>${listMarkup()}</div>`;}
  function refreshShop(){const hub=document.querySelector('#modal.visible .kcShopCases');if(hub)hub.outerHTML=shopMarkup();}
  function list(){
    phase='list'; selected=''; result=null; d.classList.remove('kcCinematic');
    body.innerHTML=header(t().title)+listMarkup();
  }
  function detail(id){
    const c=cases().find(x=>x.id===id); if(!c||!spec[id])return list();
    selected=id; phase='detail'; result=null; prepare(id); d.classList.remove('kcCinematic'); const s=spec[id], l=t(), n=c.left;
    body.innerHTML=header(s.name,true)+`<div class="kcCaseDetail" style="--kc:${s.color}"><span class="kcCaseTier">${s.rarity}</span><div class="kcHeroChest"><div class="kcAura"></div><div class="kcFloorGlow"></div><img src="${art(id)}" alt="${esc(s.name)}">${twinkles()}${embers()}</div><div class="kcCaseDetailProgress"><strong>${esc(l[id])}</strong>${progress(c)}<small>${esc(c.left===0?l.complete:c.claimed?l.collected:`${l.available}: ${c.enabled?c.count:0}`)}</small></div><button class="kcGoldButton" data-case-action="open" ${c.enabled&&c.count?'':'disabled'}>${esc(l.open)}</button><button class="kcQuietButton" data-case-action="demo">▷ ${esc(l.demo)}</button><small class="kcCenterNote">${esc(l.demoNote)}</small><details class="kcOdds"><summary>${esc(l.possible)} <span>${c.items.length}</span></summary><p>${esc(l.odds)}</p><div class="kcOddsList">${c.items.map(r=>`<div class="kcOddsRow"><div class="kcOddsArt">${preview(r)}</div><div><b>${esc(r.title)}</b><small style="color:${rarityColor(r.rarity)}">${r.rarity} · ${esc(typeName(r))}${r.case?' · '+esc(l.exclusive):''}</small></div><strong>${r.owned?esc(l.owned):'1/'+n+' · '+(100/n).toLocaleString(window.KarmaI18n?.language==='lt'?'lt-LT':undefined,{maximumFractionDigits:2})+'%'}</strong></div>`).join('')}</div></details><p class="kcCaseNote">${esc(c.enabled?progressNote(l):l.locked)}</p></div>`;
  }
  function ensureAudio(){if(!sound())return; try{const A=window.AudioContext||window.webkitAudioContext;if(!A)return; audio ||= new A();audio.resume().catch(()=>{});}catch(_){} }
  function chime(kind){if(!sound()||!audio||audio.state!=='running'||document.hidden)return; const start=audio.currentTime, notes=kind==='open'?[261.63,392,523.25,783.99]:[130.81,164.81,196];
    for(let i=0;i<notes.length;i++){const o=audio.createOscillator(), gain=audio.createGain();o.type=kind==='open'?'sine':'triangle';o.frequency.value=notes[i];const a=start+i*(kind==='open'?.075:.10);gain.gain.setValueAtTime(.0001,a);gain.gain.exponentialRampToValueAtTime(kind==='open'?.055:.035,a+.025);gain.gain.exponentialRampToValueAtTime(.0001,a+.38);o.connect(gain);gain.connect(audio.destination);o.start(a);o.stop(a+.4);}}
  function openingAudio(){
    if(!sound()||!audio||audio.state!=='running'||document.hidden)return;
    const start=audio.currentTime;
    // Quiet mechanical pulses followed by a bright release; all cues are short.
    for(const [offset,hz,duration,volume] of [[.22,94,.12,.028],[.51,110,.12,.035],[.79,125,.1,.041],[1.05,146,.1,.045],[1.28,175,.11,.05],[1.65,330,.3,.04],[1.78,523,.38,.032],[1.92,784,.38,.025],[2.45,659,.25,.024],[3.05,880,.4,.023]]){
      const o=audio.createOscillator(),g=audio.createGain(),a=start+offset;
      o.type=offset<1.5?'triangle':'sine';o.frequency.setValueAtTime(hz,a);o.frequency.exponentialRampToValueAtTime(hz*(offset<1.5?.7:1.3),a+duration);
      g.gain.setValueAtTime(.0001,a);g.gain.exponentialRampToValueAtTime(volume,a+.018);g.gain.exponentialRampToValueAtTime(.0001,a+duration);o.connect(g);g.connect(audio.destination);o.start(a);o.stop(a+duration+.01);
      pendingSounds.push(o);o.onended=()=>{pendingSounds=pendingSounds.filter(x=>x!==o);};
    }
  }
  let pendingSounds=[];
  function stopOpeningAudio(){for(const o of pendingSounds){try{o.stop();}catch(_){}}pendingSounds=[];}
  function twinkles(small=false){
    const positions=[[18,28],[78,20],[88,48],[12,62],[29,14],[69,77],[83,73],[38,83],[8,43],[64,12],[92,34],[24,76],[49,22],[55,69]];
    return `<div class="kcTwinkles${small?' kcTwinklesSmall':''}" aria-hidden="true">${positions.slice(0,small?6:14).map(([x,y],i)=>`<i style="--x:${x}%;--y:${y}%;--s:${(small?5:7)+(i%3)*3}px;--d:${3.8+(i%5)*.49}s;--delay:-${(i*.73)%4}s;--drift:${i%2?7:-7}px"></i>`).join('')}</div>`;
  }
  function embers(){return `<div class="kcEmbers" aria-hidden="true">${Array.from({length:14},(_,i)=>`<i style="--x:${16+(i*29)%70}%;--y:${50+(i*13)%29}%;--delay:-${i*.31}s;--d:${4.1+(i%4)*.6}s;--drift:${(i%3-1)*23}px"></i>`).join('')}</div>`;}
  function sparks(){return Array.from({length:18},(_,i)=>`<i style="--a:${i*20}deg;--delay:${(i%6)*.04}s;--dist:${65+(i%5)*15}px"></i>`).join('');}
  const clamp=x=>Math.max(0,Math.min(1,x));
  const ease=x=>{x=clamp(x);return x*x*(3-2*x);};
  function stopMotion(){cancelAnimationFrame(motionFrame);motionFrame=0;}
  function reveal(){
    if(phase!=='opening'||!result)return; clearTimeout(timer);stopMotion();stopOpeningAudio();phase='result';
    const l=t(),shell=body.querySelector('.kc319Shell'),scene=shell.querySelector('.kc319Scene');
    const chest=scene.querySelector('.kc319Chest'),loot=scene.querySelector('.kc319Reward'),clip=scene.querySelector('.kc319RewardClip');
    chest.style.opacity='0';clip.style.clipPath='none';loot.style.top='37%';loot.style.transform='translate(-50%,-50%) scale(1)';loot.style.opacity='1';
    scene.style.setProperty('--charge','0');scene.style.setProperty('--release','0');scene.style.setProperty('--reward-glow','1');
    body.querySelector('#kcCasesTitle').textContent=demo?l.demoReady:l.ready;
    body.querySelector('.kcCaseHeader').insertAdjacentHTML('afterbegin',`<button type="button" class="kcCaseIcon karmaHeaderBack" data-case-action="list" aria-label="${esc(l.back)}">‹</button>`);
    body.querySelector('.kcCaseHeader').insertAdjacentHTML('beforeend',`<button class="kcCaseIcon" data-case-action="close" aria-label="${esc(l.close)}">×</button>`);
    shell.querySelector('.kc319Waiting').hidden=true;shell.querySelector('.kc319Result').hidden=false;chime('open');
  }
  function animateScene(id,seq,reduced){
    const scene=body.querySelector('.kc319Scene'),chest=scene.querySelector('.kc319Chest'),canvas=chest.querySelector('canvas'),ctx=canvas.getContext('2d');
    const atlas=preloads.get(id+'-motion').image,loot=scene.querySelector('.kc319Reward'),clip=scene.querySelector('.kc319RewardClip');
    const cw=atlas.naturalWidth/6,ch=atlas.naturalHeight/5;let last=-1,start=null;
    function draw(frame){if(frame===last||!ctx)return;last=frame;ctx.clearRect(0,0,320,346);ctx.drawImage(atlas,(frame%6)*cw,Math.floor(frame/6)*ch,cw,ch,0,0,320,346);}
    draw(0);if(reduced){reveal();return;}
    function tick(now){
      if(seq!==token||phase!=='opening'||!d.open)return;
      if(start===null){start=now;openingAudio();}
      const ms=now-start,charge=ease(ms/900),opening=ease((ms-880)/1000),rise=ease((ms-1560)/1120),settle=ease((ms-2540)/790),fade=ease((ms-2430)/850);
      const h=scene.clientHeight,mouth=chest.offsetTop+chest.offsetHeight*.427,lootH=loot.offsetHeight;
      draw(Math.min(29,Math.floor(opening*29)));
      const shake=ms<880?Math.sin(ms*.043)*3.3*charge*(1-ease((ms-700)/180)):0;
      chest.style.transform=`translate(${shake.toFixed(2)}px,${(fade*12).toFixed(2)}px) scale(${(1+charge*.025*(1-opening)-fade*.07).toFixed(4)})`;chest.style.opacity=String(1-fade);
      const endY=h*.37, liftY=Math.max(endY,mouth-lootH*.50), emerge=mouth+lootH*.46+(liftY-mouth-lootH*.46)*rise,y=emerge+(endY-emerge)*settle;
      clip.style.clipPath=settle>0?'none':`inset(0 0 ${Math.max(0,h-mouth)}px 0)`;
      loot.style.top=y+'px';loot.style.opacity=ms<1560?'0':'1';loot.style.transform=`translate(-50%,-50%) scale(${(.58+rise*.30+settle*.12).toFixed(4)})`;
      scene.style.setProperty('--charge',String(charge*(1-opening)));scene.style.setProperty('--release',String(Math.sin(Math.PI*clamp((ms-1050)/1450))*.78));scene.style.setProperty('--reward-glow',String(rise));
      if(ms>=3450){reveal();return;}motionFrame=requestAnimationFrame(tick);
    }
    motionFrame=requestAnimationFrame(tick);
  }
  async function opening(isDemo){
    if(phase!=='detail'||!selected)return;const id=selected,c=cases().find(x=>x.id===id);if(!c)return;ensureAudio();
    phase='loading'; const loadingToken=++token; const buttons=body.querySelectorAll('[data-case-action=open],[data-case-action=demo]'); buttons.forEach(b=>b.disabled=true);
    const ready=await prepare(id); if(!d.open||phase!=='loading'||token!==loadingToken||selected!==id)return;
    if(!ready){detail(id);body.insertAdjacentHTML('beforeend',`<p class="kcCaseError" role="alert">${esc(t().error)}</p>`);return;}
    // Demo cycles through a shuffled bag of eligible catalogue items; it never grants rewards.
    const reward=isDemo?pickDemo(c):await game()?.openEarnedCase(id);
    if(!d.open||phase!=='loading'||token!==loadingToken||selected!==id)return;
    if(!reward){detail(id);body.insertAdjacentHTML('beforeend',`<p class="kcCaseError" role="alert">${esc(t().error)}</p>`);return;}
    demo=isDemo;result=reward;phase='opening';const seq=++token,s=spec[id],l=t();d.classList.add('kcCinematic');
    const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
    body.innerHTML=header(s.name,false,false)+`<div class="kc319Shell" style="--kc:${s.color};--loot:${rarityColor(reward.rarity)}"><div class="kc319Scene" aria-hidden="true"><div class="kc319Atmosphere"></div><div class="kc319Light"></div><div class="kc319Ground"></div><div class="kc319Chest"><canvas width="320" height="346"></canvas></div><div class="kc319RewardClip"><div class="kc319Reward">${preview(reward)}</div></div>${twinkles()}${embers()}<div class="kc319Burst">${sparks()}</div></div><div class="kc319Footer"><div class="kc319Waiting"><div class="kcOpeningText" aria-live="polite">${esc(l.opening)}</div>${isDemo?`<small class="kcCenterNote">${esc(l.demoNote)}</small>`:''}<button class="kcQuietButton" data-case-action="skip">${esc(l.skip)}</button></div><div class="kc319Result" hidden><span class="kcCaseTier" style="--kc:${rarityColor(reward.rarity)}">${esc(reward.rarity)}</span><h3>${esc(reward.title)}</h3><p>${esc(typeName(reward))}${reward.case?' · '+esc(l.exclusive):''}</p><div class="kcRewardConfirm ${isDemo?'kcDemoConfirm':''}">${isDemo?'ⓘ':'✓'} ${esc(isDemo?l.notAdded:l.added)}</div>${isDemo?'':`<button class="kcGoldButton" data-case-action="inventory">${esc(l.inventory)}</button>`}<button class="kcQuietButton" data-case-action="list">${esc(l.again)}</button></div></div></div>`;
    chime('charge');animateScene(id,seq,reduced);

  }
  function open(){if(d.open)return;fromShop=false;preload();list();d.showModal();}
  function openFromShop(id){if(d.open)return;fromShop=true;preload();detail(id);d.showModal();}
  function close(){if(phase==='opening'){reveal();return;}d.close();}
  d.addEventListener('cancel',e=>{if(phase==='opening'){e.preventDefault();reveal();}});
  d.addEventListener('close',()=>{clearTimeout(timer);stopMotion();stopOpeningAudio();++token;phase='list';result=null;d.classList.remove('kcCinematic');if(fromShop)refreshShop();fromShop=false;});
  body.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.caseSelect){detail(b.dataset.caseSelect);return;}switch(b.dataset.caseAction){case 'list':if(phase!=='opening'){if(fromShop)close();else list();}break;case 'close':close();break;case 'open':opening(false);break;case 'demo':opening(true);break;case 'skip':reveal();break;case 'inventory':d.close();game()?.openProfile('inventory');break;}});
  document.addEventListener('click',e=>{const tile=e.target.closest('.kcShopCases [data-case-select]');if(tile){openFromShop(tile.dataset.caseSelect);return;}if(e.target.closest('[data-case-launch]'))open();});
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&phase==='opening')reveal();});
  window.addEventListener('karma-language-changed',()=>{refreshShop();if(d.open){if(phase==='list')list();else if(phase==='detail')detail(selected);}});
  window.KarmaCases={open,shopMarkup,hubMarkup:()=>`<button type="button" class="krLaunch kcHubLaunch" data-case-launch data-no-i18n><img src="${art('royal')}" alt=""><span><strong>${esc(t().hub)}</strong><small>${esc(t().hubSub)}</small></span><b>›</b></button>`};
})();
