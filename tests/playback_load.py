"""Measure transport headroom and frame intervals in one local Chromium session.

Set CHROMIUM to a browser path if needed. This reports scheduling on the main
thread. It cannot measure gaps at the physical audio output.
"""
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

html = (Path(__file__).resolve().parents[1] / 'index.html').read_text()
# Instrument this test copy only. Compare the scheduled sound time with the
# audio context's actual time, without Tone's intentional look-ahead.
html = html.replace('function tick(time){',
    'function tick(time){window.probe?.lead.push((time-Tone.immediate())*1000);')
html = html.replace('function frame(){', 'function frame(){window.probe?.mark();')
hook = """
window.probe={
  frames:[],lead:[],last:0,start:0,
  mark(){
    const now=performance.now();
    if(this.last)this.frames.push(now-this.last);
    this.last=now
  },
  read(){
    const a=this.frames.sort((x,y)=>x-y),b=this.lead,now=performance.now();
    const report={
      view:VJ.mode, seconds:(now-this.start)/1000,
      fps:Math.round(a.length*1000/(now-this.start)),p95:Math.round(a[Math.floor(a.length*.95)]),
      max:Math.round(a.at(-1)),ticks:b.length,late:b.filter(x=>x<0).length,
      margin:Math.round(Math.min(...b)),state:Tone.getContext().state,
      heap:Math.round(performance.memory.usedJSHeapSize/1048576),
      orbit:!GL||VJ.mode!=='orbit'||orbitReady, active:A.fft.getValue().some(Number.isFinite)
    };
    this.last=this.start=now;this.frames=[];this.lead=[];
    return report
  }
};
"""
end = '})();\n</script></body>'
assert end in html
html = html.replace(end,hook+end)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),
                                 args=['--enable-precise-memory-info'])
    page = browser.new_page(viewport={'width':1440,'height':900}, device_scale_factor=2)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if 'Shader Error' in m.text else None)
    page.route('http://localhost:3057/',lambda r:r.fulfill(body=html,content_type='text/html'))
    page.goto('http://localhost:3057/')
    page.click('#startJingle')
    page.wait_for_function("window.probe && !document.querySelector('#intro')")
    page.evaluate('probe.read()')
    page.click('#arrange')
    totals = []
    for mode, seconds in [('tree',22),('arena',15),('voyage',16),('orbit',20),
                          ('tide',9),('silk',9),('arena',8),('orbit',12),('tree',14)]:
        page.evaluate('m=>document.querySelector("button[data-view="+m+"]").click()',mode)
        if mode=='orbit':
            page.click('#nextSong')
        page.wait_for_timeout(1000*seconds)
        row = page.evaluate('probe.read()')
        print(row,flush=True)
        assert row['view']==mode and row['orbit'] and row['fps']>0, row
        assert row['ticks']>0 and row['state']=='running' and row['active'], row
        assert not errors, errors
        totals.append(row)
    print('Total seconds %.1f, ticks %d, late %d, minimum margin %d ms' % (
        sum(r['seconds'] for r in totals),sum(r['ticks'] for r in totals),
        sum(r['late'] for r in totals),min(r['margin'] for r in totals)))
    browser.close()
