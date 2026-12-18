// Run the new client timers independently of the network and wall clock.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync('public/online.js','utf8');
const part=(start,end)=>src.slice(src.indexOf(start),src.indexOf(end,src.indexOf(start)));
const sent=[],recoveries=[],tasks=new Map(),events={};
let seq=0,now=10000;
const ctx=vm.createContext({
  window:{addEventListener:(k,fn)=>events[k]=fn},
  document:{hidden:false,addEventListener:(k,fn)=>events[k]=fn},
  room:{code:'TEST42',phase:'lobby',matchId:null},
  sock:{readyState:1,karmaRecover:why=>recoveries.push(why)},WebSocket:{OPEN:1,CONNECTING:0},
  send:(...args)=>sent.push(args),$:()=>({classList:{contains:()=>true}}),
  Date:{now:()=>now},performance:{now:()=>now},menuExit:false,movePending:null,
  setTimeout:(f,ms)=>{tasks.set(++seq,{f,ms});return seq;},clearTimeout:id=>tasks.delete(id),
  join:(...args)=>sent.push(args)
});
const run=()=>{const [key,t]=tasks.entries().next().value;tasks.delete(key);now+=t.ms;t.f();return t.ms;};
const exec=s=>vm.runInContext(s,ctx);
exec('let peekPending=true;'+part('  let awaitingState=','  function cleanSession()')+
    part('  function reconnectTry()', '  function connect(first)')+
    part('  let probe=null','  const stored = savedSession();'));
events.pageshow();events.online();
assert.equal(tasks.size,1);run();
assert.deepEqual(sent,[['sync_state']]);
ctx.room.phase='playing';ctx.room.matchId='round1';
run();assert.equal(recoveries.length,0);
ctx.watchPeek('first');ctx.clearPeekTicket();
assert.equal(tasks.size,0);
ctx.watchPeek('second');run();
assert.deepEqual(recoveries,['Peek confirmation timeout']);
assert.equal(sent.length,1);
ctx.sock=null;
exec("reconnectJob={session:{code:'TEST42',token:'example'},attempts:2,until:Date.now()+15000};reconnectTry()");
events.online();
assert.equal(tasks.size,1);
assert.equal(run(),0);
assert.deepEqual(sent[1].slice(0,2),['TEST42','example']);
ctx.cancelReconnect();assert.equal(tasks.size,0);
console.log('PASS lobby wake-up, expired peek without re-charge, online recovery and cancellation');
ctx.sock={readyState:1,karmaRecover:why=>recoveries.push(why)};
ctx.waitForState(true);
ctx.waitForState(false);
assert.equal(tasks.size,0);
ctx.waitForState(true);
run();
assert.equal(recoveries.at(-1),'Initial state timeout');
ctx.waitForState(false);
ctx.sock=null;
ctx.navigator={onLine:false};
exec("reconnectJob={session:{code:'TEST42',token:'example'},attempts:0,limit:16,until:Date.now()+85000};reconnectTry()");
const lost=now;
while(now-lost<45000)run();
assert.equal(exec('reconnectJob.attempts'),0);
ctx.navigator.onLine=true;
events.online();
assert.equal(run(),0);
assert.equal(exec('reconnectJob.attempts'),1);
assert.deepEqual(sent[2].slice(0,2),['TEST42','example']);
ctx.cancelReconnect();
console.log('PASS missing first state, offline for 45s, immediate resume without replay');
