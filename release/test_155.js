// Exercise production handlers with a deterministic pointer and an early WS reply.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const js=name=>fs.readFileSync('public/'+name+'.js','utf8');
const events={}, releases=[];
const listen=(type,fn)=>{events[type]=fn;};
const classes=()=>{const set=new Set();return {
  contains:c=>set.has(c),add:c=>set.add(c),remove:c=>set.delete(c)
};};
const area={left:0,top:0,right:720,bottom:920,width:720,height:920};
const screen={id:'onlineGame',classList:classes(),getBoundingClientRect:()=>area,
  querySelector:()=>({classList:classes(),getBoundingClientRect:()=>area})};
screen.classList.add('on');
let clones=0,appends=0,removed=0;
const card={isConnected:true,disabled:false,dataset:{onlineCard:'6C'},classList:classes(),
  matches:()=>true,closest:s=>s==='.screen.on'?screen:s==='.karmaDealing'?null:card,
  offsetWidth:64,offsetHeight:88,querySelector:()=>null,
  getBoundingClientRect:()=>({left:110,top:600,width:64,height:88}),
  cloneNode(){
    clones++;
    return {removeAttribute(){},setAttribute(){},classList:classes(),style:{setProperty(){}},
      querySelector:()=>null,remove(){removed++;this.isConnected=false;}};
  }
};
const document={body:{append(n){n.isConnected=true;appends++;}},addEventListener:listen};
const window={addEventListener:listen,TrojkeOnline:{prepareGesture:()=>r=>releases.push(r)}};
vm.runInNewContext(js('gesture'),{window,document,performance,MutationObserver:class{observe(){}disconnect(){}},
  getComputedStyle:()=>({getPropertyValue:()=>''})});
for(const pointerType of ['mouse','touch']){
  const event={target:card,isPrimary:true,pointerType,pointerId:1,button:0,buttons:1,clientX:140,clientY:645};
  if(pointerType==='mouse')events.pointermove({...event,buttons:0});
  events.pointerdown(event);
  for(let i=1;i<=200;i++)events.pointermove({...event,clientY:645-i});
  events.pointerup({...event,clientX:170,clientY:375});
  const result=releases.at(-1);
  assert.deepEqual([result.x,result.y,result.width,result.height,result.id],[172,374,64,88,'6C']);
  assert(!card.classList.contains('karmaDragSource')&&!card.classList.contains('karmaPeekSource'));
}
assert.deepEqual([clones,appends,removed,releases.length],[2,2,2,2]);
events.pointerdown({target:card,isPrimary:true,pointerType:'touch',pointerId:2,button:0,clientX:138,clientY:644});
events.pointercancel({pointerId:2,type:'pointercancel'});
assert.equal(releases.length,2);
assert.equal(removed,3);
console.log('PASS mouse and touch, 400 drag events, 1 clone per gesture, exact release, cancellation');

const src=js('online'), part=(a,b)=>src.slice(src.indexOf(a),src.indexOf(b,src.indexOf(a)));
function check(prior,played,opts={}){
  const cards=played.map(id=>({id}));
  const nodes=played.map(()=>({classList:classes(),removeAttribute(){},remove(){pile.children.splice(pile.children.indexOf(this),1);}}));
  const pile={children:[...Array(Math.max(1,Math.min(prior.length,3))).fill(null).map(()=>({remove(){pile.children.shift();}})),...nodes],
    get firstElementChild(){return this.children[0];},querySelectorAll(){return this.children;}};
  const room={pile:prior.map(id=>({id}))};
  const localThrow={nodes,cards:opts.hidden?[null]:cards,match:1,moves:3,hidden:new Set(),
    animations:nodes.map(n=>({playState:'running',effect:{get target(){return n;},set target(v){assert.fail('animation retargeted');}},finished:Promise.resolve()}))};
  const ctx=vm.createContext({localThrow,room,clearTimeout,$:id=>id==='onlinePile'?pile:{removeAttribute(){}}});
  vm.runInContext(part('  function cancelThrow','  function paintThrow')+part('  function acknowledgeThrow','  let moveSyncSequence'),ctx);
  const t=ctx.acknowledgeThrow({matchId:1,moves:4,lastCards:cards,phase:'playing',
    pile:[...room.pile,...cards],...opts});
  if(t?.retained){
    ctx.finishThrow(t);
    assert.deepEqual(pile.children.slice(-nodes.length),nodes);
    assert.equal(pile.children.length,Math.min(3,prior.length+played.length));
  }else if(!ctx.localThrow)assert(nodes.every(n=>!pile.children.includes(n)));
  return t?.retained===true;
}
assert(check([],['6C']));
assert(check(['5C'],['6C']));
assert(check(['4H','4D','5C','5H'],['6C','6H']));
for(const o of [{specialUntil:100},{hidden:true},{pile:[]},{lastCards:[]},{moves:5},{moves:3},{phase:'finished'}])
  assert(!check(['5C'],['6C'],o));
console.log('PASS early replies preserve flight, fallback for specials, hidden cards, stale or final states');
