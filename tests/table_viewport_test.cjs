const assert=require('node:assert/strict'),fs=require('node:fs'),motion=require('../web/table-motion.js');
for(const [width,height] of [[1856,836],[1000,600],[704,422.4],[2400,800],[900,1200]]) {
  const frame=motion.viewport(width,height);
  assert.ok(frame.width<=width+.001 && frame.height<=height+.001,'complete world fits stage');
  assert.ok(Math.abs(frame.width/frame.height-5/3)<1e-9,'ships and overlays retain aspect');
  assert.ok(Math.abs(frame.left+frame.width/2-width/2)<1e-8);
  assert.ok(Math.abs(frame.top+frame.height/2-height/2)<1e-8);
}
const chartSource=fs.readFileSync(require.resolve('../web/chart.js'),'utf8');
const tableCss=fs.readFileSync(require.resolve('../web/table.css'),'utf8');
assert.match(chartSource,/class="chart-\$\{id\}-overscan"[^>]+x="-1000"[^>]+width="3000"/,'painted textures extend beyond the chart world');
assert.match(chartSource,/overscanTexture\('water', paint.water\)/);
assert.match(chartSource,/overscanTexture\('relief', paint.relief, clip\)/);
assert.match(tableCss,/\.hv-chart \.chart\{[^}]*overflow:visible/,'the Table may reveal the painted overscan while the camera moves');
console.log('Table viewport: full geography, aspect and center alignment passed');
