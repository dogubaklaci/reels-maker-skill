#!/usr/bin/env python3
"""Contact sheet of frames at given seconds (check before rendering).  Usage: shoot.py PROJECT 1.0,8.5,20 sheet.jpg"""
import sys
from playwright.sync_api import sync_playwright
from PIL import Image
P=__import__('os').path.abspath(sys.argv[1]); ts=[float(x) for x in sys.argv[2].split(',')]; out=sys.argv[3]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1080,'height':1920}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    pg.goto(f'file://{P}/render.html?t=0'); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(300)
    ims=[]
    for t in ts:
        pg.evaluate(f'renderAt({t})'); ims.append(Image.open(__import__('io').BytesIO(pg.screenshot(type='jpeg',quality=80))).resize((360,640)))
    b.close()
s=Image.new('RGB',(360*len(ims),640)); [s.paste(im,(i*360,0)) for i,im in enumerate(ims)]; s.save(out)
print('errors:',errs or 'none')
