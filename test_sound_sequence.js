const fs=require('fs'),vm=require('vm'),assert=require('assert');
let sounds=[],events={},count=0,ctx;
class Audio{constructor(){ctx=this;this.state='running';this.currentTime=1;this.destination={};this.sampleRate=44100;}createBuffer(ch,n,sr){const data=new Float32Array(n);return{getChannelData(){return data}}}createBufferSource(){return{buffer:null,connect(){},disconnect(){},start(at){sounds.push({data:this.buffer.getChannelData(0),at})},stop(){this.onended?.()}}}createGain(){return{gain:{},connect(){},disconnect(){}}}}
const env={window:{AudioContext:Audio},document:{hidden:false,addEventListener(e,fn){events[e]=fn},querySelectorAll(){return []},getElementById(){return null}},navigator:{},localStorage:{getItem(){return null},setItem(){}}};vm.runInNewContext(fs.readFileSync('public/experience.js','utf8'),env);const x=env.window.KarmaExperience;events.pointerdown();
function ok(v,n){assert(v,n);count++;console.log('PASS',n)}
const kinds=['card','deal','pickup','draw','flip','group','group2','group4','burn','select','two','three','ten','win','lose'];let samples={};for(const k of kinds){x.silence();x.play(k);samples[k]=sounds.at(-1).data;}
ok(sounds.length===kinds.length,'Every card sound produces PCM');ok(sounds.every(s=>s.data.every(Number.isFinite)&&s.data.some(v=>Math.abs(v)>.05)&&s.data.every(v=>Math.abs(v)<=.421)),'All samples finite, audible, no clipping');
ok(samples.card.length<44100*.09,'Single discard has one short impact');
ok(samples.deal.length>samples.card.length*3,'Deal is a distinct longer swish sequence');
ok(samples.draw.length>samples.card.length&&Math.max(...samples.draw.map(Math.abs))>=.30,'Draw has a separate clearly audible friction sample');
ok(samples.group2.length<samples.group.length&&samples.group.length<samples.group4.length,'Group length follows card count');
ok(x.discardKind('3',1)==='three'&&x.discardKind('10',2)==='group2'&&x.discardKind('A',4)==='group4','Correct group mapping including special ranks');
function reset(){x.silence();ctx.currentTime+=3;}
let prev={matchId:'abc',phase:'playing',moves:0,turn:0,you:0,deckCount:20,pile:[]};let n=sounds.length;reset();x.online(null,prev);ok(sounds.length===n+1&&sounds.at(-1).data.length===samples.deal.length,'Opening plays only deal');n=sounds.length;x.online(prev,prev);ok(sounds.length===n,'Repeated opening state silent');
reset();let next={...prev,moves:1,deckCount:19,pile:[{r:'K'}],lastCards:[{r:'K'}],soundEvents:['card','card','draw','draw']};x.online(prev,next);ok(sounds.length===n+1,'Duplicate flags produce only one draw and no table impact');let a=sounds.slice(-1);ok(a[0].data.length===samples.draw.length,'Refill uses existing distinct draw sample');ok(a[0].at>=ctx.currentTime+.33,'Draw occurs after card flight');ok(a[0].data.every(Number.isFinite),'Draw PCM finite');n=sounds.length;x.online(next,next);ok(sounds.length===n,'Duplicate state silent');
reset();let three={...next,moves:2,deckCount:18,pile:[],lastCards:[{r:'3'}],soundEvents:['three','pickup','draw']};x.online(next,three);ok(sounds.length===n+2,'Trejke pickup and draw audible without impact');a=sounds.slice(-2);ok(a.every((s,i)=>i===0||s.at>=a[i-1].at+a[i-1].data.length/44100+.02),'Trejke sounds do not overlap');n=sounds.length;
reset();let legacy={...three,moves:3,deckCount:17,lastCards:[{r:'K'}],pile:[{r:'K'}]};delete legacy.soundEvents;x.online(three,legacy);ok(sounds.length===n+1&&sounds.at(-1).data.length===samples.draw.length,'Older server deck decrease produces only draw');n=sounds.length;
reset();let timeout={...legacy,moves:4,deckCount:16,lastCards:[],pile:[],soundEvents:[]};x.online(legacy,timeout);ok(sounds.length===n+1&&sounds.at(-1).data.length===samples.draw.length,'Deck-only move produces no phantom throw');n=sounds.length;
reset();let fin={...timeout,moves:5,phase:'finished',order:[0,1],lastCards:[{r:'10'}],soundEvents:['ten','burn']};x.online(timeout,fin);ok(sounds.length===n+2,'Final discard and actual burn, no result sound');n=sounds.length;x.online(fin,fin);ok(sounds.length===n,'Repeated finish silent');
reset();let resume={...prev,matchId:'restored',moves:0};x.online(null,resume,true);ok(sounds.length===n,'Restored zero-move game does not deal again');let skip={...resume,moves:4,lastCards:[{r:'K'}],soundEvents:['card']};x.online(resume,skip);ok(sounds.length===n,'Missed history not replayed as one move');let stale={...skip,moves:2};x.online(skip,stale);x.online(stale,skip);ok(sounds.length===n,'Out-of-order state cannot replay a move');
for(const count of [2,3,4]){
 reset();
 const move={...skip,moves:5,matchId:'multi'+count,deckCount:20-count,lastCards:Array.from({length:count},()=>({r:'Q'})),soundEvents:['group','draw']};
 const before={...skip,matchId:move.matchId,deckCount:20};
 x.online(null,before,true);x.online(before,move);
 ok(sounds.length===n+1,'Only refill sound after '+count+'-card group');n=sounds.length;
}
x.set({sound:false});reset();x.online(skip,{...skip,moves:5,lastCards:[{r:'K'}],soundEvents:['card','draw']});ok(sounds.length===n,'Mute applies to full sequence');console.log('ALL PASSED',count);
