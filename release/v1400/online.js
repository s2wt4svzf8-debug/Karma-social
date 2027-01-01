  // Only on a new document. Routine account refreshes must not steal a seat
  // back from another tab or reverse an intentional exit.
  let bootChecked=false;
  function autoReturn(hint){
    if (!hint || !/^[A-Z2-9]{6}$/.test(hint.code) || room || reconnectJob ||
        menuExit || preview || $('game').classList.contains('on')) return false;
    const saved=savedSession();
    const own=window.KarmaAccounts?.active();
    if(!own && (!saved?.token || saved.code!==hint.code || saved.account))return false;
    endSoloStart();
    queued=false;
    const target={code:hint.code,matchId:hint.matchId,token:own?null:saved.token};
    reconnectJob={session:target,attempts:0,limit:16,until:Date.now()+85000,automatic:true};
    toast(({lt:'Grįžtama į partiją…',en:'Resuming game…',ru:'Возвращение в игру…'})[document.documentElement.lang]||'Resuming game…');
    reconnectTry(true);
    return true;
  }
  function resumeAtBoot(activeRoom){
    if(bootChecked)return;
    bootChecked=true;
    if(menuExit || room || reconnectJob || queued || soloStarting || awaitingState)return;
    if(window.KarmaAccounts?.active()){
      if(!activeRoom && savedSession())cleanSession();
      if(activeRoom)autoReturn(activeRoom);
      return;
    }
    const saved=savedSession();
    if(saved?.account)cleanSession();
    else if(saved?.token && autoReturn(saved))return;
    if(!room && !sock && $('menu').classList.contains('on'))window.TrojkeDemo?.restorePractice?.();
  }
  window.addEventListener('karma-account-ready',e=>resumeAtBoot(e.detail?.activeRoom),{once:true});
  window.addEventListener('load',()=>{
    if(!window.KarmaAccounts?.hosted)resumeAtBoot(null);
  },{once:true});
