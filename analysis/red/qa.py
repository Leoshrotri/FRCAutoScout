from playwright.sync_api import sync_playwright
from pathlib import Path
import cv2 as c, numpy as np
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 p=b.new_page(viewport={'width':1270,'height':920},accept_downloads=True)
 p.on('pageerror',lambda e: print(e))
 p.goto(Path('../../outputs/Mirage-Q12.html').resolve().as_uri())
 p.wait_for_function('document.querySelector("video").readyState>=2',timeout=8000)
 p.wait_for_timeout(300)
 p.screenshot(path='page.jpg')
 print(p.evaluate('''() => runs.map(u=>{go(u.end+.015);return [u.i,$("shots").innerText,$("made").innerText,$("rate").innerText]})'''))
 for id in ['others','zoom']:p.click('#'+id)
 imgs=[]
 for t in [19.05,29.3,45.15,74.9,84.8,94.2,106,119.3,131.4,139.4,147.2,156.4,166.7,172.5,174.77]:
  p.evaluate('go(%s)'%t);p.wait_for_function('!v.seeking');p.wait_for_timeout(50)
  f=c.imdecode(np.frombuffer(p.locator('.stage').screenshot(),np.uint8),1)
  imgs.append(c.resize(f,(426,203)))
 c.imwrite('checks.jpg',np.vstack([np.hstack(imgs[i:i+3]) for i in range(0,len(imgs),3)]))
 p.locator('.apex summary').first.click();p.locator('.apex .weak').first.click();print('weak shot',p.evaluate('v.currentTime'))
 with p.expect_download() as dl:p.locator('.dl a').click()
 print('run log',len(Path(dl.value.path()).read_text().splitlines()))
 b.close()
