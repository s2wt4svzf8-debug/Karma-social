// Exercise the assembled production render paths, counting work, not simulated FPS.
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const root=process.argv[2]||'public';
const read=name=>fs.readFileSync(root+'/'+name+'.js','utf8');
const game=read('game'),online=read('online'),fan=read('card-experience');
const old=!game.includes('function planHand(');
if(!process.argv[2])assert(!old);
function part(source,a,b){
  const i=source.indexOf(a), j=source.indexOf(b,i);
  assert(i>=0 && j>i,a);return source.slice(i,j);
}
let inserts=0, measured=0, layouts=0, built=0, slots;
function node(id){
  const classes=new Set();
  return {id,dataset:{},style:{},clientWidth:360,children:[],
    get firstChild(){return this.children[0]},get childElementCount(){return this.children.length},
    classList:{contains:k=>classes.has(k),toggle:(k,on)=>on?classes.add(k):classes.delete(k)},
    set innerHTML(html){
      this.html=html;
      if(id==='hand'||id==='handGrid'){
        this.children=Array.from(html.matchAll(/data-index="(\d+)"/g),m=>{
          const child=node('card');child.dataset.index=m[1];return child;
        });
        if(!this.children.length)this.children.push(node('tip'));
        if(id==='hand')inserts+=this.children.length;
      }else this.children=[node('other')];
    }};
}
const nodes={},el=id=>nodes[id]??=node(id);
const hand=Array.from({length:18},(_,i)=>{
 const s=i<9?'♠':'♥',r='456789JQK'[i%9];return {r,s,id:r+s};
});
const g={turn:0,players:[0,1,2,3].map(i=>({hand:i?[]:hand,up:[],down:[],name:'Player'})),pile:[],deck:[],moves:0};
const no=()=>false;
const ctx=vm.createContext({el,g,document:{querySelector:el},window:{KarmaCards:{
  isDealing:no,snapshot:h=>{measured++;return new Map([['a',1]])},
  layout:(h,n,w,t)=>{layouts++;slots=t;return false},settle:no},KarmaRules:{valid:c=>c.r==='K'}},
  isDuo:no,isExpress:no,fitHand:no,updateCardControls:no,syncTurnClock:no,checkpoint:no,
  availablePowerTargets:()=>[],powerCanOpen:no,powerCoins:10,esc:String,red:no,
  gameConfig:{chaos:['switch']},sel:[],opts:{animations:true},innerHeight:852,innerWidth:393,can:c=>c.r==='K',
  privateReveal:null,pendingSpecial:null,motionBaseline:null,motionDeckBefore:null,motionBusy:false,
  motionBurnSnapshot:null,motionArrivingCount:0,CHAOS_RULES:[],isChaos:()=>true});
vm.runInContext(part(game,old?'  function card(c,':'  function specialFace','  // Bandomieji')+
 part(game,'  let reactionGame','  function openHand()'),ctx);
