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
const tradeCourse = Motion.course([{x:560,y:180},{x:340,y:480}]);
const pirateLane = Motion.intercept(tradeCourse,[]);
const pose = (orders,ms,still=false)=>Motion.encounter(tradeCourse,pirateLane,orders,3,ms,4500,still);
const separation = p => {
  const ours=Motion.sample(tradeCourse,p.ours/tradeCourse.length), pirates=Motion.sample(pirateLane,p.pirates/pirateLane.length);
  return Math.hypot(ours.x-pirates.x,ours.y-pirates.y);
};
assert.ok(separation(pose('run',4500)) > separation(pose('run',0)));
assert.ok(separation(pose('fight',4500))<1e-7,'the lead ships meet exactly at the route midpoint');
assert.equal(pose('fight',0).contact,false);
assert.equal(pose('fight',4000).contact,true);
assert.equal(pose('run',4500).contact,false);
assert.deepEqual(pose('run',0,true),pose('run',4500));
assert.equal(pose(null,0).pirates,pose(null,4500).pirates,'unknown orders keep a neutral composition');
assert.equal(pose('fight',0).opacity,0);
assert.equal(pose('fight',800).opacity,1);
const history = new Director(()=>{},()=>0);
history.battle({...report,id:'historic',ships:[{name:'Before',type:'junk',hull0:100,hull1:10,max:100,lost:false}]},
  {pid:'p1',turn:8,focus:{ships:[{type:'clipper',hull:5}]}},{},true);
history.tick();
assert.equal(history.current.focus.ships[0].hull,100,'historic approaches use the recorded pre-battle fleet');
assert.equal(history.current.orders,'run');
history.skip();
assert.equal(history.current.kind,'reckoning','a clean escape proceeds directly from the chart to the result');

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

const fs = require('node:fs'), vm = require('node:vm');
const table = fs.readFileSync(require.resolve('../web/table.js'),'utf8');
const captions = {};
const labelContext = vm.createContext({document:{getElementById:()=>({})},
  update:(id,html)=>{captions[id]=html;}, esc:String, TableDetails:details,
  scene:{kind:'pirate-approach',report,focus:{firm:'House Bombay',ships:[{type:'junk'}]}}});
vm.runInContext(table.slice(table.indexOf('function fleetLabels('),table.indexOf('function animatePirates(')),labelContext);
labelContext.fleetLabels(true,{manifest:{ships:3}});
assert.match(captions['hv-fleet-labels'],/House Bombay<\/strong><span>1 ship<\/span>/,
  'approach counts the fleet after intervening losses, not the departure manifest');
