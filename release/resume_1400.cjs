const {chromium}=require('playwright'),assert=require('node:assert/strict');
const base='http://127.0.0.1:8782/', key='trojke_online_session_v021';
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME||undefined});
 const errors=[],ops=[];
 async function page(ctx,login=false){
   ctx ||= await b.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,serviceWorkers:'block',reducedMotion:'reduce'});
   let p=await ctx.newPage();
   p.setDefaultTimeout(7500);
   p.on('pageerror',e=>{errors.push(String(e));console.error(e.message)});
   p.on('websocket',ws=>ws.on('framesent',e=>ops.push(JSON.parse(e.payload).op)));
   await p.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
   if(login){
     const result=await p.request.post(base+'api/accounts/register',{headers:{Origin:base.slice(0,-1)},data:{name:'ResumeQA',email:'qa'+Date.now()+'@example.invalid',password:require('node:crypto').randomUUID()}});
     assert.equal(result.status(),200);
   }
   await p.goto(base);
   await p.waitForFunction(()=>window.KarmaAccounts?.ready());
   return p;
 }
 const current=p=>p.evaluate(()=>TrojkeOnline.getRoom());
 async function board(p){
    await p.waitForFunction(()=>TrojkeOnline.getRoom()?.phase==='playing'&&document.querySelector('#onlineGame.on'));
    return current(p);
 }
 try{
   let p=await page(null,true);
   await p.evaluate(()=>TrojkeDemo.newGame({mode:'stake',stake:100}));
   const start=await board(p);
   const wallet=await p.evaluate(()=>KarmaAccounts.get().wallet);
   assert.equal(wallet.bank,24900);
   await p.reload();
   let restored=await board(p);
   assert.equal(start.matchId,restored.matchId);
   assert.equal(start.deadline,restored.deadline);
   assert.deepEqual(start.players[0].hand,restored.players[0].hand);
   const ctx=p.context();
   await p.evaluate(k=>localStorage.removeItem(k),key);
   await p.close();p=await page(ctx);
   restored=await board(p);
   assert.equal(start.matchId,restored.matchId);
   assert.deepEqual(wallet,await p.evaluate(()=>KarmaAccounts.get().wallet));
   assert.equal(ops.filter(x=>x==='solo').length,1);
   console.log('PASS signed bot reload, close/reopen without room storage, same hand, deadline and single stake');
   await p.evaluate(()=>TrojkeOnline.leave(true));
   await p.reload();
   await p.waitForFunction(()=>KarmaAccounts.ready());
   assert.equal(await current(p),null);
   await p.evaluate(()=>TrojkeDemo.newGame({mode:'free'}));
   assert.notEqual((await board(p)).matchId,start.matchId);
   await p.evaluate(()=>TrojkeOnline.leave(true));
   console.log('PASS explicit exit stays in menu, new match starts');
   const h=await page(),j=await page();
   await h.evaluate(()=>{TrojkeOnline.open();document.getElementById('onlineSeats').value='2';TrojkeOnline.create()});
   await h.waitForFunction(()=>TrojkeOnline.getRoom()?.code);
   const code=(await current(h)).code;
   await j.evaluate(c=>{TrojkeOnline.open();TrojkeOnline.join(c)},code);
   await j.waitForFunction(()=>TrojkeOnline.getRoom()?.players.length===2);
   await j.reload();
   await j.waitForFunction(()=>TrojkeOnline.getRoom()?.phase==='lobby');
   await j.evaluate(()=>document.querySelector('[data-online=toggleReady]').click());
   await h.waitForFunction(()=>TrojkeOnline.getRoom().players.length===2&&TrojkeOnline.getRoom().players.every(p=>p.ready));
   await h.evaluate(()=>document.querySelector('[data-online=start]').click());
   const before=await board(j);
   await j.reload();
   const after=await board(j);
   assert.equal(after.you,before.you);
   assert.deepEqual(after.players[1].hand,before.players[1].hand);
   assert(!('hand' in after.players[0]));
   assert.equal(before.matchId,after.matchId);
   await h.evaluate(()=>TrojkeOnline.leave(true));
   await j.waitForFunction(()=>TrojkeOnline.getRoom()?.phase==='finished');
   await j.reload();await j.waitForFunction(()=>KarmaAccounts.ready());
   assert.equal(await current(j),null);
   console.log('PASS guest online lobby and match resume, hidden hands, finished match stays closed');
   const g=await page();
   await g.evaluate(()=>TrojkeDemo.newGame({mode:'stake',stake:100}));
   const local=await g.evaluate(()=>[TrojkeDemo.getState(),TrojkeDemo.getWallet()]);
   await g.reload();
   await g.waitForFunction(()=>document.querySelector('#game.on')&&TrojkeDemo.getState());
   assert.deepEqual(await g.evaluate(()=>[TrojkeDemo.getState(),TrojkeDemo.getWallet()]),local);
   console.log('PASS local guest same 52 cards, turn and wallet');
   assert.deepEqual(errors,[]);
 }catch(e){console.error(ops);throw e}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
