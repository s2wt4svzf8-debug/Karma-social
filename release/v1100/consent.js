(function(){
  'use strict';
  let sent=false;
  const slot=document.querySelector('.karma-promo');
  const api=window.googlefc=window.googlefc||{};
  api.callbackQueue=api.callbackQueue||[];
  function requestOnce(){
    if(sent||!slot.isConnected||window.top!==window.self)return;
    sent=true;
    slot.hidden=false;
    (window.adsbygoogle=window.adsbygoogle||[]).push({});
  }
  function handle(data,ok){
    if(!ok||!data||data.cmpStatus!=='loaded')return;
    if(data.gdprApplies===false){requestOnce();return;}
    if(data.gdprApplies!==true||!['tcloaded','useractioncomplete'].includes(data.eventStatus))return;
    const change=document.getElementById('karmaPrivacy');
    if(typeof api.showRevocationMessage==='function'){
      change.hidden=false;
      change.onclick=()=>api.showRevocationMessage();
    }
    if(data.tcString && data.purpose?.consents?.[1]===true && data.vendor?.consents?.[755]===true)requestOnce();
  }
  api.callbackQueue.push({CONSENT_API_READY:()=>{
    if(typeof window.__tcfapi==='function')window.__tcfapi('addEventListener',2,handle);
  }});
})();
