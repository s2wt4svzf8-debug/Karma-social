/* Deterministic isolated tests of the exact production reconnect scheduler and guards. */
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync('public/online.js','utf8');
const take=(from,to)=>code.slice(code.indexOf(from),code.indexOf(to,code.indexOf(from)));
let count=0;function ok(x,msg){assert(x,msg);console.log('PASS',msg);count++;}
let time=10000,tasks=new Map(),seq=0,joins=[],toasts=[],hub=0,closed=0;
const ctx=vm.createContext({Date:{now:()=>time},Math,WebSocket:{CONNECTING:0,OPEN:1},setTimeout:(fn,delay)=>{tasks.set(++seq,{fn,delay});return seq;},clearTimeout:id=>tasks.delete(id),showHub:()=>hub++,toast:m=>toasts.push(m),join:(...args)=>joins.push(args)});
vm.runInContext('let sock=null;'+take('let reconnectJob =','function cleanSession()')+take('function reconnectTry()','function connect(first)'),ctx);
const evalJS=s=>vm.runInContext(s,ctx);const run=()=>{const [id,t]=tasks.entries().next().value;tasks.delete(id);time+=t.delay;t.fn();return t.delay;};
evalJS('reconnectJob={session:{code:"ABCDEF",token:"secret"},attempts:0,until:Date.now()+65000};reconnectTry()');ok(run()===700&&joins[0][0]==='ABCDEF'&&joins[0][1]==='secret','Retries same room with original private token');ok(tasks.size===1,'Reconnect has watchdog timer');
evalJS('cancelReconnect()');ok(tasks.size===0&&evalJS('reconnectJob===null'),'Successful state cancels further retries');
evalJS('reconnectJob={session:{code:"ABCDEF",token:"secret"},attempts:0,until:Date.now()+65000};reconnectTry()');evalJS('cancelReconnect(true)');ok(tasks.size===0,'Manual back cancels scheduled reconnect');
ctx.markClosed=()=>closed++;evalJS('sock={readyState:0,close:markClosed};reconnectJob={session:{code:"ABCDEF",token:"secret"},attempts:1,until:Date.now()+65000};reconnectTry();cancelReconnect(true)');ok(closed===1&&evalJS('sock===null'),'Manual abort closes in-flight socket');
evalJS('reconnectJob={session:{code:"ABCDEF",token:"secret"},attempts:7,until:Date.now()+65000};reconnectTry()');ok(hub===1&&tasks.size===0,'Stops after bounded attempts');
evalJS('reconnectJob={session:{code:"ABCDEF",token:"secret"},attempts:0,until:Date.now()-1};reconnectTry()');ok(hub===2,'Stops after deadline');
const compact=code.replace(/\s+/g,'');ok(compact.includes('if(job&&reconnectJob!==job)return')&&compact.includes("if(reconnectJob){cancelReconnect();toast('Partijaatkurta');}"),'Production join and state handlers contain stale-job guards');console.log('ALL PASSED',count);
