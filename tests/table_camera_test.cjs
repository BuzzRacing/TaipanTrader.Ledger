const assert = require('node:assert/strict');
const motion = require('../web/table-motion.js');
const course = motion.course([{x:100,y:100},{x:800,y:450}]);
const shot = motion.shot('voyage',course,{x:800,y:450});
assert.equal(shot.level,'voyage');
assert.deepEqual(motion.camera(shot,course,0),shot.overview);
assert.deepEqual(motion.camera(shot,course,1),{cx:800,cy:450,zoom:1.55});
const close=motion.camera(shot,course,.5), point=motion.sample(course,.5);
assert.equal(close.cx,point.x);
assert.equal(close.cy,point.y);
assert.equal(close.zoom,2.25);
assert.deepEqual(motion.camera(shot,course,.5,true),shot.overview);
for(let i=0;i<=100;i++) {
  const frame=motion.camera(shot,course,i/100);
  assert.ok(Object.values(frame).every(Number.isFinite));
}
assert.equal(motion.shot('host',null,null).level,'world');
assert.equal(motion.shot('arrival',null,{x:20,y:30}).level,'port');
assert.equal(motion.focusRight(motion.shot('arrival',null,{x:950,y:100}),null),true);
assert.equal(motion.focusRight(motion.shot('arrival',null,{x:50,y:100}),null),false);
assert.equal(motion.focusRight(motion.shot('host',null,null),null),false);
assert.equal(motion.focusRight(shot,course),false);
assert.equal(motion.focusRight(shot,course,true),false);
const eastern=motion.course([{x:900,y:100},{x:950,y:450}]);
assert.equal(motion.focusRight(motion.shot('voyage',eastern,{x:950,y:450}),eastern),true);
console.log('Table camera tests passed');
