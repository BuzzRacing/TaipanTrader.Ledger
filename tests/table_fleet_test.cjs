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
assert.equal(motion.bloom(0),0);
assert.equal(motion.bloom(.5),1);
assert.equal(motion.bloom(1),0);
assert.equal(motion.bloom(.5,true),0);
console.log('Fleet formation: counts, unique stable slots, snapshots and bloom passed');
