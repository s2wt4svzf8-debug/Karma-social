const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const read=p=>fs.readFileSync('public/'+p,'utf8');
const game=read('game.js'),pages=[];
const ctx={playerProfile:{},cxText:t=>t,quickPage:(title,html,back)=>pages.push({title,html,back}),
  modeCard:(id,glyph,style,title,desc)=>'<button id="'+id+'">'+title+' '+desc+'</button>',saveProfile(){}};
vm.runInNewContext(game.slice(game.indexOf('  const cupNames='),game.indexOf('  function seriesPage(kind)')),ctx);
ctx.eventsPage();
for(const id of ['Weekly','Duo','Express','Chaos','Knockout'])assert.ok(pages[0].html.includes('id="event'+id+'"'));
for(const k of ['duo','express','chaos']){
 ctx.cupPage(k);
 assert.equal(pages.at(-1).back,'eventsBack');
 for(const id of ['cupBots','cupFriends'])assert.ok(pages.at(-1).html.includes('id="'+id+'"'));
 for(const won of [true,false,true])ctx.localCup(k,won);
 assert.equal(ctx.playerProfile.cups[k].status,'won');
 assert.equal(ctx.playerProfile.cupTitles[k],1);
 ctx.localCup(k,false,true);
 assert.equal(ctx.playerProfile.cups[k].score.join(','),'0,2');
 ctx.localCup(k,true);
 ctx.cupPage(k);
 assert.ok(pages.at(-1).html.includes('1 : 0'));
}
for(const file of fs.readdirSync('public').filter(n=>/^info-.*\.html$/.test(n))){
 const html=read(file);
 assert.ok(html.includes('data-guide-back href="/"')&&html.includes('data-guide-exit href="/"'));
 assert.ok(!html.includes('target="_blank"'));
}
assert.ok(!read('index.html').includes('target="_blank"'));
assert.ok(read('sw.js').includes(process.argv[2]||'karma-v1600'));
console.log('PASS guest series, menu, internal guides and cache version');
const refill={opts:{refill:false},gameConfig:{event:'duo'},g:{deck:[1,2,3]},sort(){},window:{}};
vm.runInNewContext(game.slice(game.indexOf('  function replenish('),game.indexOf('  function drop(')),refill);
const seat={hand:[]};
refill.replenish(seat);
assert.equal(seat.hand.length,3);
assert.equal(refill.opts.refill,false);
refill.gameConfig.event=undefined;
refill.g.deck=[1,2,3];seat.hand=[];
refill.replenish(seat);
assert.equal(seat.hand.length,0);
console.log('PASS guest cup overrides disabled refills without altering preferences');
