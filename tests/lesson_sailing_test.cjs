const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

async function scenario(ok, reduced) {
  const timers=[], requests=[];
  let answer;
  const context={console,Date,Image:class {},Media:{choose:()=>null},
    matchMedia:()=>({matches:reduced}),
    setTimeout:(resolve,ms)=>timers.push({resolve,ms}),
    fetch:(url,options)=>{requests.push(JSON.parse(options.body));return new Promise(resolve=>{answer=()=>resolve({json:async()=>ok
      ? {ok:true,view:{port:'calcutta',port_name:'Calcutta',aboard:1800,good:'silk'},sales:[]}
      : {ok:false,error:'failed'}});});},
    screenFamily:()=>false,store:()=>null};
  vm.createContext(context);
  const source=fs.readFileSync('web/lesson.js','utf8');
  const marker='  return {\n    /* Take over';
  assert.ok(source.includes(marker));
  vm.runInContext(source.replace(marker,'  globalThis.testLesson={L,sail,resultHtml};\n'+marker),context);
  const {L,sail}=context.testLesson;
  L.info={data:{ships:{junk:{}}}};
  L.presentation=JSON.parse(fs.readFileSync('web/assets/manual/lesson.json','utf8'));
  L.host={isConnected:false,querySelector:()=>({offsetHeight:300,animate:()=>{}}),scrollIntoView:()=>{}};
  L.reply={view:{port:'singapore',port_name:'Singapore',next_port_name:'Calcutta',aboard:1800},sales:[]};
  L.moves=[{do:'sell',qty:200}];
  const pending=sail();
  await sail();
  assert.equal(requests.length,1,'repeated clicks send only one travel request');
  assert.equal(requests[0].moves.at(-1).do,'sail');
  assert.equal(L.voyage.from,'Singapore');
  assert.equal(L.voyage.to,'Calcutta');
  assert.equal(timers[0].ms,reduced?350:L.presentation.voyage.duration);
  answer(); timers.shift().resolve();
  for(let i=0;i<12;i++) await Promise.resolve();
  if(ok){
    assert.equal(L.voyage.arrived,true);
    assert.equal(L.reply.view.aboard,1800,'travel preserves the practice response cargo');
    assert.equal(timers[0].ms,700);
    timers.shift().resolve();
  }
  await pending;
  assert.equal(L.voyage,null,'controls return after travel or failure');
  assert.equal(L.busy,false);
  assert.equal(L.reply.view.port,ok?'calcutta':'singapore','failed travel never claims arrival');
  assert.equal(L.moves.filter(m=>m.do==='sail').length,ok?1:0);
  context.CUR='$'; context.te=(key,vars)=>key+(vars?JSON.stringify(vars):'');
  context.esc=String; context.money=n=>'$'+Math.round(n);
  context.Tutor={cargo:()=>'<img class="cargo">',panel:()=>'<section class="card tu"></section>'};
  context.store=()=> '1';
  L.answered=true; L.firstPort='Singapore'; L.info.data.graphics={ports:{singapore:'/singapore.webp'}};
  L.reply={view:{good:'silk',good_name:'Silk',aboard:0,next_port_name:'Calcutta'},
    sales:[{port:'singapore',port_name:'Singapore',qty:2000,paid:6000000,worth:7000000,over:1500000,lost:1000000}],
    result:{grade:'disaster',paid:6000000,profit:-500,lost:1000000,lost_share:.14},better:{first_from:745,first_to:1255}};
  const report=context.testLesson.resultHtml();
  assert.ok(report.includes('ls-port-photo') && report.includes('/singapore.webp'));
  assert.ok(report.includes('data-count="-500"'),'losses retain their actual negative value');
  assert.ok(!report.includes('man.m3.complete'),'a previous pass cannot turn a failed attempt into completion');
  assert.ok(report.includes('ls-next') && report.includes('ls-reset'));
  assert.ok(!report.includes('NaN'));
}
(async()=>{
  await scenario(true,false);
  await scenario(true,true);
  await scenario(false,false);
  console.log('Lesson: travel guards, cargo, arrival, reduced motion, failed requests and truthful result reports passed');
})().catch(error=>{console.error(error);process.exitCode=1;});
