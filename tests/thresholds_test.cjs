const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('web/thresholds.js','utf8');
const mediaSource = fs.readFileSync('web/media.js','utf8');
const esc = s => String(s ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const t = (key,vars={})=>key+Object.values(vars).join('|');
/* The pre-game screens draw from the library this screen was sent (Media), like every game screen. */
const ADULT = {family:false,rules:{defaults:{},subjects:{}},options:{},fallback:{persona:'portrait'},items:{
  persona:{taxlady:[{id:'tl1',t:'image',u:'/tl-plain.webp',r:['portrait'],g:[],w:1},
                    {id:'tl2',t:'image',u:'/tl-desk.webp',r:['portrait'],g:['registration'],w:1},
                    {id:'tl3',t:'video',u:'/tl-desk.mp4',r:['portrait'],g:['registration'],w:1}],
           gamemaster:[{id:'gm1',t:'image',u:'/gm.webp',r:['portrait'],g:[],w:1}]},
  captain:{c1:[{id:'c1',t:'image',u:'/captain.webp',r:[],g:[],w:1}]},
  house:{h1:[{id:'h1',t:'image',u:'/crest.webp',r:[],g:[],w:1}]},
  brand:{page_bg:[{id:'bg',t:'image',u:'/bg.webp',r:[],g:[],w:1}]},
  scene:{waters_hard:[{id:'wh',t:'image',u:'/waters-hard.webp',r:['background'],g:[],w:1}]}}};
const FAMILY = {...ADULT,family:true,items:{...ADULT.items,
  persona:{taxlady:[{id:'tl1',t:'image',u:'/tl-plain.webp',r:['portrait'],g:[],w:1}]}}};
async function fixture({fail=false,bookOk=true,imagesOnly=false}={}) {
  const requests=[];
  const p={id:'p1',name:'Anne',firm:'House',worth:-1000,rank:'Trader',portrait:'/adult.webp',crest:'/adult-crest.webp',host:true};
  const store={seatrader_images_only:imagesOnly?'1':null};
  const ctx={S:{cfg:1,game_id:'g1',phase:'lobby',me:null,players:[p],join_url:'http://test'},D:{brand:{title_a:'Crimson',currency:'$'},lengths:[5,10]},VS:{cast:{taxlady:{name:'Evelyn',title:'Registrar',portrait:'/adult.webp'}}},CAPS:{typed:false,captains:[]},ui:{},console:{error(){}},esc,t,te:(k,v)=>esc(t(k,v)),th:t,capInitials:s=>String(s).slice(0,2),brandName:b=>b.title_a,btn:(label,action,data,cls,disabled)=>`<button data-act="${action}" ${disabled?'disabled':''}>${label}</button>`,captainPicker:()=>'',input:()=>'',money:n=>'$'+n,newGameControl:()=>'',Certificate:{},Ceremony:{story:()=>''},render:()=>{},
    document:{querySelectorAll:()=>[],createElement:()=>({}),head:{appendChild(){}}},window:{addEventListener(){}},setInterval:()=>0,
    localStorage:{getItem:k=>store[k]??null,setItem(k,v){store[k]=v;},removeItem(k){store[k]=null;}},
    fetch:async url=>{
    requests.push(url);
    if(fail)throw Error('offline');
    const data=url==='/api/captains'?{ok:true,captains:[{cid:'c1',name:'Anne',portrait:'/captain.webp',houses:[{hid:'h1',name:'House',image:'/crest.webp'}]}]}:{ok:bookOk,game:'g1',houses:[{id:'p1',voyages:3,won:0,trades:2,best_sale:null}],honours:[]};
    return {ok:true,json:async()=>data};
  }};
  vm.createContext(ctx);vm.runInContext(mediaSource+'\n'+fs.readFileSync('web/waters.js','utf8')+'\n'+source+'\nglobalThis.api=Thresholds;globalThis.M=Media;',ctx);
  ctx.M.setup(ADULT);
  const settle=()=>new Promise(r=>setImmediate(r));
  return {ctx,requests,settle};
}
(async()=>{
  const f=await fixture();
  let join=f.ctx.api.join();
  assert(/tl-desk\.(webp|mp4)/.test(join),'Registration shows her registration-tagged pictures');
  assert(!join.includes('/tl-plain.webp'),'an untagged picture stays off Registration while a tagged one may show');
  assert(join.includes('/bg.webp'));
  await f.settle();
  join=f.ctx.api.join();
  assert(join.includes('/captain.webp'),'the roster face comes from the library');
  assert(!join.includes('/adult.webp'),'a seat picture outside this screen\'s library never shows');
  assert(!f.requests.some(u=>u.includes('/api/info')),'no private catalog: the screen uses the one the game uses');
  // Images only (Options): the clip is left out and the tagged still shows.
  const still=await fixture({imagesOnly:true});
  for(let i=0;i<20;i++){const j=still.ctx.api.join();assert(!j.includes('.mp4'));assert(j.includes('/tl-desk.webp'));}
  // Family-friendly screen: the server sent no tagged (NSFW) items, so she falls back to what may show.
  f.ctx.M.setup(FAMILY);
  join=f.ctx.api.join();
  assert(join.includes('/tl-plain.webp')&&!join.includes('tl-desk'));
  f.ctx.M.setup(ADULT);
  f.ctx.S.me=f.ctx.S.players[0];f.ctx.S.years=5;
  assert(!f.ctx.api.lobby().includes('data-act="start" disabled'));
  assert(f.ctx.api.lobby().includes('/gm.webp'));
  // The waters (9 Dec 2026): three level cards beside the length, the current one pressed, its picture behind it.
  f.ctx.S.difficulty={key:'hard',name:'Typhoon season'};
  const lob=f.ctx.api.lobby();
  assert.equal((lob.match(/data-act="waters"/g)||[]).length,3,'three level cards');
  assert(/data-act="waters" data-key="hard" aria-pressed="true"/.test(lob),'the current level is pressed');
  assert(/data-act="waters" data-key="easy" aria-pressed="false"/.test(lob));
  assert(!/data-act="waters"[^>]*disabled/.test(lob),'the host can choose before the start');
  assert(lob.includes('/waters-hard.webp'),'the level card shows its picture');
  assert(lob.includes('waters-mark waters-hard'),'the summary shows the level mark');
  f.ctx.S.start_at=1;
  assert.equal((f.ctx.api.lobby().match(/data-act="waters"[^>]*disabled/g)||[]).length,3,'locked once the start is called');
  f.ctx.S.start_at=null;
  f.ctx.S.me={...f.ctx.S.me,host:false};
  assert.equal((f.ctx.api.lobby().match(/data-act="waters"[^>]*disabled/g)||[]).length,3,'a guest only sees the level');
  assert(!f.ctx.api.lobby().includes('data-act="start"'));
  assert(f.ctx.api.lobby().includes('disabled'));
  f.ctx.S.phase='ended';f.ctx.S.players.push({...f.ctx.S.players[0],id:'p2',name:'Mary',firm:'Other'});
  const end=f.ctx.api.end();
  assert(end.includes('threshold.tied'));
  assert.equal((end.match(/class="place">1</g)||[]).length,2);
  assert(end.includes('$-1000'));
  assert(end.includes('/crest.webp'));
  await f.settle();
  assert(f.ctx.api.end().includes('fin.f.trades'));
  f.ctx.S.game_id='g2';
  assert(!f.ctx.api.end().includes('fin.f.passages'));
  const offline=await fixture({fail:true});offline.ctx.api.join();await offline.settle();
  offline.ctx.api.join();await offline.settle();
  assert.equal(offline.requests.length,1,'A failed captain list must not request forever');
  assert(offline.ctx.api.join().includes('art-placeholder'),'no face: initials');
  console.log('PASS shared library on the pre-game screens, registration tag, images only, family screen, host permissions, ties, negative worth, missing best sale, stale game summaries and bounded error retry');
})().catch(e=>{console.error(e);process.exitCode=1});
