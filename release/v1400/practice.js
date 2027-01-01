  // Only for the offline guest engine. Wallet, profile and account data are never restored here.
  const practiceKey='karma.guest.round.1';
  let practiceId=null, lastCheckpoint=-1;
  function forgetPractice(){
    try{
      if(practiceId && JSON.parse(localStorage.getItem(practiceKey)||'null')?.id===practiceId)
        localStorage.removeItem(practiceKey);
    }catch{}
    practiceId=null;
    lastCheckpoint=-1;
  }
  function checkpoint(force=false){
    if(!practiceId || !g || g.ended || pendingSpecial || privateReveal || motionBusy ||
       !el('game').classList.contains('on') || window.KarmaAccounts?.active() ||
       (!force && lastCheckpoint===g.moves))return;
    try{
      const remaining=turnClockState ? Math.max(0,turnClockState.deadline-performance.now()) : null;
      localStorage.setItem(practiceKey,JSON.stringify({id:practiceId,game:g,config:gameConfig,
        refill:opts.refill,equal:opts.allowEqual,remaining}));
      lastCheckpoint=g.moves;
    }catch{}
  }
  function restorePractice(){
    if(g || window.KarmaAccounts?.active() || window.TrojkeOnline?.getRoom())return false;
    let data;
    try{
      const raw=localStorage.getItem(practiceKey);
      if(!raw)return false;
      if(raw.length>64000 || /[<>]/.test(raw))throw Error();
      data=JSON.parse(raw);
      const {game:x,config:c}=data;
      if(!data.id || x.ended || x.paid || x.profileRecorded || ![2,3,4].includes(c.players) ||
         x.players.length!==c.players || !Number.isInteger(x.turn) || !x.players[x.turn] ||
         !Number.isSafeInteger(x.moves) || x.moves<0 || !Array.isArray(x.finishOrder) ||
         ![1,-1].includes(x.direction) || !x.profileRound || !Array.isArray(x.chaosUsed) ||
         ![null,'classic','duo','express','chaos','adventure','knockout','showdown'].includes(c.variant) ||
         !['free','stake'].includes(c.mode) || !Array.isArray(c.chaos) ||
         !Number.isSafeInteger(c.stake) || c.stake<0 || (c.mode==='free' && c.stake!==0))throw Error();
      if(['showdown','knockout'].includes(c.variant) &&
          playerProfile.series?.[c.variant]?.rounds?.length!==c.seriesRound)throw Error();
      const cards=[...x.deck,...x.burned,...x.pile];
      for(const p of x.players){
        if(!Array.isArray(p.hand)||p.up.length!==3||p.down.length!==3||p.hand.some(v=>!v))throw Error();
        cards.push(...p.hand,...p.up.filter(Boolean),...p.down.filter(Boolean),...(p.mystery||[]));
      }
      if(cards.length!==52 || new Set(cards.map(v=>v.id)).size!==52 ||
         cards.some(v=>!ranks.includes(v.r)||!suits.includes(v.s)||v.id!==v.r+v.s))throw Error();
    }catch{
      try{localStorage.removeItem(practiceKey)}catch{}
      return false;
    }
    gameEpoch++;
    practiceId=data.id;
    gameConfig=data.config;
    g=data.game;
    opts.refill=data.refill===true;
    opts.allowEqual=data.equal===true;
    sel=[];
    powerCoins=wallet.credits;
    if(Number.isFinite(data.remaining)){
      powerRemainingKey=turnKey();
      powerRemainingMs=Math.max(0,Math.min(data.remaining,isChaos('blitz')?5000:TURN_MS));
    }
    el('game').dataset.variant=gameConfig.layout||'';
    el('game').dataset.mode=gameConfig.variant||'';
    el('menu').classList.remove('on');
    el('game').classList.add('on');
    closeModal();
    render();
    if(!finishCheck() && g.turn!==0)ai();
    return true;
  }
  window.addEventListener('pagehide',()=>checkpoint(true));
  document.addEventListener('visibilitychange',()=>{if(document.hidden)checkpoint(true)});
  window.addEventListener('storage',e=>{
    if(e.key!==practiceKey || !practiceId || !g || g.ended)return;
    // A different page has progressed or ended this round. Never settle it twice.
    practiceId=null;
    g.ended=true;
    menu(true);
  });
