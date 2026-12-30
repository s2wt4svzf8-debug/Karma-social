const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
for(const name of ['about','rules','modes','strategy','collection-guide']){
  const html=fs.readFileSync('public/info-'+name+'-display.html','utf8');
  const code=html.split('<aside hidden')[1].split('<script>')[1].split('</script>')[0];
  const slot={hidden:true,isConnected:true},change={hidden:true},window={};
  let handle,revoked=false;
  window.top=window.self=window;
  window.__tcfapi=(op,v,fn)=>{assert.equal(op,'addEventListener');assert.equal(v,2);handle=fn;};
  vm.runInNewContext(code,{window,document:{querySelector:()=>slot,getElementById:()=>change}});
  assert.equal(window.adsbygoogle,undefined);
  window.googlefc.showRevocationMessage=()=>{revoked=true;};
  window.googlefc.callbackQueue[0].CONSENT_API_READY();
  const data={cmpStatus:'loaded',eventStatus:'tcloaded',gdprApplies:true,tcString:'test'};
  handle(data,false);handle(data,true);
  assert.equal(slot.hidden,true);
  Object.assign(data,{purpose:{consents:{1:true}},vendor:{consents:{755:false}}});
  handle(data,true);
  assert.equal(window.adsbygoogle,undefined);
  data.vendor.consents[755]=true;
  handle(data,true);handle(data,true);
  assert.equal(window.adsbygoogle.length,1);
  assert.equal(slot.hidden,false);
  change.onclick();assert.equal(revoked,true);
}
const src=fs.readFileSync('public/accounts.js','utf8');
const env=vm.createContext({document:{addEventListener(){}},Object,Number});
vm.runInContext(src.slice(src.indexOf('  const pages={rules:'),src.indexOf('  function ads(host,data)')),env);
assert.equal(vm.runInContext('Object.keys(pages).length',env),5);
console.log('PASS five CMP gates, denied, no signal, single consent, revocation button, preview list');
async function testH5(){
  let placement,starts=0;
  const window={adsbygoogle:{push(x){if(x.onReady)x.onReady();else placement=x;}}};
  const document={hidden:false,createElement:()=>({dataset:{}}),head:{append(t){assert.equal(t.dataset.adbreakTest,'on');t.onload();}}};
  vm.runInNewContext(fs.readFileSync('public/reward-ads.js','utf8'),vm.createContext({window,document,setTimeout,clearTimeout}));
  const show=()=>window.KarmaRewardAds.show('ca-pub-0000000000000000','bank',yes=>{yes();yes();});
  for(const path of ['no-fill','skipped','viewed']){
    const result=show();await new Promise(r=>setImmediate(r));
    if(path!=='no-fill')placement.beforeReward(()=>starts++);
    if(path==='skipped')placement.adDismissed();
    placement.adViewed();
    placement.adBreakDone({breakStatus:'viewed'});
    assert.equal(await result,path==='viewed');
  }
  assert.equal(starts,2);
  document.hidden=true;assert.equal(await show(),false);
  console.log('PASS H5 test-only tag, skipped, no offer, completed, double tap, hidden page');
}
testH5().catch(e=>{console.error(e);process.exitCode=1;});
