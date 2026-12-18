'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const read=f=>fs.readFileSync(f,'utf8');
const src=read('public/game.js');
const part=(a,b)=>{const i=src.indexOf(a),j=src.indexOf(b,i);assert(i>=0&&j>i,a);return src.slice(i,j);};
const picker={hidden:true,scrollIntoView(){},querySelector(){return null;},
  set innerHTML(v){this.html=v;this.firstElementChild=true;}};
let html='',now=0,writes=0,alerts=0,expired=0;
const clock={hidden:true,set textContent(v){writes++;},classList:{toggle(){}}};
const ctx=vm.createContext({
  window:{KarmaPassCatalog:{avatar:{slug:'legacy-joker',emoji:'legacy',level:1}},KarmaExperience:{play(){alerts++;}}},
  playerProfile:{name:'QA',xp:0,avatar:'🃏'},levelInfo:()=>({level:1}),profileLevelTitle:()=>'',collectionTitle:()=>'',esc:String,
  el:id=>id==='profileAvatarPicker'?picker:clock,profileTabContent:()=>'',mountShopTabs(){},
  profileFramePickerMarkup:()=>'<div>frames</div>',showModal:(title,body)=>{html=body;},
  performance:{now:()=>now},document:{hidden:false},turnClockState:{deadline:10000,key:'test'},lastWarnedTurn:null,g:{turn:0},
  expireTurn(){expired++;}
});
vm.runInContext(part('  const PROFILE_AVATARS =','  window.KarmaAvatar =')+
  part('  function openProfile(tab', '\n  }\n').concat('\n  }\n')+
  part('  function toggleProfileAvatarPicker','  function saveProfileName')+
  part('  function paintTurnClock','  function syncTurnClock')+
  'openProfile("shop");',ctx);
assert.equal((html.match(/data-avatar=/g)||[]).length,0);
ctx.toggleProfileAvatarPicker(true);
assert.equal((picker.html.match(/data-avatar=/g)||[]).length,25);
assert(picker.html.includes('disabled')&&picker.html.includes('frames'));
ctx.toggleProfileAvatarPicker(false);assert(picker.hidden);
for(now=0;now<=10000;now+=100)ctx.paintTurnClock();
assert.deepEqual([writes,alerts,expired],[11,1,1]);
console.log('PASS 25 deferred avatar choices, 101 clock samples, 11 writes, 1 warning, 1 expiry');
const mock=read('release/test_155.js');
const {events,card,window,document,releases}=vm.runInNewContext(mock.slice(0,mock.indexOf("vm.runInNewContext(js('gesture')"))+
  '({events,card,window,document,releases})',{require});
vm.runInNewContext(read('public/gesture.js'),{window,document,performance,MutationObserver:class{observe(){}disconnect(){}},
  getComputedStyle:()=>({getPropertyValue:()=>''})});
const e={target:card,isPrimary:true,pointerType:'touch',pointerId:1,button:0,buttons:1,clientX:140,clientY:645};
for(const reason of ['removed','pagehide','disabled','ok']){
  events.pointerdown(e);events.pointermove({...e,clientY:450});
  if(reason==='removed')card.isConnected=false;
  if(reason==='pagehide')events.pagehide();
  if(reason==='disabled')card.disabled=true;
  events.pointerup({...e,clientY:375});
  assert.equal(releases.length,reason==='ok'?1:0);
  card.isConnected=true;card.disabled=false;
}
console.log('PASS detached, backgrounded and disabled drags cancel, next release works');
