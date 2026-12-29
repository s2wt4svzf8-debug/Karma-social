// Use the production listener fixture and omit pointermove entirely.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const spec=fs.readFileSync('release/test_155.js','utf8');
const env=vm.runInNewContext(spec.slice(0,spec.indexOf('for(const pointerType'))+
  '({events,card,screen,document,releases,window})',{require,performance});
const {events,card,screen,document,releases,window}=env;
document.elementFromPoint=()=>card;
window.TrojkeDemo=window.TrojkeOnline;
for(const mode of ['game','onlineGame'])for(const pointerType of ['touch','mouse']){
  screen.id=mode;
  const down={target:card,isPrimary:true,pointerId:1,pointerType,button:0,buttons:1,clientX:140,clientY:645};
  const up={...down,buttons:0,clientX:170,clientY:375};
  const before=releases.length;
  for(const end of [down,{clientX:200,clientY:604},{clientX:150,clientY:-10}]){
    events.pointerdown(down);events.pointerup({...up,...end});
  }
  events.pointerdown(down);events.pointermove({...down,clientX:175});events.pointerup(up);
  events.pointerdown(down);events.pointercancel({...down,type:'pointercancel'});events.pointerup(up);
  events.pointerdown(down);card.disabled=true;events.pointerup(up);card.disabled=false;
  events.pointerdown(down);document.hidden=true;events.pointerup(up);document.hidden=false;
  assert.equal(releases.length,before);
  events.pointerdown(down);events.pointerup(up);events.pointerup(up);
  assert.equal(releases.length,before+1);
  const {x,y,width,height}=releases.at(-1);
  assert.deepEqual([x,y,width,height],[172,374,64,88]);
}
console.log('PASS quick releases, taps, scrubs, offscreen, canceled and duplicate pointer events');
