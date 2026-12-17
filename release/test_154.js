// Run the real client timers with a simulated mobile radio and deterministic clock.
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const src=fs.readFileSync('public/online.js','utf8');
const timers=new Map(), sent=[], failures=[];
let now=10000, id=0;
const ctx=vm.createContext({
  sock:{readyState:1,karmaRecover:reason=>failures.push(reason)}, room:{phase:'playing',matchId:'a'},
  document:{hidden:false}, WebSocket:{OPEN:1}, movePending:null, performance:{now:()=>now},
  $:()=>({classList:{contains:()=>true}}),send:op=>sent.push(op),
  setTimeout(fn,delay){timers.set(++id,{fn,delay});return id;},clearTimeout(key){timers.delete(key);}
});
function run(){
  const [key,timer]=timers.entries().next().value;
  timers.delete(key);now+=timer.delay;timer.fn();
}
vm.runInContext(src.slice(src.indexOf('  let probe=null'),src.indexOf("  document.addEventListener('visibilitychange',checkVisibleRoom)")),ctx);
ctx.checkVisibleRoom();ctx.checkVisibleRoom();run();
assert.deepEqual(sent,['sync_state']);
ctx.clearProbe();
assert.equal(timers.size,0);
ctx.checkVisibleRoom();run();
ctx.document.hidden=true;ctx.checkVisibleRoom();
assert.equal(timers.size,0);
ctx.document.hidden=false;ctx.movePending={};ctx.checkVisibleRoom();
assert.equal(timers.size,0);
ctx.movePending=null;ctx.checkVisibleRoom();run();ctx.room.matchId='b';run();
assert.deepEqual(failures,[]);
ctx.checkVisibleRoom();run();run();
assert.deepEqual(failures,['State confirmation timeout']);
assert(sent.every(op=>op==='sync_state'));
console.log('PASS foreground deduplication, hidden tab, pending move, changed game and silent connection');
const accounts=fs.readFileSync('public/accounts.js','utf8');
let reads=0, finish;
const a=vm.createContext({api:()=>{reads++;return new Promise(resolve=>finish=resolve)},hosted:true,current:null});
vm.runInContext(accounts.slice(accounts.indexOf('  let revision = 0;'),accounts.indexOf('  function open()')),a);
const first=a.refresh();
assert.equal(a.refresh(),first);
assert.equal(reads,1);
vm.runInContext('revision++',a);
finish({account:{id:'outdated'}});
first.then(()=>{
  assert.equal(a.current,null);
  assert.equal(vm.runInContext('pendingAccount',a),null);
  console.log('PASS coalesced account reads and ignored stale response');
}).catch(e=>{console.error(e);process.exitCode=1;});
