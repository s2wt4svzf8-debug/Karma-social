(function(){
  if(location.hash!=='#ad-status')return;
  const box=document.createElement('div');
  box.className='karma-status';
  box.setAttribute('role','status');
  document.querySelector('.langlinks').after(box);
  const slot=document.querySelector('.karma-promo ins');
  const wrapper=slot?.closest('aside');
  const states={
    filled:'„Google“ pateikė reklamą.',
    unfilled:'„Google“ šį kartą reklamos nepateikė.',
    'unfill-optimized':'Reklamos vietą optimizuoja „Google“.'
  };
  function message(){
    if(!slot || !wrapper)return 'Šiame puslapio variante reklamos išjungtos.';
    if(states[slot.dataset.adStatus])return states[slot.dataset.adStatus];
    if(document.documentElement.dataset.adLibrary==='failed')return 'Nepavyko įkelti „Google“ reklamos kodo.';
    switch(wrapper.dataset.requestState){
      case 'denied':return 'Sutikimo nėra. Reklama neužklausta.';
      case 'failed':return 'Reklamos užklausos pateikti nepavyko.';
      case 'sent':return 'Užklausa pateikta. Laukiama reklamos būsenos.';
      default:return 'Laukiama sutikimo sistemos atsakymo.';
    }
  }
  function paint(){box.textContent='AdSense · '+message();}
  paint();
  if(!wrapper)return;
  const changes=new MutationObserver(paint);
  changes.observe(slot,{attributes:true,attributeFilter:['data-ad-status']});
  changes.observe(wrapper,{attributes:true,attributeFilter:['data-request-state']});
  changes.observe(document.documentElement,{attributes:true,attributeFilter:['data-ad-library']});
})();
