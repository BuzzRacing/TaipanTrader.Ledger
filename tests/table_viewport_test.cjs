const assert=require('node:assert/strict'),motion=require('../web/table-motion.js');
for(const [width,height] of [[1856,836],[1000,600],[704,422.4],[2400,800],[900,1200]]) {
  const frame=motion.viewport(width,height);
  assert.ok(frame.width<=width+.001 && frame.height<=height+.001,'complete world fits stage');
  assert.ok(Math.abs(frame.width/frame.height-5/3)<1e-9,'ships and overlays retain aspect');
  assert.ok(Math.abs(frame.left+frame.width/2-width/2)<1e-8);
  assert.ok(Math.abs(frame.top+frame.height/2-height/2)<1e-8);
}
console.log('Table viewport: full geography, aspect and center alignment passed');
