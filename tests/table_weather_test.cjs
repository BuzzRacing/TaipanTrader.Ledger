const assert=require('node:assert/strict'),details=require('../web/table-details.js');
assert.deepEqual(details.routeWeather({sea:2,weather:{china:2,south:1}},'china','south'),{level:2,region:'china'});
assert.deepEqual(details.routeWeather({sea:3,weather:{china:2,south:3}},'china','south'),{level:3,region:'south'});
assert.deepEqual(details.routeWeather({sea:2,weather:{north:2}},'china','south'),{level:2,region:null});
assert.deepEqual(details.routeWeather({sea:3},'china','south'),{level:3,region:null});
assert.equal(details.routeWeather({sea:1,weather:{china:1,north:3}},'china','south'),null);
assert.equal(details.routeWeather(null,'china','south'),null);
assert.equal(details.passage({kind:'pirate-approach',passage:{sea:2}}).sea,2);
console.log('Table weather: recorded severity, route regions and missing snapshots passed');
