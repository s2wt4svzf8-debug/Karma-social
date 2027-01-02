;(()=>{
  const routes=new Set(['about','rules','strategy','modes','ranked-guide','collection-guide','rewards-guide','terms','support','privacy','privacy-settings']);
  const $=id=>document.getElementById(id);
  document.addEventListener('click',e=>{
    const a=e.target.closest?.('a[href]');
    if(!a || e.defaultPrevented || e.button!==0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey)return;
    const url=new URL(a.href,location.href);
    if(url.origin!==location.origin || !routes.has(url.pathname.slice(1)))return;
    if(a.id==='kdRankGuide' && window.TrojkeOnline?.searching?.()){
      e.preventDefault();
      window.TrojkeOnline.notify(window.KarmaJourney.tr('Pirmiausia sustabdyk paiešką.','Stop matchmaking first.','Сначала останови поиск.'));
      return;
    }
    const dialog=a.closest('dialog');
    const page=dialog?.id==='karmaAccountDialog'?'admin':a.closest('#kmAccess,#kmBusiness')?'admin':
      dialog?.id==='kcCasesDialog'?'cases':dialog?.id==='karmaRewardsDialog'?'rewards':
      a.closest('#onlineHub')?'ranked':a.closest('.karmaInformationSettings')?'settings':
      $('kjTrain')?'rules':'menu';
    const mark={page,path:url.pathname,lang:window.KarmaI18n?.language||'lt',
      tab:[...document.querySelectorAll('#kmNav button')].findIndex(x=>x.getAttribute('aria-pressed')==='true'),
      ads:$('krAdsTab')?.getAttribute('aria-pressed')==='true',scroll:$('modalBody')?.scrollTop||0};
    try{
      history.replaceState({...history.state,karmaGuide:mark},'');
      sessionStorage.setItem('karma.guide.lang',mark.lang);
    }catch{}
    // Navigate to the original first-party page so consent, Premium and ad delivery remain server-controlled.
    e.preventDefault();
    location.assign(url.href);
  },true);
  function restore(){
    const saved=history.state?.karmaGuide;
    const preview=location.hash==='#owner-ads';
    if(!saved&&!preview)return;
    const state={...history.state};delete state.karmaGuide;
    history.replaceState(state,'',preview?location.pathname+location.search:location.href);
    if(window.TrojkeOnline?.restoring?.() || window.TrojkeOnline?.getRoom() ||
       !$('menu')?.classList.contains('on'))return;
    const mark=saved||{page:'admin',tab:2};
    switch(mark.page){
      case 'settings':$('settings').click();break;
      case 'rules':$('menuRules').click();break;
      case 'cases':window.KarmaCases.open();break;
      case 'rewards':window.KarmaRewards.open(mark.ads?'ads':'daily');break;
      case 'ranked':window.TrojkeOnline.openRanked();break;
      case 'admin':
        if(!window.KarmaAccounts.isAdmin())return;
        window.KarmaAccounts.open();
        if($('kaAdminPanel')?.hidden)$('kaAdmin')?.click();
        $('kmNav')?.children[mark.tab]?.click();
        break;
      default:return;
    }
    requestAnimationFrame(()=>{
      if($('modalBody'))$('modalBody').scrollTop=mark.scroll||0;
      const link=[...document.querySelectorAll('dialog[open] a[href],#modal.visible a[href],#onlineHub.on a[href]')]
        .find(a=>a.pathname===mark.path && a.getClientRects().length);
      link?.focus({preventScroll:true});
      if(link && mark.page!=='settings')link.scrollIntoView({block:'nearest'});
    });
  }
  window.addEventListener('pageshow',event=>{
    if(event.persisted){
      if(history.state?.karmaGuide){
        const state={...history.state};delete state.karmaGuide;
        history.replaceState(state,'');
      }
      return;
    }
    if(!window.KarmaAccounts?.hosted || window.KarmaAccounts.ready())restore();
    else window.addEventListener('karma-account-ready',restore,{once:true});
  });
})();
