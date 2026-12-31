(function(){
  'use strict';
  const slot=document.querySelector('.karma-promo'),change=document.getElementById('karmaPrivacy');
  if(!slot || window.top!==window.self)return;
  const api=window.googlefc=window.googlefc||{};
  api.callbackQueue=api.callbackQueue||[];
  let sent=false,allowed=false,subscribed=false,observer;
  function requestOnce(){
    if(!allowed||sent||!slot.isConnected||document.hidden||document.documentElement?.dataset.adLibrary==='failed')return;
    if(slot.parentElement && !slot.parentElement.clientWidth){
      if(!observer && window.ResizeObserver){
        observer=new window.ResizeObserver(requestOnce);
        observer.observe(slot.parentElement);
      }
      return;
    }
    observer?.disconnect();
    slot.hidden=false;
    sent=true;
    try{(window.adsbygoogle=window.adsbygoogle||[]).push({});}
    catch{slot.hidden=true;}
  }
  function handle(data,ok){
    if(!ok||!data||data.cmpStatus!=='loaded')return;
    if(data.gdprApplies===true && change && typeof api.showRevocationMessage==='function'){
      change.hidden=false;
      change.onclick=()=>api.showRevocationMessage();
    }
    if(data.gdprApplies===true&&!['tcloaded','useractioncomplete'].includes(data.eventStatus))return;
    allowed=data.gdprApplies===false || (data.gdprApplies===true && !!data.tcString &&
      data.purpose?.consents?.[1]===true && data.vendor?.consents?.[755]===true);
    if(allowed)requestOnce();
  }
  function listen(){
    if(subscribed||typeof window.__tcfapi!=='function')return;
    subscribed=true;
    try{window.__tcfapi('addEventListener',2,handle);}
    catch{subscribed=false;}
  }
  api.callbackQueue.push({CONSENT_API_READY:listen});
  api.callbackQueue.push({CONSENT_DATA_READY:listen});
  listen();
  document.addEventListener?.('visibilitychange',()=>{listen();requestOnce();});
  window.addEventListener?.('load',listen,{once:true});
  window.addEventListener?.('pageshow',listen);
})();
