  // Only started from the authorized owner panel. Samples stay in this tab.
  let monitor=null;
  function locationName(){
    const dialogs=document.querySelectorAll('dialog[open]');
    const dialog=dialogs[dialogs.length-1];
    if(dialog)return ({karmaAccountDialog:'Paskyra',karmaRewardsDialog:'Atlygiai',kcCasesDialog:'Skrynios',
      karmaSocialDialog:'Draugai',kpDialog:'Pass',knDialog:'Pranešimai',kcDialog:'Reitingas',
      kxDialog:'Mokymas',onlineQuitDialog:'Išėjimas',skinPreviewDialog:'Kolekcija'})[dialog.id]||'Langas';
    if($('modal')?.classList.contains('visible')){
      const modal=$('modal');
      for(const [key,name] of [['#quickFree','Pasirinkimas'],['#playersN','Nustatymai'],['#profileAvatarPicker','Profilis'],['#kjTrain','Taisyklės'],['#shopTabs','Parduotuvė']])
        if(modal.querySelector(key))return name;
      return 'Meniu langas';
    }
    if($('game')?.classList.contains('on'))return 'Botai';
    if($('onlineGame')?.classList.contains('on'))return window.TrojkeOnline?.getRoom()?.rules?.solo?'Botai':'Online';
    return $('onlineHub')?.classList.contains('on')?'Kambarys':'Meniu';
  }
  function stopMonitor(){
    const m=monitor;
    if(!m)return;
    monitor=null;
    cancelAnimationFrame(m.frame);
    clearInterval(m.sync);
    m.abort.abort();
    m.bar.remove();
    if($('kdToggle')){$('kdToggle').textContent='Įjungti matuoklį';$('kdToggle').setAttribute('aria-pressed','false');}
  }
  function startMonitor(){
    if(monitor||!api()?.isAdmin()||!api().get()?.id)return;
    const bar=el('div'),label=el('div'),dismiss=button('×',stopMonitor,'kdExit');
    const m=monitor={bar,abort:new AbortController(),uid:api().get().id,frame:0,errors:0,slow:0,peak:0,log:[],ping:null};
    const signal=m.abort.signal;
    bar.id='kdHud';bar.dataset.noI18n='';bar.setAttribute('popover','manual');
    dismiss.setAttribute('aria-label','Išjungti diagnostiką');
    const head=el('b','Matuojama…'),line=el('span','Tempk, kad perkeltum');
    label.append(head,line);bar.append(label,dismiss);document.body.append(bar);
    if(bar.showPopover)bar.showPopover();else bar.removeAttribute('popover');
    const move=(x,y)=>{
      bar.style.left=Math.max(2,Math.min(innerWidth-bar.offsetWidth-2,x))+'px';
      bar.style.top=Math.max(2,Math.min(innerHeight-bar.offsetHeight-2,y))+'px';
    };
    let drag;
    label.onpointerdown=e=>{
      if(!e.isPrimary)return;
      const r=bar.getBoundingClientRect();drag={x:e.clientX-r.left,y:e.clientY-r.top};
      label.setPointerCapture(e.pointerId);
    };
    label.onpointermove=e=>{if(drag&&e.isPrimary)move(e.clientX-drag.x,e.clientY-drag.y);};
    label.onlostpointercapture=()=>{drag=null;};
    window.addEventListener('resize',()=>move(bar.offsetLeft,bar.offsetTop),{signal});
    const note=(type)=>{
      m.log.unshift([new Date().toLocaleTimeString('lt-LT'),locationName(),type]);
      m.log.length=Math.min(12,m.log.length);
    };
    window.addEventListener('error',e=>{m.errors++;note(e.target===window?'Scenarijaus klaida':'Nepavyko įkelti ištekliaus');},{capture:true,signal});
    window.addEventListener('unhandledrejection',()=>{m.errors++;note('Neapdorota klaida');},{signal});
    window.addEventListener('offline',()=>{m.ping=null;note('Nėra interneto');},{signal});
    window.addEventListener('online',()=>note('Ryšys atkurtas'),{signal});
    let last=0,start=0,frames=0,previous='',slowAt=0;
    m.screens=new Map();
    function frame(t){
      if(monitor!==m)return;
      if(!api()?.isAdmin()||api().get()?.id!==m.uid)return stopMonitor();
      if(last){
        const dt=t-last;
        frames++;
        m.peak=Math.max(m.peak,dt);
        if(dt>=50){m.slow++;if(t-slowAt>1200){note('Kadras '+Math.round(dt)+' ms');slowAt=t;}}
      }else start=t;
      last=t;
      if(t-start>=500){
        const room=window.TrojkeOnline?.getRoom(),ws=window.TrojkeOnline?.getSocket();
        const online=room?.phase==='playing',local=$('game')?.classList.contains('on');
        const game=local?window.TrojkeDemo?.getState():room;
        const ms=online?window.TrojkeOnline.getClockMs():local?window.TrojkeDemo?.getTurnClock()?.remainingMs:null;
        const scene=locationName(),conn=ws?.readyState===1?'WS ✓':room?'WS …':'';
        const clock=ms==null?'':' · '+(ms/1000).toFixed(1)+' s';
        const moveNo=game?.moves==null?'':' #'+(game.moves+1);
        m.fps=Math.round(frames*1000/(t-start));start=t;frames=0;
        const sample=m.screens.get(scene)||{windows:0,total:0,min:m.fps};
        sample.windows++;sample.total+=m.fps;sample.min=Math.min(sample.min,m.fps);
        m.screens.set(scene,sample);
        head.textContent=m.fps+' FPS · '+(m.ping==null?'–':m.ping)+' ms '+conn;
        line.textContent=scene+moveNo+clock+' · ⚠ '+m.errors;
        if(conn!==previous){if(conn||previous)note(conn||'Stalas uždarytas');previous=conn;}
        const open=$('kdLive');
        if(open)open.textContent=m.fps+' FPS · ≥50 ms: '+m.slow+' · maks. '+Math.round(m.peak)+' ms · klaidų '+m.errors;
      }
      m.frame=requestAnimationFrame(frame);
    }
    const check=async()=>{
      if(document.hidden||signal.aborted||m.pending)return;
      m.pending=true;
      const start=performance.now(),ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),5000);
      const cancel=()=>ctrl.abort();signal.addEventListener('abort',cancel,{once:true});
      try{
        const r=await fetch('/api/owner-diagnostics',{signal:ctrl.signal,cache:'no-store'});
        if(r.status===401||r.status===403){if(monitor===m)stopMonitor();return;}
        if(!r.ok)throw Error();
        await r.json();m.ping=Math.round(performance.now()-start);
      }catch{m.ping=null;if(!signal.aborted)note('Serveris neatsakė');}
      finally{clearTimeout(timer);signal.removeEventListener('abort',cancel);m.pending=false;}
    };
    document.addEventListener('visibilitychange',()=>{
      last=frames=0;cancelAnimationFrame(m.frame);
      if(!document.hidden){check();m.frame=requestAnimationFrame(frame);}
    },{signal});
    m.frame=requestAnimationFrame(frame);check();m.sync=setInterval(check,15000);
  }
  async function diagnostics(host,n){
    const who=api()?.get()?.id;
    const card=section(host,'Debug · KARMA '+window.KARMA_BUILD_VERSION);
    const live=el('small','Tik šiame įrenginyje. Matavimą gali išjungti paspaudęs ×.');
    live.id='kdLive';
    const toggle=button('',()=>{monitor?stopMonitor():startMonitor();paintToggle();},'kaBtn primary');
    toggle.id='kdToggle';
    function paintToggle(){
      toggle.textContent=monitor?'Išjungti matuoklį':'Įjungti matuoklį';
      toggle.setAttribute('aria-pressed',String(!!monitor));
      if(!monitor)live.textContent='Matuoklis išjungtas. Matavimai saugomi tik iki išjungimo.';
    }
    paintToggle();card.append(toggle,live,el('small','Tempk rodmenis į patogią vietą. Rodomas kadrų dažnis ir HTTP užklausos trukmė. Ryšys tikrinamas kas 15 s.'));
    const refresh=button('Atnaujinti duomenis',()=>show(6));card.append(refresh);
    if(monitor){
      if(monitor.screens.size){
        const report=section(host,'FPS pagal langą');
        for(const [name,v] of monitor.screens)
          entry(report,name,'Vidurkis '+Math.round(v.total/v.windows)+' FPS · mažiausiai '+v.min+' FPS');
      }
      const history=section(host,'Šios sesijos įvykiai');
      if(!monitor.log.length)history.append(el('small','Klaidų ar sulėtėjimų dar neužfiksuota.'));
      for(const [at,where,what] of monitor.log)entry(history,what,at+' · '+where);
    }
    const status=el('small','Tikrinamas serveris…','kmInfo');host.append(status);
    const t=performance.now();
    try{
      const response=await fetch('/api/owner-diagnostics',{cache:'no-store',signal:AbortSignal.timeout(8000)});
      if(!response.ok)throw Error('Patikrink ryšį ir administratoriaus teises.');
      const data=await response.json();
      if(epoch!==n||!host.isConnected||!api().isAdmin()||api().get()?.id!==who)return;
      status.textContent='Serveris '+data.version+' · '+Math.round(performance.now()-t)+' ms · '+(data.version===window.KARMA_BUILD_VERSION?'Versijos sutampa':'Atnaujink puslapį');
      const grid=el('div',null,'kmGrid');
      grid.append(metric('Partijos',data.playing),metric('Laukia „Ranked“',data.queue),metric('Botų stalai',data.solo),metric('Online stalai',data.playing-data.solo));host.append(grid);
      const ads=section(host,'Reklamų patikra');
      entry(ads,'Atlygis už peržiūrą',data.rewards==='house'?'Juokingoji šaika':data.rewards==='premium'?'Premium · atlygis be reklamos':data.rewards==='off'?'Išjungta':'Testavimas');
      ads.append(el('small','Tikrinami serverio nustatymai ir reklamos kodas. Parodymas priklauso nuo sutikimo, reklamos pasiūlos ir naršyklės.'));
      for(const [key,value] of Object.entries(data.slots)){
        const row=el('div',null,'koRow');
        row.append(el('span',pages[key]),el('b',({'off':'Išjungta','premium':'Premium','ok':'Paruošta','missing':'Trūksta kodo','host':'Testo aplinka'})[value]));
        ads.append(row);
      }
      const quality=section(host,'Serverio įvykiai · ši minutė');
      const kinds={script:'Scenarijai',promise:'Užklausos',asset:'Ištekliai',reconnect:'Ryšio atkūrimai',move_wait:'Laukiama ėjimo',slow_reply:'Lėti atsakymai',slow_frame:'Lėti kadrai',slow_drag:'Kortų tempimas',loop:'Serverio delsa'};
      const rows=Object.entries(data.quality);
      if(!rows.length)quality.append(el('small','Pranešimų negauta.'));
      for(const [kind,count] of rows)entry(quality,kinds[kind]||kind,String(count));
    }catch(e){if(epoch===n)status.textContent=problem(e);}
  }
