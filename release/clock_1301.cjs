// Run a disposable SQLite server on loopback. No external traffic or real accounts.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const port=Number(process.env.PORT||8782),base='http://127.0.0.1:'+port+'/';
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME||undefined});
 const errors=[];
 async function page(width,account=false){
  const p=await b.newPage({viewport:{width,height:844},isMobile:true,hasTouch:true,serviceWorkers:'block'});
  p.setDefaultTimeout(20000);
  p.on('pageerror',e=>errors.push(String(e)));
  await p.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
  if(account){
   const res=await p.request.post(base+'api/accounts/register',{headers:{Origin:base.slice(0,-1)},
     data:{name:'ClockTest',email:'clock'+Date.now()+Math.random()+'@example.invalid',password:require('node:crypto').randomUUID()}});
   assert.equal(res.status(),200);
  }
  if(process.env.REDUCED)await p.emulateMedia({reducedMotion:'reduce'});
  await p.goto(base);
  if(!process.env.BASELINE)assert.equal(await p.evaluate(()=>window.KARMA_BUILD_VERSION),process.env.EXPECT_VERSION||'1.30.1');
  if(account)await p.waitForFunction(()=>KarmaAccounts.active());
  await p.evaluate(()=>{
   document.querySelectorAll('dialog[open]').forEach(x=>x.close());TrojkeDemo.closeModal();
   window.samples=[];
   let last='';
   const tick=()=>{
    const online=TrojkeOnline.getRoom(),g=online||TrojkeDemo.getState();
    if(!g||online&&g.phase!=='playing')return;
    const id=online?'online':'',el=x=>document.getElementById(x);
    const status=el(id?'onlineStatus':'status'),wrap=el(id?'onlineClockWrap':'turnClock');
    const me=online?g.you:0;
    const active=g.turn===me&&!wrap.hidden&&(online?status.classList.contains('mine'):
      !!TrojkeDemo.getTurnClock()&&!TrojkeDemo.getAnimationState().busy);
    const sec=Number(el(id?'onlineClockSeconds':'clockSeconds').textContent);
    const state=[g.moves,g.turn,active,sec,status.classList.contains('clockWarn'),status.classList.contains('clockDanger')];
    if(last!==state.join()){
     samples.push({ms:performance.now(),move:g.moves,turn:g.turn,active,sec,warn:state[4],danger:state[5],events:g.soundEvents});
     last=state.join();
    }
   };
   new MutationObserver(tick).observe(document.querySelector('.app'),{subtree:true,childList:true,attributes:true,characterData:true});
  });
  return p;
 }
 async function measure(p,tag,after){
   await p.waitForFunction(n=>samples.some(s=>s.move>=n&&s.active),after);
   const from=await p.evaluate(n=>samples.find(s=>s.move>=n&&s.active),after);
   await p.waitForFunction(n=>samples.some(s=>s.move>n),from.move);
   const points=await p.evaluate(()=>samples),end=points.find(s=>s.move>from.move);
   const ms=end.ms-from.ms, turn=points.filter(s=>s.move===from.move&&s.active);
   console.log(tag,from.move,from.events,Math.round(ms),'ms',turn.map(s=>s.sec).join('/'));
   if(!process.env.BASELINE){
    assert(ms>=9990 && ms<10500,tag+' duration '+ms);
    assert.equal(from.sec,10);
    assert(turn.some(s=>s.sec===5&&s.warn)&&turn.some(s=>s.sec===3&&s.danger));
   }
 }
 async function ordinary(p){
   await p.waitForFunction(()=>document.querySelector('#onlineStatus.mine')&&!document.getElementById('onlineClockWrap').hidden);
   await p.evaluate(()=>{
    const r=TrojkeOnline.getRoom(), hand=r.players[r.you].hand;
    const card=hand.find(c=>!['2','3','10'].includes(c.r))||hand[0];
    TrojkeOnline.getSocket().send(JSON.stringify({op:'move',zone:'hand',kind:'play',ids:[card.id],expectedMoves:r.moves,matchId:r.matchId}));
   });
 }
 async function guest(){
  const p=await page(390);
  await p.evaluate(()=>{TrojkeDemo.settings.players=2;TrojkeDemo.newGame({mode:'free'})});
  await measure(p,'guest',0);
  await measure(p,'guest after bot',1);
 }
 async function solo(){
  const p=await page(375,true);
  await p.evaluate(()=>TrojkeOnline.solo({variant:'classic',max:2,refill:true,equal:true,stake:0}));
  await ordinary(p);
  await measure(p,'signed in after bot',2);
 }
 async function duo(){
  const [a,c]=await Promise.all([page(390),page(430)]);
  await a.evaluate(()=>{TrojkeOnline.open();document.getElementById('onlineSeats').value='2';document.getElementById('onlineTimer').value='10';document.getElementById('onlineRefill').checked=true;TrojkeOnline.create()});
  await a.waitForFunction(()=>TrojkeOnline.getRoom()?.code);
  await c.evaluate(code=>{TrojkeOnline.open();TrojkeOnline.join(code)},await a.evaluate(()=>TrojkeOnline.getRoom().code));
  await c.waitForFunction(()=>TrojkeOnline.getRoom()?.players.length===2);
  await c.evaluate(()=>document.querySelector('[data-online=toggleReady]').click());
  await a.waitForFunction(()=>TrojkeOnline.getRoom().players.every(p=>p.ready));
  await a.evaluate(()=>document.querySelector('[data-online=start]').click());
  await ordinary(a);
  await measure(c,'online after throw',1);
  await measure(a,'online after auto-pickup',2);
 }
 try{
  const result=await Promise.allSettled([duo(),solo(),guest()]);
  for(const x of result)if(x.status==='rejected')console.error(x.reason);
  assert.deepEqual(errors,[]);
  assert(result.every(x=>x.status==='fulfilled'));
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
