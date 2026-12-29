// Exercise the actual online hand refresh on a stable fan, including
// a slow touch spanning a turn update. No live server or credentials.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync('public/online.js','utf8');
const part=(a,b)=>{const i=src.indexOf(a),j=src.indexOf(b,i);assert(i>=0 && j>i);return src.slice(i,j);};
const hand=[{id:'4D',r:'4'},{id:'KS',r:'K'}];
const tray={children:hand.map(c=>({dataset:{onlineCard:c.id},classList:{
  karmaDragSource:true,toggle(k,b){this[k]=b;}
}}))};
let writes=0,txt='';
const node={get textContent(){return txt;},set textContent(v){txt=v;writes++;}};
const ctx=vm.createContext({window:{KarmaRules:{valid:c=>c.id==='KS'}},$:(id)=>node,
  boardMarkup:new WeakMap(),tray,hand,room:{rules:{equal:true}},pile:[],chaosClass:c=>c.r==='4'?' chaosSpecial':'',
  selected:new Set(['KS']),reposition:false,active:true,handMarkup:'first'});
vm.runInContext(part('  function setLabel','  function serverStatus'),ctx);
ctx.setLabel('a',12);ctx.setLabel('a',12);ctx.setLabel('a','12');
assert.equal(writes,1);
const sync=part('    if(!reposition){','    drawerMarkup=handMarkup;');
vm.runInContext(sync,ctx);
const [a,b]=tray.children.map(n=>n.classList);
assert(a.chaosSpecial&&!a.pickable&&!a.selected&&b.pickable&&b.selected);
ctx.selected.clear();ctx.active=false;ctx.handMarkup='second';
vm.runInContext(sync,ctx);
assert(a.karmaDragSource&&b.karmaDragSource&&!b.selected&&!b.pickable);
console.log('PASS online turn changes without replacing held buttons or unchanged labels');
