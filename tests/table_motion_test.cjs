const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const Motion = require('../web/table-motion.js');

const a = {x:700,y:180}, b = {x:420,y:480};
const course = Motion.course([a,{x:750,y:360},b]);
assert.deepEqual(Object.fromEntries(Object.entries(Motion.sample(course,0)).filter(([k])=>k!=='angle')),a);
assert.deepEqual(Object.fromEntries(Object.entries(Motion.sample(course,1)).filter(([k])=>k!=='angle')),b);
assert.equal(Motion.progress(-100,5000),0);
assert.equal(Motion.progress(6000,5000),1);
assert.equal(Motion.progress(0,5000,true),1,'reduced motion places the ship at landfall immediately');
let previous = -1;
for(let elapsed=0;elapsed<=5000;elapsed+=50){
  const progress = Motion.progress(elapsed,5000);
  assert.ok(progress>=previous && progress<=1,'travel never reverses or overshoots');
  previous=progress;
  const point=Motion.sample(course,progress);
  assert.ok(Object.values(point).every(Number.isFinite));
}
const Director = require('../web/table-director.js');
let now=1000;
const director = new Director(()=>{},()=>now);
director.enqueue('voyage',[{kind:'voyage',duration:6500}]);director.tick();
now+=2000;
const before=Motion.progress(now-director.current.startedAt,5500);
director.pause();now+=30000;director.pause();
assert.equal(Motion.progress(now-director.current.startedAt,5500),before,'resume keeps the exact ship position after a long pause');
now+=500;
assert.ok(Motion.progress(now-director.current.startedAt,5500)>before);

const source=fs.readFileSync(require.resolve('../web/table.js'),'utf8');
const pacing=vm.createContext({director:{},Voice:{muted:()=>false},Date:{now:()=>now}});
vm.runInContext(source.slice(source.indexOf('director.canAdvance ='),source.indexOf('function sceneSound(')),pacing);
const voyage={kind:'voyage',startedAt:now-6000,duration:6500,travelDuration:14000,voiceExpected:true,voiceStarted:true,voiceEndedAt:now-1500};
assert.equal(pacing.director.canAdvance(voyage),false,'a short voice clip cannot cut a long sea route short');
now+=9000;
assert.equal(pacing.director.canAdvance(voyage),true,'landfall can follow completed travel and narration');
assert.equal(Motion.duration(0),6500);assert.equal(Motion.duration(5000),16000);
const tagSize = {width:140,height:30}, chart = {width:700,height:440};
const fleet = {left:240,right:300,top:200,bottom:250};
const tag = Motion.fleetTag(fleet,tagSize,chart,[],[],null,1);
assert.ok(tag.box.bottom < fleet.top);
assert.equal(tag.b.y,fleet.top,'the leader attaches to the edge of the fleet');
const moved = {...fleet,left:fleet.left+40,right:fleet.right+40};
const port = {left:1239,right:1262,top:118,bottom:141};
const arrivingFleet = {left:1026,right:1300,top:68,bottom:186};
const destination = Motion.fleetTag(port,{width:96,height:36},{width:1385,height:831},[arrivingFleet],[],null,1,true);
assert.ok(destination.box.bottom < arrivingFleet.top || destination.box.top > arrivingFleet.bottom ||
  destination.box.left > arrivingFleet.right || destination.box.right < arrivingFleet.left,
  'the destination name can move beyond an arriving formation while its leader keeps the port anchor');
const eased = Motion.fleetTag(moved,tagSize,chart,[],[],tag.box,.25);
assert.equal(eased.box.left-tag.box.left,10,'the tag trails the movement of its fleet');
assert.ok(eased.b.x>tag.b.x,'the leader follows the fleet even while the tag trails');
const blocked = Motion.fleetTag(fleet,tagSize,chart,[tag.box],[],null,1);
assert.ok(blocked.box.right+5<=tag.box.left || blocked.box.left>=tag.box.right+5 ||
  blocked.box.bottom+5<=tag.box.top || blocked.box.top>=tag.box.bottom+5);
