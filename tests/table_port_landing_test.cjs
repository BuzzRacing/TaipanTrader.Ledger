const assert = require('node:assert/strict');
const Landing = require('../web/table-port-landing.js');
const Harbour = require('../web/table-harbour.js');
const layouts = require('../web/assets/table/harbours.json').ports;

const data = {goods:{tea:{name:'Tea'}}, ships:{clipper:{name:'Clipper'}}, ports:{singapore:{name:'Singapore'}}};
const money = value => '$' + value.toLocaleString('en-US');
const focus = {port:'hongkong', ships:[{type:'clipper'}]};

assert.equal(Landing.port(null,'port',focus,false),'hongkong');
assert.equal(Landing.port(null,'port',focus,true),null);
assert.equal(Landing.port({kind:'voyage',port:'singapore'},'port',focus,false),null);
assert.equal(Landing.port({kind:'customs',port:'singapore'},'port',focus,false),null);
assert.equal(Landing.port({kind:'arrival',port:'singapore'},'port',focus,false),'singapore');
assert.equal(Landing.port(null,'sea',focus,false),null);

const trade = Landing.describe({n:2,type:'buy',good:'tea',qty:4,total:60,cash:[100,40]},data,money);
assert.equal(trade.title,'Tea bought');
assert.equal(trade.value,'−$60');
assert.deepEqual(trade.amounts,[['Cargo','4 Tea'],['Silver aboard','$100 → $40']]);
const layout = Landing.layout('hongkong',layouts.hongkong);
const plan = Landing.plan(layout,{kind:'arrival'},trade.activity,focus,'/clipper.webp','Silver Fern');
assert.equal(plan.paintedFleet,true);
assert.equal(plan.arriving,false);
assert.deepEqual(plan.actions.map(({kind,from,to})=>[kind,from,to]),
  [['cargo','exchange','dock'],['silver','dock','exchange']]);
assert.match(Harbour.markup(plan,{u:layout.painting},String,'Hong Kong'), /Silver Fern · 1 ship/);
assert.ok(layout.anchors.dock[0] > layout.width / 3);
assert.equal(Landing.describe({type:'warehouse',good:'tea',op:'store'},data,money).activity,null);
assert.equal(Landing.describe({type:'warehouse',good:'tea',qty:3,op:'store'},data,money).activity.to,'warehouse');
assert.equal(Landing.describe({type:'bank',bank:[200,130]},data,money).title,'Silver withdrawn');
assert.equal(Landing.describe({type:'sail',dest:'singapore',orders:'run'},data,money).value,'Singapore');

const visit = {entries:[{n:8,type:'warehouse',qty:3,good:'tea',op:'store'}]};
const selected = Landing.entries(visit,{kind:'trade',n:8,type:'warehouse',qty:300});
assert.equal(selected.length,1);
assert.equal(selected[0].qty,3);
assert.ok(Landing.layout('singapore',layouts.singapore).anchors.exchange);
console.log('Port Landing: recorded entries, directional actions and berth art passed');
