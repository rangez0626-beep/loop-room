// Pure DSP regression. Isolated stationary tones, noisy attacks, silence and vibrato.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const js=fs.readFileSync(process.env.LR_PAGE||path.join(__dirname,'../index.html'),'utf8').split('<script>').at(-1);
const defs=js.slice(js.indexOf('const qualities'),js.indexOf('function validMeter'))+js.slice(js.indexOf('function vocalAnalysis'),js.indexOf('function vocalClock'));
const {vocalAnalysis,vocalTune,vocalHarmony,vocalRender,vocalMap,vocalMidi,METERS,vocalKey}=Function(defs+';return {vocalAnalysis,vocalTune,vocalHarmony,vocalRender,vocalMap,vocalMidi,METERS,vocalKey}')();
for(const sr of [44100,48000]){
 let rng=13;
 const noise=()=>((rng=(rng*16807)%2147483647)/2147483647-.5);
 const x=Float32Array.from({length:sr*3},(_,i)=>{
  const t=i/sr;
  if(t<.18)return .16*noise();
  if(t<.37||t>1.22&&t<1.75||t>2.7)return 0;
  const f=t<1.22?225:330;
  const phi=2*Math.PI*f*t+.25*Math.sin(2*Math.PI*5*t);
  return .4*Math.sin(phi)+.32*Math.sin(2*phi)+.15*Math.sin(3*phi)+.012*noise()
 });
 const a=vocalAnalysis(x,sr);assert.deepEqual(a.notes.map(n=>n.pitch),[57,64]);assert(Math.abs(a.onset-.34)<.055);
 const tuned=vocalAnalysis(vocalTune(x,sr,a,1),sr);
 assert(Math.abs(tuned.notes[0].mid-57)<.12);
 const t={analysis:a,phrases:a.notes.map(n=>n.start),sr,pcm:x,barSec:2,settings:{trim:true,bars:2,offset:0,stretch:false,shifts:[],pitches:[],tune:0}};
 const m=vocalMap(t);assert(m.notes[0].start<.08);
 t.settings.shifts[1]=105;
 const after=vocalMap(t);assert(Math.abs(after.notes[1].start-m.notes[1].start-.105)<1e-5);
 assert.equal(after.notes[0].start,m.notes[0].start);
 t.settings.stretch=true;
 const mapped=vocalRender(t,vocalMap(t));assert.equal(mapped.length,4*sr);
 const fit=vocalAnalysis(mapped,sr);
 assert(fit.notes.some(n=>n.pitch===57)&&fit.notes.some(n=>n.pitch===64));
 t.settings.trim=false;t.settings.stretch=false;assert(vocalMap(t).notes[0].start>.3);
 assert.equal(vocalAnalysis(new Float32Array(sr),sr).notes.length,0);
 console.log(sr,'Hz · trim, noise gate, vibrato, pitch correction, phrase offset, stretch passed')
}
for(const meter in METERS){
 const m=METERS[meter].steps;
 const sc=vocalHarmony({meter,tonic:0,minor:false,bars:6,notes:[0,5,7,9,2,4].map((pitch,b)=>({at:b*m,len:m,pitch:60+pitch}))});
 assert.equal(sc.chords.length,6);assert.notDeepEqual(sc.chords[0],sc.chords[4]);
 for(const n of sc.notes){
  const c=sc.chords[n.at/m];
  assert([0,3,4,7].includes((n.pitch-c.root)%12))
 }
 const split=meter==='3/4'?8:m/2;
 const changing={meter,tonic:0,minor:false,bars:1,notes:[{at:0,pitch:60,len:split},{at:split,pitch:71,len:m-split}]};
 assert.equal(vocalHarmony(changing).turns[0]?.at,split);
 assert.equal(vocalHarmony(changing,[],'bar').turns[0],null);
 const bytes=vocalMidi(sc.notes,92,meter,6*m);
 assert.equal(bytes.length-22,new DataView(bytes.buffer).getUint32(18));
 console.log(meter,'· all six bars and mid-bar harmony passed')
}
