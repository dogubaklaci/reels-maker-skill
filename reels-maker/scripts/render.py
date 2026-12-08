#!/usr/bin/env python3
"""render.html -> MP4 (30 fps, 1080x1920), parallel workers, then adds mix.wav (loudnorm -14 LUFS) if present.
Usage: render.py PROJECT "OUT name.mp4" [--workers 4]"""
import json, os, subprocess, sys
FPS=30
def part(P,k,K):
    from playwright.sync_api import sync_playwright
    NF=round(json.load(open(f'{P}/cues.json'))['total']*FPS); f0,f1=NF*k//K,NF*(k+1)//K; tmp=f'{P}/part{k}.tmp.mp4'
    with sync_playwright() as p:
        b=p.chromium.launch(); pg=b.new_page(viewport={'width':1080,'height':1920})
        pg.goto(f'file://{P}/render.html?t=0'); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(400)
        ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate',str(FPS),'-c:v','mjpeg','-i','-',
            '-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-r',str(FPS),tmp],stdin=subprocess.PIPE)
        for f in range(f0,f1):
            pg.evaluate(f'renderAt({f/FPS})'); ff.stdin.write(pg.screenshot(type='jpeg',quality=92))
        ff.stdin.close(); b.close()
        if ff.wait()!=0: raise SystemExit(f'ffmpeg failed on part {k}')
    os.replace(tmp,f'{P}/part{k}.mp4')
if __name__=='__main__':
    P=os.path.abspath(sys.argv[1]); OUT=sys.argv[2]; K=int(sys.argv[sys.argv.index('--workers')+1]) if '--workers' in sys.argv else 4
    if '--part' in sys.argv: part(P,int(sys.argv[sys.argv.index('--part')+1]),K); sys.exit()
    procs=[subprocess.Popen([sys.executable,__file__,P,OUT,'--workers',str(K),'--part',str(k)]) for k in range(K)]
    if any(p.wait() for p in procs): sys.exit('a render worker failed')
    open(f'{P}/list.txt','w').write(''.join(f"file 'part{k}.mp4'\n" for k in range(K)))
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',f'{P}/list.txt','-c','copy',f'{P}/video.mp4'],check=True)
    tmp=f'{P}/final.tmp.mp4'
    if os.path.exists(f'{P}/mix.wav'):
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{P}/video.mp4','-i',f'{P}/mix.wav','-map','0:v','-map','1:a','-c:v','copy',
            '-c:a','aac','-b:a','192k','-af','loudnorm=I=-14:TP=-1.5:LRA=11','-shortest',tmp],check=True)
    else: os.replace(f'{P}/video.mp4',tmp)
    os.replace(tmp,OUT); print('ok',OUT)
