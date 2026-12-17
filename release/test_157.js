'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const read=f=>fs.readFileSync('public/'+f,'utf8');
const game=read('game.js'),html=read('index.html');
assert(!/id="(last|onlineLast)"/.test(html));
assert(!game.includes("el('last')")&&!read('online.js').includes("$('onlineLast')"));
for(const id of ['statusLabel','onlineStatusLabel','turnClock','onlineClockWrap','pilecount','onlinePileLabel'])
  assert(html.includes('id="'+id+'"'),id);
const hand=['KH','KD','KS','KC','9H'].map(id=>({id,r:id[0]}));
const nodes={play:{},drawerPlay:{},tip:{}};
for(const name of ['hand','handGrid'])nodes[name]={children:hand.map((c,index)=>({
  dataset:{zone:'hand',index:String(index)},classList:{toggle(k,b){this[k]=b;}}
}))};
const c=vm.createContext({el:id=>{assert(nodes[id],id);return nodes[id];},g:{turn:0,players:[{hand}]},
  sel:[],can:()=>true,top:()=>null,gameConfig:{variant:'classic'},motionBusy:false,privateReveal:false,
  pendingSpecial:false,powerState:false,groupAllowed:arr=>[1,3,4].includes(arr.length)});
vm.runInContext(game.slice(game.indexOf('  function updateCardControls'),game.indexOf('  function teamBotChoice')),c);
for(const [index,count,valid] of [[0,1,true],[1,2,false],[2,3,true],[3,4,true],[4,1,true],[4,0,false]]){
  c.clickCard('hand',index);
  for(const name of ['hand','handGrid'])assert.equal(nodes[name].children.filter(n=>n.classList.selected).length,count);
  for(const name of ['play','drawerPlay'])assert.equal(nodes[name].disabled,!valid);
  if(count===2)assert.match(nodes.tip.textContent,/trečią/);
  if(count===4)assert.match(nodes.tip.textContent,/UŽVERSI/);
}
c.motionBusy=true;c.clickCard('hand',2);assert.equal(c.sel.length,0);
console.log('PASS guest tray and drawer selection, turn guards, hints and both boards without move ticker');
