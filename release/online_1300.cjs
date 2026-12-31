// Two independent browser sessions, one real loopback game and no remote services.
const assert=require('node:assert/strict'),{chromium}=require('playwright');
const base='http://127.0.0.1:8782/';
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME||undefined});
 const errors=[], sent=[];
 try{
  const pages=await Promise.all([375,430].map(async width=>{
   const p=await b.newPage({viewport:{width,height:812},isMobile:true,hasTouch:true,serviceWorkers:'block'});
   p.setDefaultTimeout(12000);
   p.on('pageerror',e=>errors.push(String(e)));
   p.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   p.on('websocket',ws=>ws.on('framesent',e=>sent.push(JSON.parse(e.payload).op)));
   await p.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
   await p.goto(base);
   await p.evaluate(()=>TrojkeOnline.open());
   return p;
  }));
  const [a,c]=pages;
  await a.evaluate(()=>{document.getElementById('onlineSeats').value='2';TrojkeOnline.create()});
  await a.waitForFunction(()=>TrojkeOnline.getRoom()?.code);
  const code=await a.evaluate(()=>TrojkeOnline.getRoom().code);
  await c.evaluate(code=>TrojkeOnline.join(code),code);
  await c.waitForFunction(()=>TrojkeOnline.getRoom()?.players.length===2);
  await c.evaluate(()=>document.querySelector('[data-online=toggleReady]').click());
  await a.waitForFunction(()=>TrojkeOnline.getRoom().players.length===2&&TrojkeOnline.getRoom().players.every(p=>p.ready));
  await a.evaluate(()=>document.querySelector('[data-online=start]').click());
  await Promise.all(pages.map(p=>p.waitForFunction(()=>TrojkeOnline.getRoom()?.phase==='playing')));
  const start=await a.evaluate(()=>TrojkeOnline.getRoom());
  const actor=pages[start.turn];
  await actor.waitForFunction(()=>document.querySelector('#onlineHand .pickable') && !document.querySelector('.karmaDealing') && !document.getElementById('onlineClockWrap').hidden);
  await actor.evaluate(()=>{
    const card=document.querySelector('#onlineHand .pickable'),r=card.getBoundingClientRect();
    for(const [type,dy] of [['pointerdown',0],['pointermove',-105],['pointerup',-150]])
      card.dispatchEvent(new PointerEvent(type,{bubbles:true,cancelable:true,isPrimary:true,pointerType:'touch',pointerId:8,button:0,clientX:r.left+r.width/2,clientY:r.top+r.height/2+dy}));
    if(!document.querySelector('.karmaDragGhost.karmaOnlineFlight'))throw Error('Missing drag handoff');
  });
  await Promise.all(pages.map(p=>p.waitForFunction(()=>TrojkeOnline.getRoom()?.moves===1)));
  const before=await c.evaluate(()=>TrojkeOnline.getRoom());
  await c.context().setOffline(true);
  await c.waitForFunction(()=>!TrojkeOnline.getRoom());
  await a.waitForFunction(()=>TrojkeOnline.getRoom()?.players[1].connected===false);
  await c.context().setOffline(false);
  await c.waitForFunction(()=>TrojkeOnline.getRoom()?.phase==='playing');
  await a.waitForFunction(()=>TrojkeOnline.getRoom()?.players[1].connected);
  const after=await c.evaluate(()=>TrojkeOnline.getRoom());
  for(const k of ['matchId','code','moves','turn','you','pile','deckCount'])assert.deepEqual(before[k],after[k]);
  assert.deepEqual(before.players[1].hand,after.players[1].hand);
  assert(!('hand' in after.players[0]));
  assert.equal(sent.filter(op=>op==='move').length,1);
  assert.equal(sent.filter(op=>op==='join').length,2);
  assert.deepEqual(errors,[]);
  console.log('PASS two isolated pages, drag, network offline/online, same hand, same turn, no duplicate move');
 } catch(e){console.log(errors,sent);throw e} finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
