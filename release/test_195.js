// Fixed input streams at two refresh rates. No wall-clock assumptions.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync('release/test_155.js','utf8');
for(const hz of [60,120]){
 const env=vm.runInNewContext(src.slice(0,src.indexOf("vm.runInNewContext(js('gesture')"))+
   '({card,events,document,window,releases})',{require});
 const {card,events,document,window,releases}=env;
 const q=new Map(),paint=[];
 let hits=0,seq=0;
 const second={...card,dataset:{onlineCard:'K'},closest:s=>s==='.screen.on'?card.closest(s):s==='.karmaDealing'?null:second};
 document.elementFromPoint=x=>{hits++;return x>150?second:card};
 const clone=card.cloneNode;
 card.cloneNode=second.cloneNode=()=>{
   const n=clone();n.style.setProperty=(k,v)=>{if(k==='transform')paint.push(v)};return n;
 };
 const frame=i=>{for(const [id,fn] of [...q]){q.delete(id);fn(i*1000/hz)}};
 vm.runInNewContext(fs.readFileSync('public/gesture.js','utf8'),{document,window,performance,
   requestAnimationFrame:fn=>{q.set(++seq,fn);return seq},cancelAnimationFrame:id=>q.delete(id),
   MutationObserver:class{observe(){}disconnect(){}},getComputedStyle:()=>({getPropertyValue:()=>''})});
 const down={isPrimary:true,button:0,buttons:1,clientX:140,clientY:645,target:card,pointerType:'touch',pointerId:1};
 events.pointerdown(down);
 for(let i=0;i<20;i++)events.pointermove({...down,clientX:160+i});
 assert.equal(hits,0);frame(0);assert.equal(hits,1);
 for(let i=0;i<15;i++)events.pointermove({...down,clientX:130-i});
 events.pointermove({...down,clientX:116,clientY:600});
 assert.equal(hits,2);assert.equal(q.size,0);
 for(let i=1;i<=hz;i++){
   for(let j=0;j<4;j++)events.pointermove({...down,clientX:116,clientY:600-i*2-j/4});
   assert.equal(q.size,1);frame(i);
 }
 assert.equal(paint.length,hz+1);
 events.pointerup({...down,clientX:116,clientY:340});
 assert.equal(releases.length,1);assert.equal(releases[0].id,'6C');
 events.pointerdown(down);events.pointermove({...down,clientX:160});
 events.pointercancel({...down,type:'pointercancel'});frame(hz+1);
 assert.equal(hits,2);assert.equal(q.size,0);
 console.log('PASS simulated',hz,'Hz: touch batching, scrub-to-drag, cancellation and release');
}
