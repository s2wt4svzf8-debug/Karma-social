// Verify the animation on the original drag layer and its cleanup on both outcomes.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync('public/online.js','utf8');
const env=vm.createContext({document:{timeline:{currentTime:124}}});
vm.runInContext(src.slice(src.indexOf('  function glideToPile('),src.indexOf('  function startThrow(')),env);
async function run(cancel){
  let frames,opts,removed=0,resolve,reject;
  const finished=new Promise((yes,no)=>{resolve=yes;reject=no});
  const ghost={style:{setProperty(k,v){this[k]=v}},classList:{add(){}},
    animate(f,t){frames=f;opts=t;return {finished,cancel:reject}},remove(){removed++}};
  const surface={node:ghost,left:25,top:650,x:4,y:-95};
  const release={surface,width:72,height:94};
  const t={},node={style:{removeProperty(k){delete this[k]}}};
  const a=env.glideToPile(t,release,node,{left:189,top:215,width:66,height:96},{duration:320});
  assert.equal(surface.claimed,true);assert.equal(t.glide,a);
  assert.equal(frames[0].transform,ghost.style.transform);
  assert.ok(frames[0].transform.startsWith('translate3d(4px,-95px,0)'));
  assert.ok(frames[1].transform.startsWith('translate3d(161px,-434px,0)'));
  assert.equal(opts.fill,'both');assert.equal(a.startTime,124);
  assert.equal(node.style.visibility,'hidden');assert.equal(removed,0);
  if(cancel)a.cancel();else resolve();
  await finished.catch(()=>{});
  assert.equal(removed,1);assert.equal(node.style.visibility,undefined);
}
(async()=>{await run(false);await run(true);console.log('PASS continuous drag, landing and cancellation')})()
 .catch(e=>{console.error(e);process.exitCode=1});
