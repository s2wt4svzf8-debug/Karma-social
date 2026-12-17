// Test shipped JS with deterministic frames, including a release before paint.
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const read=f=>fs.readFileSync(f,'utf8');
const frames=new Map(), samples=[];
let next=0;
function tick(){for(const [id,f] of [...frames]){frames.delete(id);f();}}
function requestAnimationFrame(f){frames.set(++next,f);return next;}
const cancelAnimationFrame=id=>frames.delete(id);
const mock=read('release/test_155.js');
const fixture=vm.runInNewContext(mock.slice(0,mock.indexOf("vm.runInNewContext(js('gesture')"))+
  '({card,events,document,window,releases,counts:()=>[clones,appends,removed]})',{require});
const {card,events,document,window,releases}=fixture;
const clone=card.cloneNode;
card.cloneNode=()=>{
  const n=clone();
  n.style.setProperty=(k,v)=>{if(k==='transform')samples.push(v);};
  n.getBoundingClientRect=()=>({top:575,height:96});
  return n;
};
vm.runInNewContext(read('public/gesture.js'),{document,window,requestAnimationFrame,cancelAnimationFrame,
  MutationObserver:class{observe(){}disconnect(){}},performance,getComputedStyle:()=>({getPropertyValue:()=>''})});
const down={isPrimary:true,button:0,buttons:1,clientX:140,clientY:645,target:card,pointerType:'mouse',pointerId:1};
for(let i=0;i<80;i++)events.pointermove({...down,buttons:0});
assert.equal(frames.size,1);
tick();
assert.deepEqual([...fixture.counts()],[1,1,0]);
events.pointerdown(down);
events.pointermove({...down,clientY:640});
assert.equal(samples.length,1);
assert(parseFloat(samples[0].split(',')[1])<575);
for(let f=0;f<40;f++){
  for(let i=0;i<25;i++)events.pointermove({...down,clientY:635-f*5,getCoalescedEvents:()=>[{clientX:143,clientY:630-f*5}]});
  assert.equal(frames.size,1);
  tick();
}
assert.equal(samples.length,41);
assert.equal(samples.at(-1),'translate3d(3px,-210px,0) scale(1)');
events.pointermove({...down,clientY:405});
events.pointerup({...down,clientX:160,clientY:350});
tick();
assert.equal(samples.length,41);
assert.deepEqual([releases[0].x,releases[0].y],[162,349]);
assert.deepEqual([...fixture.counts()],[1,1,1]);
for(const type of ['pointercancel','lostpointercapture','blur','resize','visibilitychange']){
  events.pointerdown({...down,pointerType:'touch'});
  events.pointermove({...down,pointerType:'touch',clientY:610});
  events.pointermove({...down,pointerType:'touch',clientY:570});
  assert.equal(frames.size,1);
  document.hidden=type==='visibilitychange';
  events[type]({...down,type});
  assert.equal(frames.size,0);
  document.hidden=false;
}
events.pointermove({...down,buttons:0});
events.pointerout({...down,relatedTarget:null});
tick();
assert.deepEqual([...fixture.counts()],[6,6,6]);
assert.equal(releases.length,1);
console.log('PASS 1000 moves in 40 frames, fresh samples, release before paint, 5 cancellation paths');

// Fast acknowledgements can confirm a special even when it burns the pile.
const fixture2=mock.slice(0,mock.indexOf('const events='))+
  mock.slice(mock.indexOf('const classes='),mock.indexOf('const area='))+
  mock.slice(mock.indexOf('const src=js('),mock.indexOf('assert(check([]')).replace('...opts});','...opts},true);')+'((p,c,o)=>check([...p],[...c],o))';
const check=vm.runInNewContext(fixture2,{require,clearTimeout});
for(const rank of ['2','3','10']){
  assert(check(['6S','9H'],[rank+'H'],{specialUntil:999,pile:[]}));
  assert(!check(['6S'],[rank+'H'],{specialUntil:999,pile:[],hidden:true}));
}
const src=read('public/online.js');
const extract=(a,b)=>src.slice(src.indexOf(a),src.indexOf(b,src.indexOf(a)));
const ctx=vm.createContext({selected:new Set(),boardMarkup:new WeakMap(),myTurn:()=>true,
  canPlaySelection:items=>!!items.length,movePending:false});
const hosts={onlinePlayBtn:{},onlineDrawerPlay:{}};
for(const name of ['onlineHand','onlineHandGrid']){
  const children=['5H','6D','6S'].map(onlineCard=>({dataset:{onlineCard},classList:{toggle(k,b){this[k]=b;}}}));
  hosts[name]={children};
  ctx.boardMarkup.set(hosts[name],'old');
}
ctx.$=id=>{assert(hosts[id],id);return hosts[id];};
vm.runInContext(extract('  function playControls','  function playView'),ctx);
for(const ids of [['6D'],['6D','6S'],['5H'],[]]){
  ctx.selected=new Set(ids);
  ctx.paintSelection(['5H','6D','6S'].map(id=>({id})));
  for(const name of ['onlineHand','onlineHandGrid']){
    assert(!ctx.boardMarkup.has(hosts[name]));
    assert.deepEqual(hosts[name].children.filter(n=>n.classList.selected).map(n=>n.dataset.onlineCard),ids);
  }
  assert.equal(hosts.onlinePlayBtn.disabled,!ids.length);
  assert.equal(hosts.onlineDrawerPlay.disabled,!ids.length);
}
console.log('PASS special confirmations, hidden-card fallback and selection without board rebuild');

const fan=read('public/card-experience.js');
const geo=vm.createContext({});
vm.runInContext(fan.slice(fan.indexOf('  function fanGeometry'),fan.indexOf('  function layout')),geo);
for(const height of [530,675,900])for(const w of [276,365,466])for(let n=1;n<=52;n++){
  geo.innerHeight=height;
  const {slot,vars}=geo.fanGeometry(w,n);
  for(let i=0;i<n;i++){
    const p=slot(i);
    assert(p.left>=0 && p.top>=0 && p.left+p.width<=w && p.top+p.height<=parseFloat(vars['--fan-tray']));
    assert(Math.abs(p.angle)<=8);
  }
}
console.log('PASS 468 fan layouts, 1–52 cards with 9 screen sizes');
