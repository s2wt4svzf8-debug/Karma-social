// Exercise the generated owner panel and the actual guide scripts offline.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const read=path=>fs.readFileSync(path,'utf8');
const pages=['rules','about','strategy','modes','collection-guide','ranked-guide','rewards-guide'];
const source=read('public/accounts.js');
const links=source.slice(source.indexOf('  function guideLink('),source.indexOf('  function paintAccess('));
const fragment=read('release/v1303/links.js').trim();
assert(source.includes(fragment));
assert(source.includes("guideLink(key,pages[key],'#ad-status')"));
const children=[];
function el(tag,text,cls){
  return {tag,text,cls,children:[],append(...nodes){this.children.push(...nodes)}};
}
vm.runInNewContext(links+fragment,{
  pages:Object.fromEntries(pages.map(p=>[p,p])),el,tr:lt=>lt,box:{append:(...nodes)=>children.push(...nodes)}
});
const live=children.find(n=>n.cls==='kmPreview kmPublic');
const mock=children.find(n=>n.tag==='details');
assert.deepEqual(live.children.map(a=>a.href),pages.map(p=>'/'+p));
assert(live.children.every(a=>a.rel==='noopener'&&a.target===(process.argv.includes('--in-app')?'_self':'_blank')));
assert.deepEqual(mock.children[1].children.map(a=>a.href),pages.map(p=>'/'+p+'?preview=slot#preview-slot'));
for(const page of pages){
  const html=read('public/info-'+page+'-display.html');
  const preview=read('owner-'+page+'.html');
  assert(preview.includes('href="/'+page+'">Atidaryti viešą puslapį'));
  assert(!preview.includes('<script')&&!html.includes('preview-slot'));
  const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
  const gate=scripts.find(code=>code.includes('function requestOnce()'));
  const status=scripts.find(code=>code.includes('function message()')&&code.includes('#ad-status'));
  let consent,refresh;
  const slot={hidden:true,isConnected:true,dataset:{}};
  const ad={dataset:{},closest:()=>slot};
  const box={setAttribute(){}},location={hash:'#ad-status'};
  const window={location,__tcfapi:(op,v,cb)=>{consent=cb}};
  const document={documentElement:{dataset:{}},createElement:()=>box,getElementById:()=>null,
    querySelector:q=>q==='.karma-promo'?slot:q==='.langlinks'?{after(){}}:ad};
  class MutationObserver{constructor(fn){refresh=fn}observe(){}}
  const env={window,document,location,MutationObserver};
  vm.runInNewContext(gate,env);
  vm.runInNewContext(status,env);
  assert.match(box.textContent,/Laukiama sutikimo/);
  const tc={cmpStatus:'loaded',eventStatus:'tcloaded',gdprApplies:true};
  consent(tc,true);refresh();
  assert.match(box.textContent,/Sutikimo nėra/);
  assert(!window.adsbygoogle && slot.hidden);
  tc.gdprApplies=false;
  consent(tc,true);consent(tc,true);refresh();
  assert.equal(window.adsbygoogle.length,1);
  assert.match(box.textContent,/Užklausa pateikta/);
  for(const [state,pattern] of [['filled',/pateikė reklamą/],['unfilled',/nepateikė/],['unfill-optimized',/optimizuoja/]]){
    ad.dataset.adStatus=state;refresh();assert.match(box.textContent,pattern);
  }
  delete ad.dataset.adStatus;
  document.documentElement.dataset.adLibrary='failed';refresh();
  assert.match(box.textContent,/Nepavyko įkelti/);
}
console.log('PASS 7 public links, isolated layouts, consent and local ad status');