const atEdge = Motion.fleetTag({left:0,right:30,top:0,bottom:40},tagSize,chart,[],[],null,1);
assert.ok(atEdge.box.left>=10 && atEdge.box.top>=10 && atEdge.box.right<=690 && atEdge.box.bottom<=430);
assert.equal(Motion.fleetTag(fleet,tagSize,chart,[{left:0,right:700,top:0,bottom:440}],[],null,1),null);
const choose=source.slice(source.indexOf('function chooseArt('),source.indexOf('function characterOf('));
const dedicated={t:'image',u:'table-host.jpg',g:['table-host'],r:['wallpaper','speaking']};
const wide={t:'image',u:'ledger.jpg',g:['master-shot'],r:['wallpaper','host']};
const portrait={t:'image',u:'portrait.jpg',g:[],r:['portrait'],p:true};
const context=vm.createContext({Media:{items:()=>[wide,dedicated,portrait],inRole:(i,role)=>(i.r||[]).includes(role)},tableArt:{personas:{gamemaster:{host:'bundled.webp'}}}});
vm.runInContext(choose,context);
assert.equal(context.chooseArt('gamemaster','host','one'),dedicated,'explicit Table host art survives its shared wallpaper role');
assert.equal(context.chooseArt('gamemaster','unknown','one'),portrait,'unrelated wide paintings stay out of the figure slot');
context.Media.items=()=>[wide,portrait];
assert.equal(context.chooseArt('gamemaster','host','two').u,'/assets/table/bundled.webp','completed Table art remains available when the gallery lacks its tags');
context.Media.items=(_kind,_who,_role,_video,slot)=>slot==='wallpaper'?[dedicated,wide]:[portrait];
assert.equal(context.chooseArt('gamemaster','host','one'),dedicated,'explicit Table art is requested from the library wallpaper slot');
const mayor={t:'image',u:'mayor.webp',r:['mayor'],p:true},otherMayor={t:'image',u:'other-mayor.webp',r:['mayor']};
context.Media.items=()=>[otherMayor,mayor];
assert.equal(context.chooseArt('mayor','happy','arrival','singapore',{kind:'arrival'}),mayor,'arrival respects the port primary Mayor portrait');
const adultOne={t:'image',u:'adult-one.webp',r:['portrait'],nsfw:true};
const adultTwo={t:'image',u:'adult-two.webp',r:['happy'],nsfw:true};
context.Media.family=()=>false;
context.Media.items=()=>[portrait,adultOne,adultTwo,wide];
assert.equal(context.chooseArt('gamemaster','host','adult:first'),adultOne,'local clean host art does not override eligible NSFW portraits');
assert.equal(context.chooseArt('gamemaster','host','adult:first'),adultOne,'portrait remains stable throughout the scene');
assert.equal(context.chooseArt('gamemaster','host','adult:second'),adultTwo,'subsequent scenes rotate through eligible portraits');
context.Media.family=()=>true;
assert.equal(context.chooseArt('gamemaster','host','adult:second').u,'/assets/table/bundled.webp','family change invalidates the adult selection immediately');
const presentation=vm.createContext({scene:{kind:'arrival',port:'singapore',key:'arrival'},TV:{focus:{}},S:{turn:1},VS:{},T:{},D:{},tableArt:{personas:{}},
  TableDetails:require('../web/table-details.js'),
  characterOf:()=> 'mayor',portName:key=>key,whoOf:()=>({name:'Mayor'}),chooseArt:()=>mayor,portDetails:()=>'<p>Port Details</p>',
  Media:{choose:(_kind,_subjects,role,options)=>{assert.equal(options.strict,true,'arrival artwork never takes a broad role fallback');return role==='banner'?{u:'singapore-harbour.webp'}:null;}}});
vm.runInContext(source.slice(source.indexOf('function stageData('),source.indexOf('function camera(')),presentation);
assert.equal(presentation.stageData().backdrop.u,'singapore-harbour.webp','an absent arrival painting uses the actual port panorama');
presentation.scene={kind:'voyage',from:'calcutta',port:'hongkong',key:'voyage',mood:'voyage'};
assert.equal(presentation.stageData().mood,'underway','calm voyages request their dedicated new painting');
console.log('Table motion: endpoints, easing, reduced motion, pause continuity and dedicated artwork passed');
