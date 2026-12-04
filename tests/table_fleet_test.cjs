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
assert.deepEqual(motion.singleFile(course,200,4).map(p=>p.x),[300,250,200,150]);
assert.deepEqual(motion.singleFile(course,0,3).slice(1),[null,null]);
assert.ok(motion.singleFile(course,course.length,8).every(Boolean),'long formations reach the destination without dropping slots');
const classes = {clipper:{}, gunboat:{role:'escort'}, countryship:{role:'cargo'}, custom:{role:'flagship'}};
const mixed = Array.from({length:16},(_,i)=>({type:['clipper','countryship','gunboat','custom'][Math.min(3,Math.floor(i/5))]}));
for (const [count, shown] of [[0,0],[1,1],[4,1],[5,2],[8,2],[9,3],[12,3],[13,4],[16,4],[17,5],[32,8]]) {
  assert.equal(motion.fleetRepresentatives(Array.from({length:count},()=>({type:'clipper'})),classes).length,shown);
}
assert.deepEqual(motion.fleetRepresentatives(mixed,classes).map(ship=>ship.type),['custom','clipper','countryship','gunboat']);
assert.equal(mixed[0].type,'clipper','selection leaves the recorded fleet order intact');
assert.equal(motion.fleetRepresentatives(mixed.slice(-4),classes)[0].type,'custom','the flagship leads even when there is only one slot');
assert.equal(motion.fleetRepresentatives(mixed.slice(0,3),classes,4).length,3,'under sail, a three-ship fleet shows three ships');
assert.equal(motion.fleetRepresentatives(mixed,classes,4).length,4,'a large fleet still uses representative ships');
console.log('Fleet formation: stable aftermath slots, one marker per four ships and flagship priority passed');
