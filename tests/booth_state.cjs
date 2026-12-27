// Run with Node. No browser, audio device or GPU required.
// Tests the actual embedded Three.js math, scene construction and state transitions.
// Rendering, DOM and audio output are stubbed. Use booth.py for browser tests.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(require('node:path').join(__dirname,'..','index.html'),'utf8'),scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const dummy=()=>{},elms={},events={};
function elt(tag='div'){
 const target={tagName:tag.toUpperCase(),getRootNode:()=>document,hidden:false,open:false,scrollTop:0,children:[],style:{setProperty:dummy},dataset:{},classList:{add:dummy,remove:dummy,toggle:dummy,contains:()=>false},addEventListener:dummy,removeEventListener:dummy,append(...c){this.children.push(...c)},setAttribute(k,v){this[k]=String(v)},getAttribute(k){return this[k]},replaceChildren(...c){this.children=c},contains:()=>false,click(){this.onclick?.({target:this})},add:dummy,animate:dummy,before:dummy,after:dummy,getBoundingClientRect:()=>({left:0,right:0,top:0,bottom:0,width:20,height:10}),querySelectorAll:()=>[],querySelector:()=>elt(),getContext:()=>ctx,dispatchEvent(e){this['on'+e.type]?.({target:this})}};
 return target
}
const ctx=new Proxy({},{get(o,k){return o[k]||(()=>ctx)}});
const document={getElementById:id=>elms[id]??=elt(),createElement:elt,createElementNS:(_,t)=>elt(t),querySelectorAll:()=>[],querySelector:()=>elt(),body:elt(),documentElement:elt(),addEventListener:dummy};
Object.assign(globalThis,{assert,window:globalThis,self:globalThis,document,innerWidth:1360,innerHeight:860,devicePixelRatio:1,addEventListener:(name,fn)=>events[name]=fn,events,matchMedia:()=>({matches:false,addEventListener:dummy}),localStorage:{getItem:()=>null,setItem:dummy},requestAnimationFrame:dummy,ResizeObserver:class{observe(){}},Option:class{},Tone:{Transport:{PPQ:192,getTicksAtTime:()=>384},Analyser:class{getValue(){return new Float32Array(512)}dispose(){}},now:()=>0,immediate:()=>0}});
vm.runInThisContext(scripts.find(s=>s.includes('var LR3=')));
globalThis.LR3=LR3;
let code=scripts.at(-1).split('// —— 开场编排 ——')[0];
code=code.replace('return {get active(){return active},frame,drop,scheduleDrop,pollDrop}',`return {get active(){return active},frame,drop,scheduleDrop,pollDrop,setRoomActive(value){active=value},build,refresh,sourceToggle,gainById,openPanel,syncSlots,changeBank,controlAt,gameFrame,startGame,cue,hush,chooseMotion,moveCamera,get store(){return {meter,cues,peak,impact,world,actors,slots,bank,channels,labels,eye,desk,surface,progress,casts,motionSettings,game,trip,walking,conversation,angle}}}`);
code=code.replace('return {u,space,lens,primary,moons,back,fore,sync,route}', 'return {u,space,lens,primary,moons,back,fore,sync,route}').replace('travel:startFlight','testCosmos:makeCosmos,travel:startFlight');
function assertions(){ return String.raw`UI.layers=UI.cards=UI.inspect=UI.harmony=UI.rest=()=>{};toast=()=>{};
renderer={capabilities:{getMaxAnisotropy:()=>8},render(s){s.updateMatrixWorld()},getRenderTarget(){},setRenderTarget(){}};
GL=true;T.playing=true;
for(let i=0;i<14;i++)addLayer(makeLoop(i<9?i:i===9?5:i-10,1200+i,i<9?0:1));
function flush(){const ops=T.ops;T.ops=new Map();for(const op of ops.values())op(0,0)}
flush();BOOTH.build(0);BOOTH.frame(.016,1);console.log("Built",BOOTH.store.slots);


// Exercise the same stereo read head the audio worklet uses, without an audio device.
{
 const needle=new SlipBuffer(8000),left=Float32Array.from({length:8000},(_,i)=>i/8000),right=left.map(v=>-v);
 const input=[left,right],output=[new Float32Array(8000),new Float32Array(8000)];
 needle.render(input,output);assert.deepEqual(output,input);
 needle.message({type:'grab',seconds:1});
 const block=()=>{const o=[new Float32Array(128),new Float32Array(128)];needle.render(input,o);return o};
 for(let i=0;i<10;i++)block();
 assert(Math.max(...block()[0])<.00001);
 needle.message({type:'move',rate:-1.5});
 block();const backwards=block();
 assert(backwards[0][100]<backwards[0][30]);
 assert.equal(backwards[0][100],-backwards[1][100]);
 needle.message({type:'move',rate:1});
 block();const forward=block();assert(forward[0][100]>forward[0][30]);
 needle.message({type:'release'});
 for(let i=0;i<10;i++)block();
 assert.deepEqual(block()[0],left.slice(0,128));
 console.log('Stereo hold, reverse, forward and live return passed')
}
const state=()=>BOOTH.store;
assert.equal(state().slots.length,14);assert.equal(state().actors.length,4);
assert.equal($('bankSwitch').hidden,false);
assert.equal(BOOTH.controlAt({i:9,u:2300,v:656}).plate,1);
assert.equal(BOOTH.controlAt({i:-1,u:400,v:656}).plate,0);
BOOTH.controlAt({page:1}).tap();assert.equal(state().bank,1);
BOOTH.controlAt({page:-1}).tap();assert.equal(state().bank,0);
BOOTH.changeBank(1);const first=layers[5],other=layers[9],saved=first.vol;
assert.equal(state().channels[0].ls[0],other);
const ctrl=BOOTH.controlAt({i:0,u:862,v:636});
ctrl.move(739);assert(Math.abs(other.vol-.2077)<.003);assert.equal(saved,first.vol);
BOOTH.controlAt({i:0,u:862,v:875}).tap();assert(other.muted);assert(!first.muted);
BOOTH.controlAt({i:0,u:862,v:254}).tap();assert(other.solo);assert(!first.solo);
BOOTH.controlAt({i:0,u:862,v:254}).tap();
BOOTH.openPanel('rack');BOOTH.openPanel('act');BOOTH.openPanel('shelf',5);
let before=layers.length;
const add=$('roomList').children.flatMap(c=>c.children).find(c=>c.textContent==='＋ 加入');
assert(add);add.click();assert.equal(layers.length,before+1);flush();BOOTH.refresh();
BOOTH.openPanel('');BOOTH.changeBank(0);
const id=other.id;
assert(replaceLayer(other,makeLoop(5,693,3)));flush();BOOTH.refresh();
assert.equal(state().slots[9],id);assert.equal(layers[9].muted,true);assert.equal(first.vol,saved);
removeLayer(first);flush();BOOTH.refresh();
assert.equal(state().slots[9],id);assert.equal(state().bank,1);
console.log('15 tracks, mute, solo, drag, remove, replace, add and page passed');
for(let i=0;i<3;i++){
 BOOTH.build(i);BOOTH.frame(.016,10+i);assert.equal(state().actors.length,4);
 if(i===1){
  BOOTH.startGame('tide');
  const boat=state().game;
  boat.travel=1;BOOTH.gameFrame();assert.equal(boat.num,0);
  for(const lane of [0,2,1,2]){boat.steer(lane);boat.travel=1;BOOTH.gameFrame()}
  assert.equal(state().progress[1],4);
  continue
 }
 if(i===2){
  BOOTH.startGame('radio');
  const radio=state().game;
  for(let i=34;i<=77;i++){
   radio.freq=i;BOOTH.gameFrame();
   if(radio.prompt.textContent.includes('保持'))break
  }
  for(let j=0;j<12;j++)BOOTH.frame(.08,12+.08*j);
  assert.equal(state().progress[2],2);
  BOOTH.setRoomActive(true);BOOTH.scheduleDrop(1.5);
  Tone.immediate=()=>1.49;BOOTH.pollDrop();assert.equal(state().progress[2],2);
  Tone.immediate=()=>2.41;BOOTH.pollDrop();assert.equal(state().progress[2],4);
  BOOTH.setRoomActive(false);Tone.immediate=()=>0;
  continue
 }
 BOOTH.startGame('memory');const g=state().game;g.start=performance.now()-6000;BOOTH.gameFrame();
 g.buttons[(g.sequence[0]+1)%4].click();assert.equal(g.num,0);
 for(const x of g.sequence)g.buttons[x].click();
 assert.equal(state().progress[i],2);
 BOOTH.startGame('beat');
 for(let b=0;b<3;b++){Tone.Transport.getTicksAtTime=()=>192*b;state().game.tap.click()}
 assert.equal(state().progress[i],4)
}
console.log("12 actors, club sequence and beat, boat retry, radio lock and delayed landing passed");
BOOTH.build(0);
A.ready=true;for(const l of layers) {l.energy=.98;l.vol=.82;l.muted=l.solo=false}
assert.equal(state().motionSettings.sway,false);
assert.equal($('roomSway').getAttribute('aria-pressed'),'false');
const labelVersion=state().meter.map.version;
assert.equal(state().meter.levels.array.byteLength,2972);
for(let i=0;i<12;i++)BOOTH.frame(.04,19+.04*i);
assert.equal(state().meter.map.version,labelVersion);
assert(state().meter.levels.array.every(Number.isFinite));
assert.equal(state().eye.rotation.x,-.257);
$('roomSway').click();assert.equal($('roomSway').getAttribute('aria-pressed'),'true');
for(let i=0;i<22;i++)BOOTH.frame(.04,20+.04*i);
assert(state().peak>0);assert(Math.abs(state().eye.rotation.x+.257)>.001);
for(const choice of ['sway','light']){BOOTH.chooseMotion(choice);assert.equal(state().motionSettings[choice],false)}
for(let i=0;i<45;i++)BOOTH.frame(.04,21+.04*i);
assert.equal($('roomGlow').style.opacity,'0');assert(Math.abs(state().eye.rotation.x+.257)<.00001);
$('walkRoom').click();BOOTH.frame(.04,26);assert(state().walking);
$('guest2').click();BOOTH.frame(.04,29);assert.equal(state().conversation,2);
$('later').click();$('walkRoom').click();BOOTH.frame(.04,32);assert(!state().walking);
console.log('Sound-driven pose and edges, off state and floor return passed');
for(const w of [1360,390,1080]){
 innerWidth=w;BOOTH.frame(.016,25+w);
 const {desk,eye}=state();
 function pos(x,y){const p=desk.localToWorld(new THREE.Vector3((x-1350)/900,0,(y-500)/900)).project(eye);return [Math.round((p.x+1)*w/2),Math.round((1-p.y)*innerHeight/2)]}
 const [x,y]=pos(862,875);
 assert(x>0&&x<w&&y>0&&y<innerHeight);
 if(w>900){assert(pos(161,880)[0]>0);assert(pos(2540,880)[0]<w)}
 console.log('Projection passed at width',w);
}
A.ready=false;const cosmos=VJ.testCosmos();
for(const f of [.05,.29,.51,.75,1])cosmos.route(f,1720);
assert(cosmos.primary.visible);VJ.mode='orbit';VJ.bounds={w:1100,h:680};VJ.update(.02);
const start=performance.now();VJ.travel({title:'Travel',libraryIndex:2},0);
const perf=performance;globalThis.performance={now:()=>start+460};
VJ.fly();assert(Math.abs(orbital.quaternion.z)>.01);
globalThis.performance={now:()=>start+1140};VJ.fly();assert.equal(orbital.scale.x,1);assert.equal(orbital.quaternion.z,0);globalThis.performance=perf;
console.log('Motion switches, orbit transforms and voyage arrivals passed')


// Verify a real scene handoff, with only the browser surface and device clock substituted.
for(const l of [...layers])removeLayer(l);
flush();
for(const [l,r] of VIS.rings)if(r.dying)releaseRing(l,r);
Tone.Draw={schedule:func=>func()};Tone.Transport.bpm={rampTo(){}};
globalThis.getComputedStyle=()=>({display:'block'});
for(const id of ['layers','insp'])$(id).getClientRects=()=>[];
const freeSets=[[0,1,2,4,5,8],[0,1,2,4,5,6,7,8]];
function setScene(families,index){
 UI.scenes_[index]={vj:'orbit',mood:0,prog:[0,4,5,3],ls:families.map((fi,n)=>({fi,seed:267+n,vi:0,vol:.6,muted:false,oct:0}))}
}
freeSets.forEach(setScene);
for(const fi of freeSets[0])addLayer(makeLoop(fi,267,0));flush();
fitView(true);const initialDistance=VIEW.dist;
for(const i of [1,0]){
 sceneHit(i,false);assert.equal(layers.filter(l=>l.sceneWait).length,freeSets[i].length);
 flush();
 const p=performance.now();globalThis.performance={now:()=>p+385};VJ.fly();
 assert.equal(VJ.mode,'orbit');assert(VJ.bank>.1);assert.equal(orbital.scale.x,1);
 globalThis.performance={now:()=>p+1160};VJ.fly();globalThis.performance=perf;
 assert.equal(VJ.bank,0);assert(!layers.some(l=>l.sceneWait));
 fitView(true)
}
assert.equal(VIEW.dist,initialDistance);
console.log('Orbit preset 1 → 2 → 1 and initial framing passed');
const sampleScore=(name,meter,tonic)=>({title:name,tonic,minor:false,notes:[{pitch:60,at:0,len:4}],chords:[{root:0,kind:'major'},{root:5,kind:'major'}],meter,bars:2});
const aScore=sampleScore('A','4/4',0), bScore=sampleScore('B','3/4',3);
loadSong(aScore);flush();
const scoreLead=putIn(makeLoop(7,502,1),true),second=putIn(makeLoop(7,503,2),true);
flush();assert(scoreOn());assert(audible(scoreLead)&&audible(second));assert.equal(principal(),null);
assert.equal(melodies().length,2);putIn(makeLoop(7,502,1),true);flush();assert.equal(melodies().length,2);
requestLead(scoreLead.id);assert.equal(principal(),null);flush();
assert.equal(principal(),scoreLead);assert(scoreOn()&&audible(second));
const gains=new Map();A.ready=true;
A.songBus={gain:{rampTo:v=>gains.set('score',v)}};
for(const l of melodies())l.voice={out:{gain:{rampTo:v=>gains.set(l.id,v)}},dispose(){}};
applyGains();assert(gains.get('score')>0&&gains.get('score')<1);assert(gains.get(second.id)>0&&gains.get(scoreLead.id)>gains.get(second.id));
requestLead(second.id);flush();assert(gains.get(scoreLead.id)<gains.get(second.id));
requestLead(null);flush();assert.equal(gains.get('score'),1);
assert.equal(principal(),null);assert(scoreOn()&&melodies().every(audible));
A.ready=false;for(const l of melodies())l.voice=null;
const theme=addLayer(supportingTheme({score:bScore,shift:0,level:.7,instrument:'piano'}));flush();
assert.equal(theme.L,32);assert.equal(song.score,aScore);
requestLead(theme.id);flush();assert.equal(song.score,bScore);assert.equal(roomMeter().steps,12);
assert(melodies().every(l=>l.L===24&&audible(l)));assert(scoreOn());
const prior=melodies().find(l=>l.source?.score===aScore);
assert(prior);requestLead(prior.id);flush();
assert.equal(song.score,aScore);assert(melodies().every(l=>l.L===32&&audible(l)));
requestLead(second.id);flush();UI.scenes_[3]=snap();sceneHit(3,false);flush();
assert.equal(principal().seed,503);assert(scoreOn()&&melodies().every(audible));
removeLayer(principal());flush();assert.equal(principal(),null);assert(scoreOn());
console.log('Layered melodies, independent gains, downbeat selection, score promotion, re-metering and snapshot restore passed');


` }
vm.runInThisContext(code+assertions()+'\n})();',{filename:'unit.js'})
