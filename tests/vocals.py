"""Synthetic input only. No microphone access, network uploads or saved recordings."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
source=Path(os.getenv("LR_PAGE",Path(__file__).resolve().parents[1]/"index.html")).read_text()
source=source.replace('setupVocals();','setupVocals();window.sessionTest={song,layers:()=>layers,T,A,vocalAnalysis,vocalGrid,vocalTune,snap,sceneHit};')
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,args=['--mute-audio','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--enable-unsafe-swiftshader'])
    page=browser.new_page(viewport={'width':1280,'height':800})
    page.set_default_timeout(18000)
    errors=[]
    page.on('pageerror',lambda e:(errors.append(str(e)),print("error",e)))
    page.route('http://localhost:3067/',lambda r:r.fulfill(body=source,content_type='text/html'))
    page.goto('http://localhost:3067/')
    page.evaluate("""() => {
      navigator.mediaDevices.getUserMedia=async()=>{
        const ac=new AudioContext(),dst=ac.createMediaStreamDestination(),osc=ac.createOscillator();
        osc.frequency.value=226;osc.connect(dst);osc.start();window.fake=dst.stream;
        return fake
      }
    }""")
    print('init')
    page.click('#go')
    page.wait_for_function('sessionTest.T.playing')
    page.click('#openVoice')
    page.select_option('#voiceDuration',index=0)
    page.click('#voiceRecord')
    page.wait_for_selector('#voiceResult:visible')
    print(page.locator('#voiceStatus').inner_text(),page.locator('#voiceSummary').inner_text())
    assert page.evaluate("fake.getTracks().every(t=>t.readyState==='ended')")
    page.locator('#voiceTune').fill('80')
    page.click('#voiceListen')
    page.wait_for_timeout(300)
    with page.expect_download() as d: page.click('#voiceExport')
    assert d.value.path().read_bytes()[:4]==b'MThd'
    page.click('#voiceApply')
    page.wait_for_function('sessionTest.song.score?.vocal && sessionTest.T.playing')
    page.wait_for_timeout(400)
    print('main',page.evaluate('[sessionTest.song.score.title,sessionTest.song.score.bars,sessionTest.song.score.vocal.buffer.duration,sessionTest.song.score.notes.length]'))
    page.click('#openVoice')
    page.click('#voiceRecord')
    page.wait_for_function("voiceRecord.textContent.includes('结束')")
    page.wait_for_timeout(1100)
    page.click('#voiceRecord')
    page.wait_for_selector('#voiceResult:visible')
    page.select_option('#voiceRole','8')
    page.select_option('#voiceFormat','midi')
    page.click('#voiceListen')
    page.click('#voiceApply')
    page.wait_for_function('sessionTest.layers().some(l=>l.vocal && l.live && l.fi===8)')
    assert page.evaluate('!!sessionTest.song.score?.vocal')
    print('midi layer',page.evaluate("sessionTest.layers().find(l=>l.vocal).name"))
    page.click('#openVoice')
    page.click('#voiceRecord')
    page.wait_for_function("voiceRecord.textContent.includes('结束')")
    page.click('#voiceClose')
    page.wait_for_function("fake.getTracks().every(t=>t.readyState==='ended') && sessionTest.T.playing")
    for w in [390,320,820,1180]:
        page.set_viewport_size({'width':w,'height':760})
        page.wait_for_timeout(100)
        print(w,page.evaluate("[openVoice,openScore,enterRoom,play,focus].slice(0,4).map(e=>[e.offsetWidth,Math.round(e.getBoundingClientRect().x)])"))
    assert not errors,errors
    browser.close()

