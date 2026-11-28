const assert=require('node:assert/strict'),details=require('../web/table-details.js'),Director=require('../web/table-director.js');
const report={id:'battle1',outcome:'won',ships:[{name:'Survivor',type:'junk',hull0:100,hull1:35,max:100,lost:false},{name:'Lost',type:'clipper',hull0:160,hull1:0,max:160,lost:true}]};
const before=JSON.stringify(report), result=details.aftermath(report);
assert.equal(result.lost,1);assert.equal(result.survivors,1);assert.equal(result.ships[0].after,.35);
assert.equal(JSON.stringify(report),before);
assert.equal(details.aftermath({ships:[]}),null);
assert.equal(details.aftermath({ships:[{...report.ships[0],hull1:NaN}]}),null);
const d=new Director(()=>{},()=>0);d.battle(report,{pid:'p1',turn:1,port:'manila'},{},true);d.tick();
assert.equal(d.current.kind,'reckoning');d.skip();assert.equal(d.current.kind,'battle-aftermath');d.skip();assert.equal(d.current.kind,'battle-homeward');
const wreck=new Director(()=>{},()=>0);wreck.battle({...report,outcome:'wrecked',ships:report.ships.map(s=>({...s,lost:true,hull1:0}))},{pid:'p1',turn:1},{},true);wreck.tick();wreck.skip();wreck.skip();assert.equal(wreck.current,null);
console.log('Aftermath: recorded hulls/losses, invalid snapshots, chronology and total-loss gating passed');

const storm = {...report, id:'storm1', turn:3, landing:{port:'singapore'},
  cargo:[{good:'tea',qty:20},{good:'silk',qty:-2},{good:'gold',qty:NaN}],guns_lost:2,cannons_lost:1};
assert.deepEqual(details.stormLosses(storm), {cargo:[{good:'tea',qty:20}],guns:2,cannons:1});
assert.deepEqual(details.stormLosses({}), {cargo:[],guns:null,cannons:null});
const weather = new Director(()=>{},()=>0);
weather.storm(storm,{pid:'p1',turn:3,port:'hongkong'});
weather.tick();
assert.equal(weather.current.kind,'storm');
weather.skip(); assert.equal(weather.current.kind,'reckoning');
weather.skip(); assert.equal(weather.current.kind,'storm-aftermath');
assert.equal(weather.current.port,'singapore');
assert.equal(weather.current.duration,5000);
weather.skip(); assert.equal(weather.current,null);
weather.storm(storm,{pid:'p1',turn:3});
assert.equal(weather.queue.length,0,'repeated snapshots do not repeat storm consequences');
weather.storm({id:'old',turn:2},{pid:'p1',turn:2});
weather.tick(); weather.skip(); weather.skip();
assert.equal(weather.current,null,'old storms without ship snapshots do not invent an aftermath');

const fs = require('node:fs'), vm = require('node:vm'), motion = require('../web/table-motion.js');
const source = fs.readFileSync(require.resolve('../web/table.js'),'utf8');
const vessel = (lost, x, targetX, after) => {
  const parts = {};
  return {
    dataset:{lost:String(lost),x:String(x),y:'0',targetX:String(targetX),targetY:'0',before:'1',after:String(after)},
    style:{}, attributes:{},
    setAttribute(key,value) {this.attributes[key]=value;},
    querySelector(key) {return parts[key] ||= {style:{},setAttribute(){}};}
  };
};
const vessels = [vessel(false,-52.5,-26.25,.35),vessel(true,0,0,0),vessel(false,52.5,26.25,.75)];
const fleet = {querySelectorAll:()=>vessels};
let elapsed = 0;
const ctx = vm.createContext({
  scene:{kind:'storm-aftermath',duration:5000},
  TableMotion:motion, sceneElapsed:()=>elapsed, reduced:()=>false,
  document:{querySelector:()=>fleet}
});
vm.runInContext(source.slice(source.indexOf('function animateAftermath('),source.indexOf('function pirateScene(')),ctx);
ctx.animateAftermath();
assert.equal(vessels[0].attributes.transform,'translate(-52.5 0)');
elapsed = 4600;
ctx.animateAftermath();
assert.equal(vessels[0].attributes.transform,'translate(-26.25 0)','survivors close the empty slot fully');
assert.equal(vessels[2].attributes.transform,'translate(26.25 0)');
assert.equal(Number(vessels[1].style.opacity),0,'the loss marker clears as survivors close up');
assert.equal(Number(vessels[0].querySelector('.hull-remaining').style.strokeDashoffset),.65);
elapsed = 0;
ctx.reduced = () => true;
ctx.animateAftermath();
assert.equal(vessels[0].attributes.transform,'translate(-26.25 0)','reduced motion immediately shows the final formation');
assert.equal(Number(vessels[1].style.opacity),0);
