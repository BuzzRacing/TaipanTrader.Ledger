const assert = require('node:assert/strict');
const Director = require('../web/table-director.js');
let now = 100000, shown = [];
const d = new Director(s => shown.push(s), () => now);
const feed = (events=[], extra={}) => ({game_id:'one', events, state:{turn:1,phase:'port',news:[]},focus:{id:'p1',port:'hongkong',jail:{jail:null,plea:null}},...extra});
d.ingest(feed([{n:1,type:'buy',pid:'p1',text:'Old receipt'}]));
assert.equal(d.current, null, 'opening the screen must not replay receipts or show a false jail');
for(let i=0;i<5;i++)d.tick();
assert.equal(shown.length,0,'idle polling must not reset the host voice');
d.ingest(feed([{n:2,type:'buy',pid:'p1',text:'Bought tea.',cash:[1000,500]}]));
assert.equal(d.current.type,'buy'); assert.deepEqual(d.current.cash,[1000,500]);
d.ingest(feed([{n:2,type:'buy',pid:'p1',text:'Bought tea.'}]));
assert.equal(d.queue.length,0,'the same journal event is shown once');
d.ingest(feed([], {focus:{id:'p1',port:'hongkong',storm:{id:1,turn:1,band:'heavy'}}}));
assert.equal(d.current.kind,'storm','a storm interrupts routine trade');
d.pause(); const count=shown.length; now+=50000; d.tick();
assert.equal(shown.length,count,'paused presentation must hold its scene');
d.pause(); d.board(); assert.equal(d.current,null);
d.ingest({...feed([{n:1,type:'sell',text:'Earlier game'}]),game_id:'two'});
assert.equal(d.current,null,'a new game seeds its own monotonic cursor');
now+=1;
d.ingest({...feed([], {focus:{id:'p1',port:'singapore'}}),game_id:'two'});
assert.equal(d.current,null,'a changed port alone must not invent a voyage');

const travel = new Director(s => {}, () => now);
travel.ingest(feed());
const events = [
  {n:1,type:'sailed',pid:'p1',turn:2,origin:'hongkong',dest:'singapore',focus:{id:'p1',port:'hongkong',worth:100},bridge:{text:'Orders sealed.'},narration:{text:'Under sail.'}},
  {n:2,type:'storm_report',pid:'p1',turn:2,report:{id:2,turn:2,lines:{open:'storm.open.heavy.0'}},focus:{id:'p1',worth:90}},
  {n:3,type:'arrived',pid:'p1',turn:2,port:'singapore',welcome:'Welcome ashore.',bridge:{text:'Landfall.'}},
  {n:4,type:'customs_open',pid:'p1',turn:2,report:{port:'singapore',turn:2,status:'declare',welcome:'Your papers.',officer:'officer_singapore'}},
  {n:5,type:'customs_declare',pid:'p1',turn:2,text:'Settled.',report:{port:'singapore',turn:2,status:'verdict',result:{tax:10,lines:[]}},bridge:{text:'Papers settled.'}}
];
travel.ingest(feed(events,{focus:{id:'p1',port:'singapore',worth:80}}));
const sequence=[];
while(travel.current){sequence.push(travel.current);travel.skip();}
assert.deepEqual(sequence.map(s=>s.kind),['departure','voyage','storm','reckoning','landfall','arrival','customs','customs','reckoning','return']);
assert.equal(sequence[0].focus.worth,100,'departure retains its own financial snapshot');
assert.equal(sequence[2].focus.worth,90,'storm retains its own financial snapshot');
travel.ingest(feed(events));
assert.equal(travel.current,null,'polling completed events must not replay them');

const battle = new Director(()=>{},()=>now);
battle.ingest(feed());
battle.ingest(feed([{n:1,type:'battle_result',pid:'p1',report:{id:'fight1',outcome:'won',beat:{frames:[{say:'Fire!',foe:'Come closer.',foe_by:'liyuen',mood:'angry'}]}}}]));
assert.equal(battle.current.who,'bosun'); assert.equal(battle.current.side,'left');
battle.skip(); assert.equal(battle.current.who,'liyuen'); assert.equal(battle.current.side,'right');
battle.skip(); assert.equal(battle.current.kind,'reckoning');
battle.skip(); assert.equal(battle.current,null);
console.log('Table director: cursor, chronology, frozen snapshots, duets, reckoning, pause and reset passed');

const received = [];
const live = new Director(s => { if (s) received.push(s); }, () => now);
const page = (from, through, events=[], more=false) => ({
  ...feed(events), level:'open', delivery:{from, through, latest:through, more, gap:false}
});
const voyage = n => ({n, at:1, type:'sailed', pid:'p1', origin:'hongkong', dest:'singapore', visit:{port:'hongkong'}});
const storm = n => ({n, at:1, type:'storm_report', pid:'p1', turn:n, report:{id:n,turn:n}});

const lossReplay = new Director(()=>{}, () => now);
lossReplay.ingest(page(0,2,[voyage(1),{n:2,type:'ship_lost',pid:'p1',text:'Hard Ram was sunk.'}],true));
const survivingLine = {c:'bosun',text:'Hold course.'};
const lossReport = {
  id:'loss', kind:'pirates', outcome:'broke_off', ships:[{name:'Hard Ram',lost:true},{name:'Silver Fern',lost:false,hull1:12}],
  beat:{frames:[
    {moment:'ship_lost',say:'Hard Ram was sunk.',foe:'One ship fewer.',foe_by:'liyuen'},
    {moment:'we_are_hit',say:'Hold course.'}
  ]}
};
lossReplay.ingest(page(2,3,[{n:3,type:'battle_result',pid:'p1',report:lossReport,
  voice:{battle:{loss:[{c:'bosun'},survivingLine]}}}]));