ctx.render();
const first=el('hand').children[0];
first.classList.toggle('karmaDragSource',true);
inserts=measured=layouts=0;
for(let i=1;i<=60;i++){g.turn=i%4;g.moves=i;ctx.render();}
console.log('18 cards, 60 turn updates:',{inserts,measured,layouts});
if(!old){
  assert.equal(inserts+measured+layouts,0);
  assert.equal(first,el('hand').children[0]);
  assert(first.classList.contains('karmaDragSource'));
  assert(el('hand').children[8].classList.contains('pickable'));
  ctx.sel=[hand[8].id];ctx.gameConfig.variant='chaos';ctx.CHAOS_RULES=[['switch','5']];
  ctx.render();assert(el('hand').children[1].classList.contains('chaosSpecial'));
  assert(el('hand').children[8].classList.contains('selected'));
  g.chaosUsed={0:{switch:true}};g.turn=2;ctx.sel=[];ctx.render();
  assert(!el('hand').children[1].classList.contains('chaosSpecial'));
  assert(!el('hand').children[8].classList.contains('pickable'));
  ctx.motionBaseline=[new Set([hand[1].id,hand[4].id]),new Set(),new Set(),new Set()];
  ctx.motionBusy=true;ctx.render();
  assert.deepEqual([...slots],[1,4]);assert.equal(el('hand').children[0].dataset.index,'1');
  ctx.motionBusy=false;el('handOverlay').classList.toggle('visible',true);ctx.render();
  assert.equal(el('handGrid').children.length,18);
  const oldLayouts=layouts;ctx.innerWidth=420;ctx.render();assert.equal(layouts,oldLayouts+1);
  g.players[0].hand=[];ctx.render();assert.match(el('hand').html,/Ranka tuščia/);
  g.players[0].hand=hand;
  ctx.targetHand=()=>({x:1,y:1});ctx.runMotion=a=>ctx.shots=a;
  ctx.rectOf=()=>({x:12,y:600});
  vm.runInContext(part(fan,'  function fanGeometry','  function layout')+
    part(game,'  function animatedPickup','  // Timer is owned'),ctx);
  ctx.window.KarmaCards.fanGeometry=ctx.fanGeometry;
  el('handOverlay').classList.toggle('visible',false);
  ctx.animatedPickup(0,[hand[14],hand[1],hand[8]],{x:160,y:250});
  [14,1,8].forEach((index,i)=>{
    const dest=ctx.shots[i].to,slot=ctx.fanGeometry(360,18).slot(index);
    assert.equal(dest.x,12+slot.left+slot.width/2);
    assert.equal(dest.y,600+slot.top+slot.height/2);
    assert.equal(dest.angle,slot.angle);
  });
  ctx.animatedPickup(1,hand,{x:160,y:250});
  assert.equal(ctx.shots.length,7);assert(ctx.shots.every(x=>x.to.x===1));
}
Object.assign(ctx,{quote:String,selected:new Set(),room:{rules:{equal:true}},hand,active:false,pile:[],
 chaosClass:()=>'',card:(c,cls,attrs)=>{built++;return c.id+cls+attrs}});
const faceCode=part(online,'    const handMarkup = hand.length','      : arrival?.incoming.length');
vm.runInContext((old?'':part(online,'  let faceCache','  function showHand'))+
 'function draw(){'+faceCode+' : "";return handMarkup;}',ctx);
let original=ctx.draw();built=0;
for(let i=0;i<60;i++)assert.equal(ctx.draw(),original);
console.log('Online faces rebuilt for 60 unchanged hands:',built);
if(!old)assert.equal(built,0);
ctx.selected.add(hand[8].id);ctx.active=true;
assert(ctx.draw().includes('selected pickable'));
ctx.selected.clear();ctx.active=false;assert.equal(ctx.draw(),original);
ctx.hand=[...hand].reverse();assert.notEqual(ctx.draw(),original);
console.log('PASS hand rendering and online face changes');

async function verifyMotion(){
  let renders=0, fallback;
  const flights=[];
  const runtime=vm.createContext({
    g:{turn:0,ended:false},window:{matchMedia:()=>({matches:false})},
    motionSerial:5,motionDuration:300,finishCheck:no,render:()=>renders++,
    el:()=>({parentElement:{appendChild(){}}}),document:{createElement:()=>({})},
    setTimeout:fn=>{fallback=fn},cancelMotion:()=>runtime.motionSerial++,
    makeFlight:layer=>{
      layer.flights.push(new Promise(resolve=>flights.push(resolve)));
      return 310;
    }
  });
  vm.runInContext(part(game,'  function runMotion','  function animationForMove'),runtime);
  const settle=()=>new Promise(r=>setImmediate(r));
  runtime.runMotion([{},{}]);flights.shift()();await settle();assert.equal(renders,0);
  flights.shift()();await settle();fallback();assert.equal(renders,1);
  runtime.runMotion([{}]);runtime.cancelMotion();flights.shift()();await settle();
  assert.equal(renders,1);
  runtime.runMotion([{}]);fallback();flights.shift()();await settle();
  assert.equal(renders,2);
  runtime.window.matchMedia=()=>({matches:true});runtime.runMotion([{}]);fallback();
  assert.equal(renders,3);assert.equal(flights.length,0);
  console.log('PASS last landing, cancellation, timeout, reduced motion');
}
if(!old)verifyMotion().catch(e=>{console.error(e);process.exitCode=1;});
