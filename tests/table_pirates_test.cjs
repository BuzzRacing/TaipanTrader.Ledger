const assert=require('node:assert/strict'),Director=require('../web/table-director.js'),details=require('../web/table-details.js');
const d=new Director(()=>{},()=>1000), base={pid:'p1',turn:2};
const report={kind:'pirates',orders:'run',n:6,left:4,step:1};
d.battle(report,base,{});d.tick();
assert.equal(d.current.kind,'pirate-approach');
assert.equal(d.current.orders,'run');
assert.equal(details.pirates(d.current).count,6);
d.skip();assert.equal(d.current.kind,'battle');
assert.equal(details.pirates(d.current).count,4);
d.skip();d.battle({...report,step:2},base,{});d.tick();
assert.equal(d.current.kind,'battle','later rounds do not repeat approach');
assert.equal(details.pirates({kind:'voyage',report}),null);
assert.equal(details.pirates({kind:'battle',report:{kind:'lord',left:3}}).count,3);
assert.equal(details.pirates({kind:'battle',report:{kind:'customs'}}),null);
assert.equal(details.pirates({kind:'battle',report:{kind:'pirates',n:-3}}).count,null);
console.log('Pirates: confirmed encounters only, orders, counts and approach deduplication passed');

const Motion=require('../web/table-motion.js');
const separation = pose => Math.hypot(pose.ours.x-pose.pirates.x, pose.ours.y-pose.pirates.y);
assert.ok(separation(Motion.encounter('run',1)) > separation(Motion.encounter('run',0)));
assert.ok(separation(Motion.encounter('fight',1)) < separation(Motion.encounter('fight',0)));
assert.deepEqual(Motion.encounter('run',0,true),Motion.encounter('run',1));
assert.deepEqual(Motion.encounter(null,0),Motion.encounter(null,1),'unknown orders keep a neutral composition');
const history = new Director(()=>{},()=>0);
history.battle({...report,id:'historic',ships:[{name:'Before',type:'junk',hull0:100,hull1:10,max:100,lost:false}]},
  {pid:'p1',turn:8,focus:{ships:[{type:'clipper',hull:5}]}},{},true);
history.tick();
assert.equal(history.current.focus.ships[0].hull,100,'historic approaches use the recorded pre-battle fleet');
assert.equal(history.current.orders,'run');

const sequence = new Director(()=>{},()=>0);
const feed = events => ({game_id:'same',state:{turn:2,news:[]},focus:{id:'p1',port:'hongkong'},events});
sequence.ingest(feed([]));
sequence.ingest(feed([{n:1,type:'sailed',pid:'p1',turn:2,origin:'hongkong',dest:'singapore'},
  {n:2,type:'battle_result',pid:'p1',turn:2,port:'singapore',report:{...report,id:'half'}}]));
sequence.skip();
assert.equal(sequence.current.kind,'voyage');
assert.equal(sequence.voyageEndpoint(sequence.current),.5);
assert.equal(sequence.voyageEndpoint({sequence:'another voyage'}),1);
sequence.skip();
assert.equal(sequence.current.kind,'pirate-approach');
assert.deepEqual(sequence.current.encounterRoute,{from:'hongkong',to:'singapore',voyage:'voyage:1'});

const admiral = new Director(()=>{},()=>0);
admiral.ingest(feed([]));
admiral.ingest(feed([{n:1,type:'sailed',pid:'p1',turn:2,origin:'hongkong',dest:'singapore'},
  {n:2,type:'battle_result',pid:'p1',turn:2,port:'singapore',report:{...report,id:'admiral',kind:'lord',outcome:'broke_off'}}]));
admiral.skip();
assert.equal(admiral.voyageEndpoint(admiral.current),.5);
admiral.skip();
assert.equal(admiral.current.kind,'pirate-approach');
assert.equal(admiral.current.report.kind,'lord');
