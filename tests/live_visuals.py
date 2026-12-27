"""Check the playable shelf, layered leads, track lighting and scene recalls."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
hook = """
window.liveTest={
  song,T,VJ, get fullSize(){return !GL||cv.width===Math.round(innerWidth*Math.min(devicePixelRatio,2))},scoreOn,audible,UI,sceneHit,putIn,makeLoop,
  get tracks(){return layers.filter(l=>!l.leaving)},
  checkShelf(){
    for(let fi=0;fi<9;fi++){
      UI.filter=fi;
      for(const seed of [22,579,942,6003,8631]){
        UI.seedBase=seed;
        const cards=cardLoops();
        if(!cards.length||new Set(cards.map(l=>l.name)).size!==cards.length)
          throw Error('Duplicate titles: '+fi);
        if(fi<4){
          const rhythms=cards.map(l=>l.steps.map(e=>e?(e.r||1):0).join(','));
          if(new Set(rhythms).size!==rhythms.length)throw Error('Double rhythm: '+fi);
        }
      }
    }
    UI.filter=-1;UI.cards();return true
  }
};
"""
source = (root/'index.html').read_text().replace('})();\n</script></body>', hook+'})();\n</script></body>')
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),
                                 args=['--disable-webgl'] if os.getenv('NO_GL') else [])
    page = browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
    errors = []
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:errors.append(m.text) if 'Shader Error' in m.text else None)
    page.route('http://localhost:3057/',lambda r:r.fulfill(body=source,content_type='text/html'))
    page.goto('http://localhost:3057/')
    page.tap('#startJingle')
    page.wait_for_function('liveTest.T.step>0')
    assert page.evaluate('liveTest.checkShelf()')
    assert page.evaluate('liveTest.tracks.length')==8
    # Hit-test a ribbon through the actual touch surface, including when WebGL is enabled.
    page.evaluate('''()=>{
      const cv=document.querySelector('#stage');
      for(let y=215;y<470;y+=4)for(let x=85;x<305;x+=4){
        if(!liveTest.VJ.pick(x,y)||document.elementFromPoint(x,y)!==cv)continue;
        for(const type of ['pointerdown','pointerup'])
          cv.dispatchEvent(new PointerEvent(type,{clientX:x,clientY:y,pointerType:'touch'}));
        return;
      }
    }''')
    assert page.locator('#insp').is_visible()
    page.tap('#closeInsp')
    page.tap('#mix')
    page.tap('.lrow:not(.master) .m')
    page.wait_for_function('liveTest.tracks.filter(l=>l.light>.01).length===7')
    page.tap('.lrow:not(.master) .m')
    page.tap('.lrow:not(.master) .s')
    page.wait_for_function('liveTest.tracks.filter(l=>l.light>.01).length===1')
    assert not page.evaluate('liveTest.scoreOn()')
    page.tap('.lrow:not(.master) .s')
    page.tap('#mix')
    page.locator('#tabs button').filter(has_text='底鼓').tap()
    assert page.locator('#cards button').count()<=5
    page.evaluate("""()=>{for(const i of [0,1,2,2])document.querySelectorAll('#cards button')[i].click()}""")
    page.wait_for_function('liveTest.tracks[0].name==="半速重拍"&&!liveTest.tracks[0].pendingLoop')
    assert page.evaluate('liveTest.tracks.filter(l=>l.fi===0).length')==1
    page.tap('#closeInsp')
    page.evaluate("""()=>{const x=liveTest;for(const i of [1,2,3])x.putIn(x.makeLoop(7,21,i))}""")
    poly='liveTest.scoreOn()&&liveTest.tracks.filter(l=>l.fi===7&&liveTest.audible(l)).length===3'
    page.wait_for_function(poly)
    page.tap('#closeInsp')
    lead=page.evaluate('liveTest.tracks.filter(l=>l.fi===7)[1].id')
    if not page.locator('#layers').is_visible(): page.tap('#mix')
    page.select_option('#layers #leadSource',str(lead))
    page.wait_for_function(f'liveTest.song.leadId==={lead}')
    assert page.evaluate(poly)
    page.select_option('#leadSource','score')
    page.wait_for_function('liveTest.song.leadId===null')
    if page.locator('#closeMix').is_visible(): page.tap('#closeMix')
    assert page.evaluate(poly)
    page.evaluate('liveTest.sceneHit(3,true)')
    assert page.locator('#acts > button').count()==5
    assert page.locator('#arrange').is_visible()
    assert not page.evaluate("liveTest.VJ.trackColors")
    page.select_option('#colors','tracks')
    assert page.evaluate('liveTest.VJ.trackColors')
    page.tap('#simple')
    assert page.locator('#dock').is_visible()
    page.tap('#library')
    assert page.locator('#dock').is_hidden()
    page.tap('#more')
    assert page.locator('#arrange').is_visible() and page.locator('#nextSong').is_visible()
    page.tap('#mix')
    assert page.locator('#layers').is_visible()
    page.tap('#closeMix')
    assert page.evaluate('liveTest.VJ.trackColors')
    page.select_option('#colors','stage')
    assert not page.evaluate('liveTest.VJ.trackColors')
    page.tap('#simple')
    assert page.locator('#dock').is_visible()
    for mode in ['classic','arena','voyage','tide','silk','orbit']:
        page.tap(f'button[data-view="{mode}"]')
        page.wait_for_timeout(300)
        assert page.evaluate('liveTest.VJ.mode')==mode
        assert page.evaluate('liveTest.fullSize')
        if mode in ['classic','arena']:
            assert not page.evaluate('liveTest.VJ.trackColors')
            page.select_option('#colors','tracks')
            assert page.evaluate('liveTest.VJ.trackColors')
        if mode=='voyage':
            page.wait_for_function('liveTest.VJ.satellites.length===11')
            page.tap('#mix')
            page.tap('.lrow:not(.master) .m')
            page.wait_for_function('liveTest.VJ.satellites.length===10')
            page.tap('.lrow:not(.master) .m')
            page.tap('.lrow:not(.master) .s')
            page.wait_for_function('liveTest.VJ.satellites.length===1')
            page.tap('.lrow:not(.master) .s')
            page.tap('#closeMix')
    page.tap('#focus')
    assert page.locator('#bottom').is_hidden()
    page.tap('#return')
    page.evaluate('liveTest.sceneHit(3,false)')
    page.wait_for_function('liveTest.VJ.mode==="tree"')
    assert page.evaluate('liveTest.scoreOn()')
    page.tap('#openScore')
    page.tap('#exitScore')
    page.wait_for_function('!liveTest.song.score')
    assert page.evaluate('liveTest.tracks.some(l=>l.fi===7&&liveTest.audible(l))')
    assert not errors, errors
    browser.close()
print('Shelf, rapid taps, layered leads, track lights, solo, focus, scene recall and DJ return passed.')
