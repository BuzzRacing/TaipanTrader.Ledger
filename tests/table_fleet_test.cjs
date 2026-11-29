const assert=require('node:assert/strict');
const motion=require('../web/table-motion.js');
for(const count of [0,1,2,5,6,12,25]) {
  const ships=Array.from({length:count},(_,i)=>({type:'ship'+i}));
  const before=JSON.stringify(ships), slots=motion.formation(ships);
  assert.equal(slots.length,count);
  assert.equal(new Set(slots.map(p=>`${p.x},${p.y}`)).size,count);
  assert.ok(slots.every(p=>Number.isFinite(p.x)&&Number.isFinite(p.y)));
  assert.deepEqual(motion.formation(ships),slots);
  assert.equal(JSON.stringify(ships),before);
}
const course = motion.course([{x:100,y:200},{x:400,y:200}]);
assert.deepEqual(motion.singleFile(course,200,13).map(p=>p.x),[300,262,224]);
assert.deepEqual(motion.singleFile(course,0,3).slice(1),[null,null]);
console.log('Fleet formation: stable aftermath slots and capped single-file sailing passed');
