const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
for(const name of ['about','rules','modes','strategy','collection-guide','ranked-guide','rewards-guide']){
 const html=fs.readFileSync('public/info-'+name+'-display.html','utf8');
 const gate=html.split('<aside hidden')[1].split('<script>')[1].split('</script>')[0];
 for(const when of ['immediate','api','data','load','no-signal','framed','non-eu','hidden']){
  let listen,calls=0,revoked=0;
  const events={},slot={hidden:true,isConnected:true},change={hidden:true};
  const document={hidden:when==='hidden',querySelector:()=>slot,getElementById:()=>change,addEventListener:(k,fn)=>events[k]=fn};
  const window={addEventListener:(k,fn)=>events[k]=fn};
  window.self=window;window.top=when==='framed'?{}:window;
  const tcf=(op,v,fn)=>{calls++;assert.equal(op,'addEventListener');listen=fn};
  if(when==='immediate')window.__tcfapi=tcf;
  vm.runInNewContext(gate,{window,document});
  assert.equal(window.adsbygoogle,undefined);
  if(['no-signal','framed'].includes(when))continue;
  window.__tcfapi=tcf;
  window.googlefc.showRevocationMessage=()=>revoked++;
  const q=window.googlefc.callbackQueue;
  if(when==='data')q[1].CONSENT_DATA_READY();
  else if(when==='load')events.load();
  else q[0].CONSENT_API_READY();
  events.pageshow();q[1].CONSENT_DATA_READY();
  assert.equal(calls,1);
  const tc={cmpStatus:'loaded',eventStatus:'tcloaded',gdprApplies:true,tcString:'test',purpose:{consents:{1:true}},vendor:{consents:{755:false}}};
  listen(tc,true);assert.equal(slot.hidden,true);assert.equal(window.adsbygoogle,undefined);
  change.onclick();assert.equal(revoked,1);
  if(when==='non-eu')tc.gdprApplies=false;else tc.vendor.consents[755]=true;
  listen(tc,true);listen(tc,true);
  if(document.hidden){assert.equal(slot.hidden,true);document.hidden=false;events.visibilitychange()}
  assert.equal(slot.hidden,false);assert.equal(window.adsbygoogle.length,1);
 }
}
console.log('PASS 7 pages × 8 consent and browser scenarios without contacting ad networks');
