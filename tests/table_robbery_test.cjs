const assert=require('node:assert/strict'),Director=require('../web/table-director.js');
const story={id:1,turn:2,port:'hongkong',kind:'street',value:200,silver:200};
const d=new Director(()=>{},()=>1000);
d.robbery(story,{pid:'p1'},{robbery:{text:'Recorded line',clip:{id:'voice1'}}});d.tick();
assert.equal(d.current.kind,'robbery');assert.equal(d.current.who,'thieves');assert.equal(d.current.text,'Recorded line');assert.equal(d.current.report.value,200);
d.skip();d.robbery(story,{pid:'p1'},{});d.tick();assert.equal(d.current,null);
const silent=new Director(()=>{},()=>1000);silent.robbery(story,{pid:'p1'},{});silent.tick();assert.equal(silent.current.text,'');assert.deepEqual(silent.current.clips,[]);
console.log('Robbery Table: recorded loss, speaker, voice, deduplication and missing-line behavior passed');