const lossScenes=[];
while(lossReplay.current){lossScenes.push(lossReplay.current);lossReplay.skip();}
assert.deepEqual(lossScenes.map(s=>s.kind),['port-visit','voyage','pirate-approach','battle','reckoning','battle-aftermath','battle-homeward']);
assert.deepEqual(lossScenes.find(s=>s.kind==='battle').clips,[survivingLine]);
assert.equal(lossScenes.find(s=>s.kind==='reckoning').report.ships[0].name,'Hard Ram');
assert.equal(lossReplay.checkpoint(),3);

live.ingest(page(0,0));
live.ingest(page(0,1,[voyage(1)]));
assert.equal(live.current.duration,5000);
assert.equal(live.current.kind,'port-visit');
now+=4999; live.tick();
assert.equal(received.length,1,'the full five seconds are held');
live.visibility(true);
live.pause();
now+=300000; live.tick();
live.visibility(false);
assert.equal(received.length,1,'unhiding preserves a manual pause');
live.pause();
now+=1; live.tick();
assert.equal(live.current.kind,'departure');
live.skip();
assert.equal(live.current.kind,'voyage');
assert.equal(live.current.duration,6500,'the voyage keeps its configured travel hold');
assert.equal(live.checkpoint(),0,'a reload recovers the incomplete journal group');

for (const months of [20,120,240]) {
  const shown = [];
  const screen = new Director(s => { if (s) shown.push(s); }, () => now);
  screen.ingest(page(0,0));
  screen.ingest(page(0,2,[voyage(1),storm(2)],true));
  assert.equal(screen.current,null,'wait for all reconnect pages before staging a scene');
  const events = [];
  for (let n=3; n<=months*2; n+=2) events.push(voyage(n),storm(n+1));
  screen.ingest(page(2,months*2,events));
  assert.equal(screen.catchUp,2);
  assert.ok(screen.current.fast);
  for (let i=0; screen.current && i<months*6; i++) { now+=5000; screen.tick(); }
  assert.equal(screen.current,null,'catch-up drains after the burst');
  assert.equal(shown.filter(s=>s.kind==='port-visit').length,months);
  assert.equal(shown.filter(s=>s.kind==='storm').length,months);
  assert.equal(screen.checkpoint(),months*2);
  screen.ingest(page(months*2,months*2,[voyage(1)]));
  assert.equal(screen.current,null,'overlapping events do not replay');
}

const legendReport = {id:1, chapter_id:'one', node:'choice', step:1,
  teller:'narrator', beats:[{who:'narrator', text:'The road home.'}]};
const story = new Director(()=>{}, () => now);
story.ingest({...page(0,1,[{n:1,type:'legend_story',pid:'p1',report:legendReport}]),
  focus:{id:'p1',port:'hongkong',legend:legendReport}});
assert.equal(story.current.kind,'legend');
assert.equal(story.queue.length,0,'the live Legend snapshot does not duplicate its journal segment');
story.skip();
assert.equal(story.checkpoint(),1);

{
  const shown = [];
  const screen = new Director(scene => { if (scene) shown.push(scene.kind); }, () => now);
  const year = (n, events = []) => ({game_id:'campaign',level:'open',campaign:{year:n},
    state:{phase:'port',turn:(n-1)*12},events});
  screen.ingest(year(19));
  assert.equal(screen.current,null,'opening a late campaign does not play a chapter');
  screen.ingest(year(20,[{n:1,type:'buy',pid:'p1'}]));
  assert.equal(screen.current.kind,'trade','the recorded event plays before the chapter');
  screen.skip();
  while (screen.current?.kind === 'host') screen.skip();
  assert.equal(screen.current.kind,'chapter');
  assert.equal(screen.current.year,20);
  screen.skip();
  screen.ingest(year(20));
  assert.equal(shown.filter(kind=>kind==='chapter').length,1);
}

for (const cadence of [30000,45000,70000,100000]) {
  let visits = 0, storms = 0;
  const screen = new Director(s => {
    if (s?.kind === 'port-visit') visits++;
    if (s?.kind === 'storm') storms++;
  }, () => now);
  screen.ingest(page(0,0));
  let cursor=0, maximum=0;
  for (let month=1; month<=120; month++) {
    const events = [voyage(cursor+1), {n:cursor+2,type:'arrived',pid:'p1',port:'singapore'}];
    if (month % 3 === 0) events.splice(1,0,storm(cursor+3));
    const ordered = events.map((event,i) => ({...event,n:cursor+i+1}));
    screen.ingest(page(cursor,cursor+ordered.length,ordered));
    cursor += ordered.length;
    maximum = Math.max(maximum, screen.queue.length);
    for (let ms=0; ms<cadence; ms+=200) { now+=200; screen.tick(); }
  }
  for (let i=0; screen.current && i<300; i++) { now+=5000; screen.tick(); }
  assert.equal(visits,120);
  assert.equal(storms,40);
  assert.ok(maximum < 20,'live cadence keeps the mixed queue bounded');
  assert.equal(screen.checkpoint(),cursor);
}
