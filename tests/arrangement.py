"""Check two-bar arrangement envelopes, meter changes, live audio and manual control."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
hook = """
window.setTest={
 ARR,T,song,logs:[],
 sample(time,sx){
   if(ARR.section!=='过渡')return;
   const kick=layers.find(l=>l.fi===0);
   this.logs.push([T.bar,T.step-T.barStart,ARR.gain(kick),
     kick.voice.out.gain.getValueAtTime(time+sx*.99)])
 },
 select(i){
   const score=i<0?null:{...readScore(repertoire[i].xml),libraryIndex:i};
   loadSong(score);
   return score?.bars||H.prog.length
 },
 enter(n,bar){
   ARR.bar(Tone.now(),bar);
   if(ARR.section!=='过渡'||ARR.position||$('arrangeCount').textContent!==(n+1)+'/2')
     throw Error('Missing handoff or incorrect bar');
   const kick=layers.find(l=>l.fi===0);
   const {steps}=roomMeter();
   for(let step=0;step<steps;step++){
     const prior=ARR.gain(kick);
     ARR.advance(Tone.now(),step,.1);
     const p=(n+(step+1)/steps)/2;
     const want=1-p*p*(3-2*p),got=ARR.gain(kick);
     if(!(got<prior)||Math.abs(got-want)>1e-6||!layers.some(audible))
       throw Error('Missing gradual transition: '+[bar,step,prior,want,got]);
   }
   if(Math.abs($('arrangeProgress').value-(n+1)/2)>1e-5)throw Error('Progress drift');
 },
 run(i,offset){
   const cycle=this.select(i);
   const before=JSON.stringify([snap(),layers.map(l=>l.steps)]);
   const bars=[],states=[];
   ARR.toggle();
   if(!ARR.enabled||ARR.section)throw Error('Must wait until the next bar');
   this.enter(0,offset);this.enter(1,offset+1);
   for(let bar=offset+2;bar<offset+256;bar++){
     ARR.bar(Tone.now(),bar);
     if(!ARR.enabled){
       if(bar%cycle)throw Error('Unfinished musical cycle');
       break;
     }
     if(states.at(-1)!==ARR.section)states.push(ARR.section);
     if(ARR.position!==bars.length+1)throw Error('Incorrect progress');
     bars.push({section:ARR.section,drive:ARR.drive,count:layers.filter(audible).length});
   }
   if(ARR.enabled||!layers.every(l=>ARR.gain(l)===1))throw Error('Did not recover the mix');
   if(before!==JSON.stringify([snap(),layers.map(l=>l.steps)]))throw Error('Edited the user mix or score');
   const max=phase=>Math.max(...bars.filter(b=>b.section===phase).map(b=>b.count));
   if(bars.some(b=>!Number.isFinite(b.drive)||b.count===0))throw Error('Invalid section or silence');
   if(max('高潮')!==layers.length||max('前奏')>=max('高潮')||max('收束')>=max('高潮'))
     throw Error('Insufficient contrast');
   return states
 },
 manual(){
   this.select(0);T.auto=true;
   ARR.toggle();ARR.toggle();
   if(ARR.enabled||!T.auto)throw Error('Did not cancel the queued start');
   ARR.toggle();this.enter(0,1);
   this.select(1);this.enter(1,2);
   ARR.bar(Tone.now(),3);
   if(ARR.section!=='前奏')throw Error('Song change restarted the transition');
   const kick=layers.find(l=>l.fi===0);
   if(audible(kick))throw Error('Kick should rest during intro');
   ARR.toggle();
   if(ARR.enabled||!T.auto)throw Error('Roaming was not restored');
   ARR.toggle();this.enter(0,4);
   kick.solo=true;
   if(!audible(kick)||layers.filter(audible).length!==1)throw Error('Solo was ignored');
   kick.muted=true;
   if(audible(kick))throw Error('Mute was ignored');
   kick.vol=.47;ARR.toggle();
   ARR.advance(Tone.now(),4,.1);
   if(ARR.enabled||ARR.gain(kick)!==1||!kick.solo||!kick.muted||kick.vol!==.47)
     throw Error('Cancel lost manual edits or left automation running');
   this.select(-1);
   for(const l of layers){l.solo=false;l.muted=l!==kick}
   ARR.toggle();ARR.bar(Tone.now(),5);
   for(let k=0;k<32;k++){
     if(k===16)ARR.bar(Tone.now(),6);
     ARR.advance(Tone.now(),k%16,.1);
     if(ARR.gain(kick)<.67)throw Error('Sparse set disappeared')
   }
   ARR.toggle()
 }
};
"""
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),
                                 args=['--disable-webgl'])
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    html = (root/'index.html').read_text().replace('})();\n</script></body>', hook+'})();\n</script></body>')
    html = html.replace('ARR.advance(time,s16,sx);','ARR.advance(time,s16,sx);setTest.sample(time,sx);')
    page.route('http://localhost:3057/', lambda route: route.fulfill(body=html,content_type='text/html'))
    page.goto('http://localhost:3057/')
    for song in [-1, 0, 1, 2, 3]:
        for offset in [0, 1, 5]:
            sections = page.evaluate('([i,n])=>setTest.run(i,n)', [song,offset])
            assert sections == ['前奏','主歌','递进','高潮','收束'], sections
    page.evaluate('setTest.manual()')
    page.reload()
    page.click('#startJingle')
    page.wait_for_function('setTest.T.step>0')
    page.evaluate('document.getElementById("arrange").click()')
    page.wait_for_function('setTest.logs.length>=3')
    page.click('#play')
    page.wait_for_function('!setTest.T.playing')
    pause_step = page.evaluate('setTest.T.step')
    page.wait_for_timeout(350)
    assert page.evaluate('setTest.T.step') == pause_step
    page.click('#play')
    page.wait_for_function("setTest.ARR.section==='前奏'")
    logs = page.evaluate('setTest.logs')
    assert len(logs) == 32 and logs[16][0] == logs[0][0]+1, logs
    assert [row[1] for row in logs] == list(range(16))*2
    assert logs[0][3] > logs[7][3] > logs[15][3] > logs[23][3] > logs[-1][3], logs
    assert logs[-1][3] < .001, logs[-1]
    assert page.evaluate('setTest.ARR.position>=1 && !setTest.T.auto')
    page.evaluate('document.getElementById("arrange").click()')
    assert page.evaluate('!setTest.ARR.enabled')
    assert not errors, errors
    browser.close()
print('Two-bar gain curves, pause/resume, five sections, four meters plus DJ and manual overrides passed.')
