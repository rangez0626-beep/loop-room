"""Synthetic input only. No microphone access, network uploads or saved recordings."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
source=Path(os.getenv("LR_PAGE",Path(__file__).resolve().parents[1]/"index.html")).read_text()
source=source.replace('setupVocals();','setupVocals();window.sessionTest={song,layers:()=>layers,T,A,vocalAnalysis,vocalGrid,vocalTune,snap,sceneHit,vocalHarmony,scoreChord,vocalMap,playVocal,vocalClock,roomMeter,chordAt,loadSong,applyGains};')
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,args=['--mute-audio','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--enable-unsafe-swiftshader'])
    page=browser.new_page(viewport={'width':1280,'height':800})
    page.set_default_timeout(26000)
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
    page.select_option('#voiceDuration','b2')
    page.click('#voiceRecord')
    page.wait_for_function("voiceStatus.innerText==='预备'")
    assert page.evaluate('sessionTest.T.playing && sessionTest.A.vocalMonitor.gain.value>.99')
    print('count in',page.evaluate('[sessionTest.T.playing,sessionTest.T.bar]'))
    page.wait_for_function("voiceRecord.textContent.includes('结束')")
    page.wait_for_timeout(1600)
    page.wait_for_selector('#voiceResult:visible')
    print(page.locator('#voiceStatus').inner_text(),page.locator('#voiceSummary').inner_text())
    page.click('#vPro')
    assert page.evaluate("fake.getTracks().every(t=>t.readyState==='ended')")
    page.locator('#voiceTune').fill('80')
    page.click('#voiceListen')
    page.wait_for_timeout(300)
    with page.expect_download() as d: page.click('#voiceExport')
    assert d.value.path().read_bytes()[:4]==b'MThd'
    page.click('#voiceApply')
    page.wait_for_function('sessionTest.song.score?.vocal && sessionTest.T.playing')
    page.wait_for_timeout(400)
    assert page.evaluate('Math.abs(sessionTest.song.score.vocal.buffer.duration-2*240/sessionTest.vocalClock().bpm)<.0001')
    print('main',page.evaluate('[sessionTest.song.score.title,sessionTest.song.score.bars,sessionTest.song.score.vocal.buffer.duration,sessionTest.song.score.notes.length]'))
    page.click('#openVoice')
    page.click('#voiceBacking')
    page.click('#voiceRecord')
    page.wait_for_function("voiceRecord.textContent.includes('结束')")
    assert page.evaluate("sessionTest.A.vocalMonitor.gain.value<.001 && sessionTest.T.playing")
    print('silent',page.evaluate("sessionTest.A.vocalMonitor.gain.value"))
    page.wait_for_timeout(1100)
    page.click('#voiceRecord')
    page.wait_for_selector('#voiceResult:visible')
    assert page.locator('#vTakes button').count()==2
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
    page.click('#openVoice')
    page.select_option('#voiceDuration','5')
    page.click('#voiceRecord')
    page.wait_for_function("voiceStatus.innerText==='预备'")
    page.click('#voiceRecord')
    page.wait_for_function("fake.getTracks().every(t=>t.readyState==='ended')")
    page.click('#voiceClose')
    assert not errors,errors
    browser.close()

