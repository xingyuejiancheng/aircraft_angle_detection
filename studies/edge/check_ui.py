from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(viewport={'width':1360,'height':955})
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_content(Path('replay.html').read_text())
 print(errors,p.locator('#cards').inner_text()[:190])
 p.screenshot(path='/tmp/demo-edge.png',full_page=True)
 assert not errors
 for k in p.evaluate('Object.keys(sets)'):
    p.evaluate('(k)=>{choose(k);show(rows.length-1)}',k)
    p.wait_for_function("document.querySelector('img').naturalWidth>0")
 p.evaluate("choose('holdout');show(100)")
 for key in ['up','closeup','tog','fail','overview','next','back','play','play']:p.locator('#'+key).click()
 assert not errors,errors
 print('UI ok')
 if 'video' in sys.argv:
    p.evaluate("choose('holdout');style=0")
    Path('/tmp/shots').mkdir(exist_ok=True)
    for j in range(300):
        p.evaluate('i=>show(i)',j)
        p.wait_for_function('document.querySelector("img").complete')
        p.screenshot(path=f'/tmp/shots/{j:03d}.jpg',type='jpeg',quality=89)
 b.close()
