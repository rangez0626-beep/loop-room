"""Integration checks for venue presets, deck page keys, missions and trajectory selection."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os, shutil
root=Path(__file__).resolve().parents[1]
src=(root/'index.html').read_text()
hook="""window.rt={gameFrame,scenePrize,dialogue,progress,
get game(){return game},
 get active(){return active},
 get place(){return place},
 get ready(){return active&&T.step>0&&A.ready},
 get info(){return [T.bar,T.step,T.build,T.bridgeStart,buildStatus(),progress,landingAt,document.getElementById('mission').textContent]},
 get mix(){return [H.mood,+$('bpmOut').value,layers.map(l=>l.name),+A.fft.getValue().some(Number.isFinite)]},
 get n(){return pageCount()},
 get bank(){return bank},
 keyAt(j){const pt=pageKeys[j].cap.getWorldPosition(vec()).project(eye);return [(1+pt.x)*innerWidth/2,(1-pt.y)*innerHeight/2]},
 add(){for(let f of [1,3,5,7])addLayer(makeLoop(f,790+f,1));refresh()},project(x,y){const q=desk.localToWorld(vec(dx(x),0,dz(y))).project(eye);return [(1+q.x)*innerWidth/2,(1-q.y)*innerHeight/2]},
 get walk(){return walking&&!trip},
 get staged(){return !walking&&!trip},
 get signal(){return channels.some(c=>c.samples?.some(s=>Math.abs(s)>.00001))}};"""
src=src.replace('return {get active(){return active},frame,drop,scheduleDrop,pollDrop}',hook+'return {get active(){return active},frame,drop,scheduleDrop,pollDrop}')
src=src.replace('let navView=null;', 'let navView=null;window.projection=()=>navView;')
src=src.replace('})();\n</script></body>',"""window.unit={VJ,UI,T,layers,
 get tracks(){return layers},
 get main(){return song.score}};})();\n</script></body>""")
def run():
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--mute-audio'])
  p=b.new_page(viewport={'width':1080,'height':675})
  p.set_default_timeout(30000)
  errors=[]
  def err(x):
   print('ERROR',str(getattr(x,'stack',x))[:1200],flush=True);errors.append(x)
  p.on('pageerror',err);p.on('console',lambda m:err(m.text) if m.type=='error' else None)
  p.route('http://localhost:3061/',lambda r:r.fulfill(body=src,content_type='text/html'))
  p.goto('http://localhost:3061/')
  E=p.evaluate; wait=p.wait_for_function
  p.click('#startRoom');wait('rt.ready&&rt.signal')
  assert E('rt.mix[1]')==124
  E('rt.scenePrize()');p.wait_for_timeout(740)
  E('rt.add()');wait('rt.n>1')
  for n in [1,0]:
   p.mouse.click(*E(f'rt.keyAt({n})'));wait(f'rt.bank==={n}')
  print('Page keys ok',flush=True)
  p.click('[data-place="2"]');print('roof switch',E('[rt.info,rt.mix]'));wait('rt.mix[0]===2&&rt.mix[1]===108')
  print('roof',E('rt.mix'),flush=True)
  E("rt.dialogue(0)");p.click('#respond');E("rt.dialogue(2)");p.click('#respond');wait('rt.game?.kind==="radio"')
  E("""()=>{const d=document.querySelector('#beatGame input');for(let i=34;i<78;i++){d.value=i;d.dispatchEvent(new Event('input'));rt.gameFrame();if(rt.game.prompt.textContent.includes('保持'))break}}""")
  wait("rt.progress[2]===2&&rt.staged")
  p.mouse.click(*E("rt.project(2300,480)"))
  assert E('rt.progress[2]')==2
  wait('rt.info[2]!==null');start_bar=E('rt.info[2].bar')
  wait('rt.progress[2]===4');assert E('rt.info[0]')>=start_bar+2
  print('Two-bar rooftop landing ok',flush=True)
  p.click('[data-place="1"]');wait('rt.mix[0]===7&&rt.mix[1]===96');print('coast',E('rt.mix'),flush=True)
  E("rt.dialogue(0)");p.click('#respond');E("rt.dialogue(2)");p.click('#respond');wait('rt.game?.kind==="tide"')
  for n in [0,2,1,2]:
   E(f'rt.game.steer({n});rt.game.travel=1;rt.gameFrame()')
  assert E('rt.progress[1]')==4
  p.click('[data-place="0"]');wait('rt.mix[0]===4&&rt.n>1');print('restored',E('rt.mix'),flush=True)
  p.click('#exitRoom');p.click('button[data-view="voyage"]');wait('projection()?.active[0]?.arrival===1',timeout=45000)
  target=E("""()=>{const pts=[];for(let y=145;y<400;y+=9)for(let x=313;x<943;x+=13){let l=unit.VJ.pick(x,y);if(l&&!pts.some(p=>p[2]===l.id))pts.push([x,y,l.id])}return pts}""")
  assert target
  p.evaluate("""()=>{for(let y=145;y<400;y+=9)for(let x=313;x<943;x+=13){let l=unit.VJ.pick(x,y);if(!l)continue;const cv=document.querySelector('#stage');for(let name of ['pointermove','pointerdown','pointerup'])cv.dispatchEvent(new PointerEvent(name,{clientX:x,clientY:y}));return}}""")
  assert E('!!unit.UI.sel');print('Inspector ok',flush=True)
  # Stall the main thread repeatedly, then catch up into a scene change.
  for _ in range(4):
   E('()=>{const end=performance.now()+320;while(performance.now()<end){}}')
   p.wait_for_timeout(320)
  assert not errors
  b.close()
if __name__=='__main__':run()

