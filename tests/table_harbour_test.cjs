const assert = require('node:assert/strict');
const Harbour = require('../web/table-harbour.js');
const Details = require('../web/table-details.js');
const layouts = require('../web/assets/table/harbours.json');
assert.equal(Harbour.validate(layouts), layouts);
assert.throws(() => Harbour.validate({ports:{hongkong:{mediaId:'a',width:100,height:100,anchors:{}}}}));
const invalid = structuredClone(layouts);
invalid.ports.hongkong.anchors.dock[0] = Infinity;
assert.throws(() => Harbour.validate(invalid));
const report = {buy:{tea:20},sell:{silk:10},bank:[100,200],bank_moves:{deposit:25,withdraw:5},
  dues:30,counts:{repair:1,ship:1}};
const scene = {port:'hongkong',kind:'port-visit',report,duration:5000,focus:{ships:[{type:'junk'}]}};
const before = JSON.stringify(scene);
const plan = Harbour.plan(scene,layouts);
assert.equal(plan.actions.length,7);
assert.equal(JSON.stringify(scene),before);
const singapore = Harbour.plan({...scene,port:'singapore'},layouts);
assert.equal(singapore.layout,layouts.ports.singapore);
assert.equal(singapore.actions.length,7);
assert.match(Harbour.markup(singapore,{u:'/singapore.webp'},String,'Singapore'), /aria-label="Singapore harbour"/);
assert.deepEqual(Object.keys(layouts.ports).sort(),
  ['bangkok','batavia','calcutta','foochow','hongkong','manila','nagasaki','saigon','shanghai','singapore']);
assert.equal(new Set(Object.values(layouts.ports).map(layout => layout.mediaId)).size,10);
for (const [port, layout] of Object.entries(layouts.ports)) {
  const visit = Harbour.plan({...scene,port},layouts);
  const arrival = Harbour.plan({...scene,port,kind:'arrival'},layouts);
  assert.equal(visit.layout,layout);
  assert.equal(visit.actions.length,7);
  assert.equal(arrival.arriving,true);
  assert.equal(arrival.layout,layout);
}
assert.equal(Harbour.plan({...scene,port:'unknown'},layouts),null,'ports without a harbour layout keep their existing scene');
assert.equal(Harbour.plan({...scene,kind:'storm'},layouts),null);
assert.equal(Harbour.plan({...scene,report:{bank:[100,200],counts:{bank:1}}},layouts).actions.length,0,
  'bank balance changes alone cannot imply a deposit');
assert.equal(Harbour.plan({...scene,report:{buy:{tea:-1},dues:NaN,counts:{repair:0}}},layouts).actions.length,0);
assert.equal(Harbour.plan({...scene,report:{buy:[20]}},layouts).actions.length,0);
assert.equal(Harbour.plan({...scene,focus:{ships:[null]}},layouts).ships,0);
const cargo = plan.actions.find(a => a.label === 'Cargo bought');
assert.equal(cargo.from,'warehouse'); assert.equal(cargo.to,'dock');
const start = Harbour.position(cargo,plan.layout,0,5000);
const end = Harbour.position(cargo,plan.layout,5000,5000);
assert.deepEqual([start.x,start.y],plan.layout.anchors.warehouse);
assert.deepEqual([end.x,end.y],plan.layout.anchors.dock);
assert.equal(end.opacity,0,'one finite transfer, including during Linger');
assert.equal(Harbour.position(cargo,plan.layout,0,5000,0,true).opacity,0);
for (const type of ['buy','sell']) {
  const receipt = {kind:'trade',port:'hongkong',type,good:'tea',qty:20,total:300};
  const action = Harbour.plan(receipt,layouts,Details.activity(receipt)).actions[0];
  assert.equal(action.to,type === 'buy' ? 'dock' : 'warehouse');
}
assert.equal(Harbour.plan({kind:'customs',port:'hongkong',report:{status:'declare'}},layouts).actions[0].from,'customs');
assert.equal(Harbour.plan({...scene,kind:'arrival'},layouts).arriving,true);
assert.equal(Harbour.plan({...scene,focus:{}},layouts).ships,0);

const fs = require('node:fs'), vm = require('node:vm');
const source = fs.readFileSync(require.resolve('../web/table.js'),'utf8');
const warnings = [];
const stage = {hidden:false};
const classes = {};
const ctx = vm.createContext({
  document:{getElementById:()=>stage},
  TableHarbour:Harbour, TableDetails:Details, scene, harbourLayouts:layouts,
  harbourPlan:null, harbourWarning:'', unavailableHarbourArt:new Set(),
  Media:{items:()=>[]}, app:{classList:{toggle:(key,value)=>{classes[key]=value;},remove(){}}},
  console:{warn:(...args)=>warnings.push(args)}, chartViewport:null
});
vm.runInContext(source.slice(source.indexOf('function renderHarbour('),source.indexOf('const figureStates =')),ctx);
ctx.renderHarbour({});
assert.equal(stage.hidden,true,'a painting filtered out by the media library keeps the chart');
assert.equal(classes['is-harbour'],false);
ctx.renderHarbour({});
assert.equal(warnings.length,1,'missing-art diagnostics do not repeat every poll');
ctx.unavailableHarbourArt.add('/broken.webp');
ctx.Media.items = () => [{id:layouts.ports.hongkong.mediaId,t:'image',u:'/broken.webp'}];
const broken = {backdrop:{u:'/broken.webp'}};
ctx.renderHarbour(broken);
assert.equal(stage.hidden,true,'a broken image restores the sea chart');
assert.equal(broken.backdrop,null,'the fallback does not reuse the broken image as its background');
console.log('Harbours: all ten layouts, recorded actions, directional transfers and missing-art fallback passed');
