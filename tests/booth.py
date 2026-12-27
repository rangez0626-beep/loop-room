"""Exercise the first person demo with real audio, raycasting and scene changes."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
source = (root/'index.html').read_text().replace(
    'return {get active(){return active},frame,drop,scheduleDrop,pollDrop}',
    '''window.roomTest={
        get cast(){return [castGroup.visible,actors.length,audience.visible]},
        get playing(){return T.playing},
        get sound(){return A.master&&A.fft.getValue().some(Number.isFinite)},
        get mode(){return VJ.mode},
        get score(){return scoreOn()},
        get levels(){return channels.map(v=>v.vol)},
        get scopes(){return channels.filter(v=>v.scope).length},
        get signal(){return channels.some(c=>c.samples?.some(s=>Math.abs(s)>.00001))},
        get walking(){return walking&&!trip},
        project(x,y){
          const q=desk.localToWorld(vec(dx(x),0,dz(y))).project(eye);
          return [(1+q.x)*innerWidth/2,(1-q.y)*innerHeight/2]
        },
        muted(fi){return layers.some(l=>l.fi===fi&&l.muted)},
        startFlight(){VJ.travel({title:'Test',libraryIndex:1},Tone.immediate())},
        get bank(){return orbital.quaternion.z},
        get center(){return coreU.planet.value},
        get ready(){return orbitReady}
    };return {get active(){return active},frame,drop,scheduleDrop,pollDrop}''')
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'))
    page = browser.new_page(viewport={'width':1000,'height':650})
    page.set_default_timeout(20000)
    errors = []
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('console',lambda m: errors.append(m.text) if m.type=='error' else None)
    page.route('http://localhost:3057/',lambda r:r.fulfill(body=source,content_type='text/html'))
    page.goto('http://localhost:3057/')
    assert page.locator('button[data-view=winter]').count()==0
    assert page.locator('button[data-view=tree]').inner_text()=='圣诞'
    page.click('#startRoom')
    page.wait_for_function('roomTest.signal && roomTest.playing')
    assert page.evaluate('roomTest.scopes')==9
    assert page.is_hidden('#motionKeys')
    page.click('#toolToggle')
    assert page.locator('#motionKeys button:visible').count()==4
    page.click('#roomPeople')
    assert page.evaluate('roomTest.cast')==[False,4,True]
    page.click('#roomPeople')
    assert page.evaluate('roomTest.cast')==[True,4,True]
    assert page.get_attribute('#roomSway','aria-pressed')=='false'
    page.click('#roomSway')
    assert page.get_attribute('#roomSway','aria-pressed')=='true'
    page.click('#roomSway')
    page.click('#roomLight')
    assert page.get_attribute('#roomLight','aria-pressed')=='false'
    page.click('#roomLight')
    page.mouse.click(*page.evaluate('roomTest.project(862,875)'))
    page.wait_for_function('roomTest.muted(0)')
    page.mouse.click(*page.evaluate('roomTest.project(862,875)'))
    page.wait_for_function('!roomTest.muted(0)')
    page.mouse.move(*page.evaluate('roomTest.project(862,603)'))
    page.mouse.down()
    page.mouse.move(*page.evaluate('roomTest.project(862,743)'),steps=4)
    page.mouse.up()
    page.wait_for_function('roomTest.levels[0]<.35')
    for n in range(3):
        page.click(f'button[data-place="{n}"]')
        if os.getenv('ROOM_SHOTS'):
            page.wait_for_timeout(850)
            page.screenshot(path=str(Path(os.environ['ROOM_SHOTS'])/f'Room-{n}.png'))
        page.click('#walkRoom')
        page.wait_for_function('roomTest.walking')
        for i in range(4):
            page.click(f'#guest{i}')
            page.wait_for_selector('#chatBox',state='visible')
            assert page.inner_text('#line')
            page.click('#respond' if i==0 else '#later')
        page.click('#walkRoom')
        page.wait_for_function('!roomTest.walking && document.querySelector("#walkRoom").innerText.includes("走下")')
        assert page.evaluate('roomTest.playing')
        print('Venue',n,'passed',flush=True)
    page.click('#exitRoom')
    page.wait_for_function('roomTest.mode==="orbit" && roomTest.ready && roomTest.sound')
    assert page.evaluate('roomTest.scopes')==0
    # The root element also has data-view and contains all embedded scripts.
    page.click('#foldViews')
    assert page.inner_text('#foldViews')=='星系'
    assert page.locator('#views button[data-view]:visible').count()==0
    assert page.is_visible('#focus')
    page.evaluate('roomTest.startFlight()')
    page.wait_for_function('Math.abs(roomTest.bank)>.02')
    page.wait_for_function('roomTest.bank===0')
    assert page.evaluate('roomTest.center')==0
    page.click('#simple')
    for selector in ['#mix','#library','#more']:
        assert page.is_visible(selector)
        box=page.locator(selector).bounding_box()
        assert 0 <= box['x'] <= 1000-box['width']+.5
    page.click('#foldViews')
    assert page.locator('#views button[data-view]:visible').count()==7
    page.click('#enterRoom')
    page.wait_for_function('roomTest.signal')
    page.click('#exitRoom')
    assert page.evaluate('roomTest.mode==="orbit" && roomTest.playing')
    page.reload()
    page.click('#startJingle')
    page.wait_for_function('roomTest.score')
    page.click('#enterRoom')
    page.wait_for_function('roomTest.signal')
    page.mouse.click(*page.evaluate('roomTest.project(1716,875)'))
    page.wait_for_function('!roomTest.score')
    page.mouse.click(*page.evaluate('roomTest.project(1716,875)'))
    page.wait_for_function('roomTest.score')
    page.click('#exitRoom')
    page.wait_for_function('roomTest.mode==="tree" && roomTest.sound')
    assert not errors, errors
    browser.close()
print('Mixing, navigation, twelve conversations, audio and orbit handoff passed.')
