#!/usr/bin/env python3
"""scene.html (with __CUES__) -> OUT html for the user + render.html (fonts from local npm copies, for headless capture).
Usage: build_html.py PROJECT OUT.html"""
import json, os, re, subprocess, sys
P,OUT=sys.argv[1],sys.argv[2]
s=open(f'{P}/scene.html').read().replace('__CUES__',json.dumps(json.load(open(f'{P}/cues.json'))))
open(OUT,'w').write(s)
cache=os.path.expanduser('~/.cache/reels/fonts'); os.makedirs(cache,exist_ok=True)
def local(m):
    fam=m.group(1); d=f'{cache}/{fam}'
    if not os.path.isdir(d):
        r=subprocess.run(['npm','pack',f'@fontsource/{fam}@5','--silent'],cwd=cache,capture_output=True,text=True)
        tgz=r.stdout.strip().splitlines()[-1]; os.makedirs(d)
        subprocess.run(['tar','xzf',f'{cache}/{tgz}','-C',d,'--strip-components=1'],check=True)
    return f'file://{d}/'
out=re.sub(r'https://cdn\.jsdelivr\.net/npm/@fontsource/([a-z0-9-]+)@5/',local,s)
for f in re.findall(r'file://([^"\']+\.css)',out):
    if not os.path.exists(f):
        d=os.path.dirname(f); have=sorted(x for x in os.listdir(d) if re.fullmatch(r'\d+(-italic)?\.css',x))
        print('WARNING missing font file',os.path.basename(f),'for',os.path.basename(d),'- available:',' '.join(have))
open(f'{P}/render.html','w').write(out)
print('ok',OUT)
