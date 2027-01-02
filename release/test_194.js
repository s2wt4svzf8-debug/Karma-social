// Test shipped browser code with controlled network responses and time.
const vm=require('node:vm'),assert=require('node:assert/strict'),fs=require('node:fs');
const src=name=>fs.readFileSync('public/'+name+'.js','utf8');
const online=src('online');
const part=(start,end)=>online.slice(online.indexOf(start),online.indexOf(end,online.indexOf(start)));
class Node {
  constructor(){this.children=[];this.style={};this.dataset={};
    this.classList={contains:()=>true,toggle(k,v){this[k]=v}};}
  append(...children){for(const node of children){node.parent=this;this.children.push(node)}}
  remove(){this.parent.children.splice(this.parent.children.indexOf(this),1)}
  replaceChildren(...children){this.children=[];this.append(...children)}
  addEventListener(name,fn){this[name+'Event']=fn}
  setAttribute(){}
  get childElementCount(){return this.children.length}
  get lastElementChild(){return this.children.at(-1)}
  querySelector(q){if(q==='#'+this.id)return this;for(const n of this.children){const found=n.querySelector(q);if(found)return found}}
  showModal(){this.open=true}
  close(){this.open=false;this.closeEvent?.()}
}
const clock=new Node(),statusNode=new Node();
const ctx=vm.createContext({$:id=>id==='onlineStatus'?statusNode:clock});
vm.runInContext(part('  function paintRoomClock',online.includes('  function watchTurn(')?'  function watchTurn':'  timer = setInterval'),ctx);
for(const seconds of [10,6,5,4,3,2,1,0,10]){
 ctx.paintRoomClock(seconds);
 assert.equal(statusNode.classList.clockWarn,[5,4].includes(seconds));
 assert.equal(statusNode.classList.clockDanger,seconds<=3);
}
const events={};
const doc=new Node(), el=id=>doc.querySelector('#'+id)||make(id);
function make(id){const n=new Node();n.id=id;doc.append(n);return n}
doc.getElementById=el;doc.createElement=()=>new Node();doc.documentElement={lang:'lt'};
let uid='A',requests=[], now=Date.parse('2026-12-30T23:59:58Z');
const win={addEventListener:(k,f)=>events[k]=f,dispatchEvent(){},
 KarmaAccounts:{get:()=>({id:uid}),active:()=>true,ready:()=>true},
 TrojkeDemo:{getWallet:()=>({bank:25000,credits:10})}};
const fetch=async(url,params)=>new Promise(resolve=>requests.push(state=>resolve({ok:true,json:async()=>({state})})));
const base={document:doc,window:win,performance:{now:()=>now},AbortController,fetch,setTimeout,clearTimeout,queueMicrotask(){}};
const flush=()=>new Promise(r=>setImmediate(r));
async function dialogs(){
 vm.runInNewContext(src('player'),base);
 const p=win.KarmaPlayer;
 p.warmCodes();
 const first=p.open('codes');
 const field=doc.querySelector('#kxCode');
 assert(field);field.value='HALF';
 assert(!doc.querySelector('#kxOwn'));
 requests.shift()({code:'',admin:false});await first;
 assert.equal(doc.querySelector('#kxCode'),field);assert.equal(field.value,'HALF');
 assert(doc.querySelector('#kxOwn'));
 await p.open('invite');assert(!doc.querySelector('#kxCode'));assert(doc.querySelector('#kxOwn'));
 assert.equal(requests.length,0);
 now+=31000;
 const a=p.open('invite');el('kxDialog').close();
 const b=p.open('codes');assert.equal(requests.length,1);
 uid='B';events['karma-account-ready']();
 requests.shift()({code:'PRIVATE'});await Promise.all([a,b]);
 const c=p.open('invite');requests.shift()({code:'SECOND'});await c;
 assert.equal(el('kxBody').children[0].children[2].textContent,'SECOND');
 console.log('PASS warm/cold dialogs, input identity, coalescing, account switch');
}
async function rewards(){
 now=Date.parse('2026-12-30T22:59:58Z'); // device one hour behind
 let seq=0,timers=new Map();
 const tick=()=>{assert.equal(timers.size,1);const [id,fn]=timers.entries().next().value;timers.delete(id);fn()};
 const answer=(day,claimed)=>requests.shift()({day,claimed,index:0,schedule:[{bank:500}],mode:'off',serverNow:now+3600000});
 vm.runInNewContext(src('rewards'),{...base,CustomEvent:class{},Date:class extends Date{static now(){return now}},
   setTimeout:f=>{timers.set(++seq,f);return seq},clearTimeout:id=>timers.delete(id)});
 win.KarmaRewards.open();answer('2026-12-30',true);await flush();
 tick();assert.equal(el('krUntilReset').textContent,'00:00:02');
 now+=1000;tick();assert.equal(el('krUntilReset').textContent,'00:00:01');
 doc.hidden=true;doc.visibilitychangeEvent();assert.equal(timers.size,0);
 now+=2000;doc.hidden=false;doc.visibilitychangeEvent();assert.equal(requests.length,1);
 answer('2026-12-31',false);await flush();tick();
 assert.equal(el('krUntilReset').textContent,'23:59:59');
 el('karmaRewardsDialog').close();assert.equal(timers.size,0);
 console.log('PASS server time, midnight, hidden tab, resume, cleanup');
}
function motion(){
 let parsed=0;
 const host=new Node(),build=id=>{const n=new Node();n.dataset.onlineCard=id;return n};
 host.insertBefore=function(n,ref){if(n.parent)n.remove();n.parent=this;this.children.splice(ref?this.children.indexOf(ref):this.children.length,0,n)};
 const hand=Array.from({length:18},(_,i)=>({id:String(i)}));
 host.append(...hand.map(c=>build(c.id)));const retained=host.children[4];
 const faceCache=new Map(hand.map(c=>[c.id,{cls:'pickable',html:c.id+','}]));
 const temp={set innerHTML(t){this.content={children:t.split(',').filter(Boolean).map(build)};parsed+=this.content.children.length}};
 const v=vm.createContext({faceCache,document:{createElement:()=>temp},boardMarkup:new WeakMap()});
 vm.runInContext(part('  function syncFan','  function reconcileHand'),v);
 v.syncFan(host,hand.slice(1),'short');v.syncFan(host,hand,'full');
 assert.equal(parsed,1);assert.equal(host.children[4],retained);assert(retained.classList.pickable);
 const env={window:{},Element:class{animate(){}}};
 vm.runInNewContext(src('card-experience'),env);
 let cancelled=0,offset=0;
 const node=build('C');
 node.getBoundingClientRect=()=>({left:offset,width:60,height:90,top:0});
 node.animate=frames=>{offset=parseFloat(frames[0].translate);return {cancel(){cancelled++;offset=0}}};
 const h={querySelectorAll:()=>[node],closest:()=>null};
 const shift=x=>env.window.KarmaCards.settle(h,new Map([['C',{rect:{left:x,top:0,width:60,height:90}}]]));
 shift(50);shift(20);assert.equal(cancelled,1);assert.equal(offset,20);
 console.log('PASS timer thresholds, one new card parsed in 18-card fan, interrupted shift');
}
(async()=>{motion();await dialogs();await rewards()})().catch(err=>{console.error(err);process.exitCode=1});
