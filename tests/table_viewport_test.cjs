const assert=require('node:assert/strict'),fs=require('node:fs'),motion=require('../web/table-motion.js');
for(const [width,height] of [[1856,836],[1000,600],[704,422.4],[2400,800],[900,1200]]) {
  const frame=motion.viewport(width,height);
  assert.ok(frame.width<=width+.001 && frame.height<=height+.001,'complete world fits stage');
  assert.ok(Math.abs(frame.width/frame.height-5/3)<1e-9,'ships and overlays retain aspect');
  assert.ok(Math.abs(frame.left+frame.width/2-width/2)<1e-8);
  assert.ok(Math.abs(frame.top+frame.height/2-height/2)<1e-8);
}
for (const [width,height] of [[1000,600],[2200,600],[1000,1600],[4000,600]]) {
  for (const [cx,cy] of [[0,0],[1000,0],[0,600],[1000,600],[500,300]]) {
    for (const zoom of [.8,1,1.55,2.25]) {
      const shot=motion.chartTransform(width,height,zoom,cx,cy);
      const left=(1000-width)/2, top=(600-height)/2;
      assert.ok(shot.x-1000*shot.zoom <= left+1e-6);
      assert.ok(shot.x+2000*shot.zoom >= left+width-1e-6);
      assert.ok(shot.y-600*shot.zoom <= top+1e-6);
      assert.ok(shot.y+1200*shot.zoom >= top+height-1e-6);
    }
  }
}
const chartSource=fs.readFileSync(require.resolve('../web/chart.js'),'utf8');
const tableCss=fs.readFileSync(require.resolve('../web/table.css'),'utf8');
const tableHtml=fs.readFileSync(require.resolve('../web/table.html'),'utf8');
const glamourCss=fs.readFileSync(require.resolve('../web/table-glamour.css'),'utf8');
assert.match(chartSource,/class="chart-\$\{id\}-overscan"[^>]+x="-1000"[^>]+width="3000"/,'painted textures extend beyond the chart world');
assert.match(chartSource,/overscanTexture\('water', paint.water\)/);
assert.match(chartSource,/overscanTexture\('relief', paint.relief, clip\)/);
assert.match(tableCss,/\.hv-chart \.chart\{[^}]*overflow:visible/,'the Table may reveal the painted overscan while the camera moves');
assert.match(tableHtml,/table-glamour\.css/,'the cinematic Table finish is loaded after the structural styles');
assert.match(glamourCss,/#app\.travel-chart \.hv-board/,'voyages receive the full chart composition');
assert.match(glamourCss,/#app\.travel-chart #hv-persona/,'voyages retain a dedicated storyteller rail');
console.log('Table viewport: full geography, aspect and center alignment passed');
