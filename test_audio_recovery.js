const fs=require('fs'),vm=require('vm'),assert=require('assert');
let events={},sounds=[],hidden=false,ctx,stored={},count=0,mode='pending',now=10000;
class Audio{constructor(){ctx=this;this.state='suspended';this.currentTime=2;this.sampleRate=44100;this.destination={};this.calls=0;}
 addEventListener(e,fn){this.stateEvent=fn;}
 resume(){this.calls++;if(mode==='pending')return new Promise(()=>{});if(mode==='reject')return Promise.reject(Error('not activated'));this.state='running';this.stateEvent?.();return Promise.resolve();}
 createBuffer(c,n){const data=new Float32Array(n);return{getChannelData(){return data}};}
 createBufferSource(){return{connect(){},disconnect(){},start(at){sounds.push({at,data:this.buffer.getChannelData(0)})},stop(){this.onended?.()}};}
 createGain(){return{gain:{},connect(){},disconnect(){}};}}
const doc={get hidden(){return hidden},addEventListener(e,fn){events[e]=fn},querySelectorAll(){return[]},getElementById(){return null}};
const win={webkitAudioContext:Audio,addEventListener(){}};
vm.runInNewContext(fs.readFileSync('public/experience.js','utf8'),{window:win,document:doc,navigator:{},localStorage:{getItem:k=>stored[k],setItem:(k,v)=>stored[k]=v},Date:{now:()=>now}});
const x=win.KarmaExperience;function ok(v,n){assert(v,n);count++;console.log('PASS',n);}
(async()=>{
 x.play('card');ok(!ctx,'No AudioContext before gesture');
 events.pointerdown({isTrusted:false});ok(!ctx,'Untrusted gesture ignored');
 events.pointerdown({isTrusted:true});x.play('deal');ok(ctx.state==='suspended'&&!sounds.length,'Pending resume queues sound without playing');
 const calls=ctx.calls;mode='run';events.touchend({isTrusted:true});await Promise.resolve();ok(ctx.calls>calls&&sounds.length===1,'Later trusted touchend recovers from stuck resume');
 x.play('card');ok(sounds.length===2,'Card sound works after recovery');
 ctx.state='interrupted';mode='reject';x.play('pickup');await Promise.resolve();ok(sounds.length===2,'Interrupted context with rejected resume queues sound');
 mode='run';events.click({isTrusted:true});await Promise.resolve();ok(sounds.length===3,'Click resumes interrupted context and plays queued pickup');
 ctx.state='suspended';mode='pending';x.play('draw');x.set({sound:false});mode='run';x.set({sound:true});events.touchend({isTrusted:true});await Promise.resolve();ok(sounds.length===3,'Mute cancels queued sounds');
 ctx.state='suspended';mode='pending';x.play('flip');hidden=true;events.visibilitychange();hidden=false;mode='run';events.visibilitychange();await Promise.resolve();ok(sounds.length===3,'Background discards stale sounds');
 ctx.state='suspended';mode='pending';x.play('burn');now+=2000;mode='run';events.click({isTrusted:true});await Promise.resolve();ok(sounds.length===3,'Expired queued sounds not replayed');
 ctx.state='closed';x.play('three');await Promise.resolve();ok(ctx.state==='running'&&sounds.length===4,'Closed context recreated with fresh buffers');
 console.log('ALL PASSED',count);
})().catch(e=>{console.error(e);process.exitCode=1;});
