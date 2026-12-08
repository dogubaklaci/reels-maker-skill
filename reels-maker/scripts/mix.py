#!/usr/bin/env python3
"""Original music + sound effects + narration -> mix.wav (44.1 kHz stereo). Nothing copyrighted: everything is synthesized.
Usage: mix.py PROJECT            (reads cues.json, vo/*.npy, audio_plan.json)

Time expressions (anywhere a time is expected):
  2.5 | "C:h2" (line start) | "END:p1" (line end) | "SUB:x1" (1st " | " split in line) | "SUB:x1#1" (2nd) | "TOTAL"
  each may end with +/-offset, e.g. "C:h2+0.75", "TOTAL-1.5"

audio_plan.json
{
 "style": "lofi" | "cinematic" | "none",
 "music_level": 0.42,  "duck": 0.6,            # music under voice; duck = how much music dips while voice speaks
 # lofi:
 "bpm": 96, "progression": "minor_lofi",         # presets: minor_lofi, major_lofi, dark_minor, uplifting
 "music_start": "C:p1-0.25", "music_end": "TOTAL",
 "breaks": [["C:w1-0.3","C:r0-0.3"]],           # drums out + low-pass (reflective moment)
 "light":  [["C:r0-0.3","C:c1-0.3"]],           # kick + hats only
 # cinematic: pads you place yourself (note names), optional sea ambience via sfx
 "chords": [{"from":0,"to":"C:b1","notes":["D2","A2","D3","F3","A3"],"gain":0.05,"bright":0}],
 "sfx": [ {"type":"impact","at":"C:h2+0.75","gain":0.8}, {"type":"ticks","at":"SUB:e2","n":14,"step":0.08},
          {"type":"taiko","at":"C:e1","every":0.6,"until":"C:t1"} ]
}
sfx types: whoosh riser(until) impact boom explosion glide(f0,f1,dur) ticks(n,step) ding(notes) lose pop click
           heartbeat taiko plink sea(until)      — every sfx accepts "gain", and "every"+"until" to repeat.
"""
import json, re, sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
P=sys.argv[1]; SR=44100
TL=json.load(open(f'{P}/cues.json')); PLAN=json.load(open(f'{P}/audio_plan.json'))
TOTAL=TL['total']; N=int(TOTAL*SR)+SR; rng=np.random.default_rng(3)
def T(x):
    if isinstance(x,(int,float)): return float(x)
    m=re.fullmatch(r'\s*(C|END|SUB|TOTAL)(?::(\w+)(?:#(\d+))?)?\s*([+-]\s*[\d.]+)?\s*',x)
    if not m: raise ValueError(f'bad time: {x}')
    k,key,n,off=m.groups(); off=float(off.replace(' ','')) if off else 0
    base={'C':lambda:TL['cue'][key][0],'END':lambda:TL['cue'][key][1],'SUB':lambda:TL['sub'][key][int(n or 0)],'TOTAL':lambda:TOTAL}[k]()
    return base+off
def flt(x,f,kind='low',o=2): return sosfilt(butter(o,f,kind,fs=SR,output='sos'),x)
n2f=lambda n:440*2**((n-69)/12)
NOTE={'C':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'F':5,'F#':6,'Gb':6,'G':7,'G#':8,'Ab':8,'A':9,'A#':10,'Bb':10,'B':11}
midi=lambda s:12*(int(s[-1])+1)+NOTE[s[:-1]]
M=np.zeros((2,N)); FX=np.zeros((2,N))
def add(buf,sig,t0,g=1.0,pan=0.0):
    i=int(t0*SR)
    if i<0: sig=sig[-i:]; i=0
    if i>=N: return
    j=min(N,i+len(sig)); s=sig[:j-i]*g
    buf[0,i:j]+=s*np.sqrt(.5*(1-pan)); buf[1,i:j]+=s*np.sqrt(.5*(1+pan))
tt=lambda d:np.arange(int(d*SR))/SR

# ---------------- instruments ----------------
def kick(t0,g=.9):
    t=tt(.45); f=48+110*np.exp(-t*28); add(M,np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*7)+.15*np.exp(-t*300)*rng.standard_normal(len(t)),t0,g)
def snare(t0,g=.32):
    t=tt(.3); add(M,flt(rng.standard_normal(len(t)),[1200,6000],'band')*np.exp(-t*16)+.5*np.sin(2*np.pi*190*t)*np.exp(-t*30),t0,g,.05)
def hat(t0,g=.07):
    t=tt(.08); add(M,flt(rng.standard_normal(len(t)),7000,'high')*np.exp(-t*60),t0,g,.3)
def bass(note,t0,d,g=.32):
    t=tt(d+.1); f=n2f(note); s=np.sin(2*np.pi*f*t)+.25*np.sin(4*np.pi*f*t)
    add(M,np.tanh(1.5*s)*np.minimum(1,t/.01)*np.clip((d+.1-t)/.12,0,1)*np.exp(-t*.8),t0,g)
def keys(notes,t0,g=.075,dec=2.2):
    t=tt(dec+.5); s=np.zeros(len(t))
    for k,n in enumerate(notes):
        f=n2f(n)*(1+.0015*(k-1.5)); s+=np.sin(2*np.pi*f*t)+.28*np.sin(4*np.pi*f*t)*np.exp(-t*3)+.08*np.sin(6*np.pi*f*t)*np.exp(-t*6)
    s*=np.exp(-t/dec)*np.minimum(1,t/.006)*(1+.15*np.sin(2*np.pi*4.6*t)); add(M,s/len(notes),t0,g,-.15); add(M,s/len(notes),t0+.011,g*.8,.25)
def pad(notes,t0,t1,g=.05,att=1.4,rel=1.8,cut=1300):
    n=int((t1-t0+rel)*SR); t=np.arange(n)/SR; out=np.zeros(n)
    for k,nn in enumerate(notes):
        f=n2f(midi(nn))
        for det in (-.11,0,.09): out+=(2*((t*f*2**(det/12)+rng.random())%1)-1)/(1+.15*k)
    out=flt(out,cut); env=np.minimum(1,t/att)*np.where(t<t1-t0,1,np.clip(1-(t-(t1-t0))/rel,0,1))
    out*=env*(1+.06*np.sin(2*np.pi*.17*t))/max(1,len(notes)); add(M,out,t0,g,-.25); add(M,out,t0+.013,g,.25)

PROG={'minor_lofi':[([57,60,64,67],45),([53,57,60,64],41),([48,52,55,59],36),([55,59,62,64],43)],   # Am7 Fmaj7 Cmaj7 G6
      'major_lofi':[([60,64,67,71],48),([57,60,64,67],45),([53,57,60,64],41),([55,59,62,65],43)],   # Cmaj7 Am7 Fmaj7 G7
      'dark_minor':[([50,53,57,60],38),([46,50,53,57],34),([43,46,50,53],31),([45,49,52,55],33)],   # Dm7 Bbmaj7 Gm7 A7
      'uplifting': [([55,59,62,66],43),([52,55,59,62],40),([48,52,55,59],36),([50,54,57,60],38)]}   # Gmaj7 Em7 Cmaj7 D7
style=PLAN.get('style','lofi')
if style=='lofi':
    B=60/PLAN.get('bpm',96); start=T(PLAN.get('music_start',0)); end=T(PLAN.get('music_end','TOTAL'))
    prog=PROG[PLAN.get('progression','minor_lofi')]
    breaks=[(T(a),T(b)) for a,b in PLAN.get('breaks',[])]; light=[(T(a),T(b)) for a,b in PLAN.get('light',[])]
    inr=lambda t,R:any(a<=t<b for a,b in R)
    bar=0; t0=start
    while t0<end-1.2:
        ch,root=prog[bar%4]; br,li=inr(t0,breaks),inr(t0,light)
        keys(ch,t0); keys(ch,t0+1.5*B,.05,1.2)
        bass(root,t0,1.4*B); bass(root,t0+2.5*B,.4*B,.26); bass(root+(7 if bar%2 else 12),t0+3*B,.8*B,.22)
        if not br:
            kick(t0); kick(t0+2.5*B,.6)
            if not li: kick(t0+2*B,.85); snare(t0+B); snare(t0+3*B)
            for i in range(8): hat(t0+i*B/2+(.055 if i%2 else 0),.07 if i%2 else .05)
        bar+=1; t0+=4*B
    keys(prog[0][0][:3]+[prog[0][0][0]+12],end-1.6,.09,3)
    cr=np.zeros(N); idx=rng.integers(0,N,int(TOTAL*14)); cr[idx]=rng.uniform(-1,1,len(idx)); cr=flt(cr,3000)*.35; M[0]+=cr; M[1]+=cr
    M[0]=flt(M[0],6500); M[1]=flt(M[1],6500)
    for a,b in breaks:
        for c in range(2):
            lp=flt(M[c],900); i0,i1=int(a*SR),int(b*SR); r=int(.4*SR); w=np.zeros(N); w[i0:i1]=1
            w[i0:i0+r]=np.linspace(0,1,r); w[i1-r:i1]=np.linspace(1,0,r); M[c]=M[c]*(1-w)+lp*w
elif style=='cinematic':
    for ch in PLAN.get('chords',[]): pad(ch['notes'],T(ch['from']),T(ch['to']),ch.get('gain',.05),cut=1300+ch.get('bright',0))
    irn=int(2.8*SR); ti=np.arange(irn)/SR
    for c in range(2):
        ir=flt(rng.standard_normal(irn)*np.exp(-ti*2.3),4000); ir/=np.sqrt((ir**2).sum()); M[c]=M[c]*.75+fftconvolve(M[c],ir)[:N]*.45

# ---------------- sound effects ----------------
def s_whoosh(t0,g=.15,d=.45):
    t=tt(d); add(FX,flt(rng.standard_normal(len(t)),[400,5000],'band')*np.sin(np.pi*t/d)**2,t0-d*.6,g)
def s_riser(t0,g=.15,until=None):
    d=max(.2,(until or t0+1)-t0); t=tt(d); n=rng.standard_normal(len(t)); out=np.zeros(len(t)); seg=int(.05*SR)
    for i in range(0,len(t),seg): f=300+5000*(i/len(t))**2; out[i:i+seg]=flt(n[i:i+seg],[f,f*1.6+100],'band')
    add(FX,out*(t/d)**2,t0,g)
def s_impact(t0,g=.8):
    t=tt(1.6); f=40+120*np.exp(-t*20); add(FX,np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*2.6)+flt(rng.standard_normal(len(t)),300)*np.exp(-t*8)*.6,t0,g)
def s_boom(t0,g=.9,dec=1.4):
    t=tt(dec*3); f=38+72*np.exp(-t*7); add(FX,np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/dec*2.2)+flt(rng.standard_normal(len(t)),260)*np.exp(-t*7)*.4,t0,g)
def s_explosion(t0,g=.9):
    s_boom(t0,g,1.6); t=tt(3.5); r=flt(rng.standard_normal(len(t)),420,'low',3)*np.exp(-t*1.3)*(1-np.exp(-t*60)); add(FX,r,t0,g*.55)
def s_glide(t0,g=.12,f0=700,f1=90,dur=1.0):
    t=tt(dur); f=f0*(f1/f0)**(t/dur); add(FX,np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*1.2)*np.minimum(1,t/.01),t0,g)
def s_tick(t0,g=.05):
    t=tt(.03); add(FX,np.sin(2*np.pi*2600*t)*np.exp(-t*220),t0,g,.2)
def s_ticks(t0,g=.05,n=12,step=.08):
    for i in range(n): s_tick(t0+i*step,g)
def s_ding(t0,g=.09,notes=(84,88)):
    for k,n in enumerate(notes): t=tt(1.0); add(FX,(np.sin(2*np.pi*n2f(n)*t)+.2*np.sin(4*np.pi*n2f(n)*t))*np.exp(-t*4),t0+k*.09,g)
def s_lose(t0,g=.13):
    t=tt(.35); f=900*np.exp(-t*4.5); add(FX,np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*8)*np.minimum(1,t/.004),t0,g,-.1)
def s_pop(t0,g=.1):
    t=tt(.12); f=500+900*np.exp(-t*60); add(FX,np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*35),t0,g)
def s_click(t0,g=.18):
    t=tt(.05); add(FX,flt(rng.standard_normal(len(t)),2000,'high')*np.exp(-t*150)+np.sin(2*np.pi*1800*t)*np.exp(-t*120),t0,g)
def s_heartbeat(t0,g=.8):
    for o,gg in ((0,1),(.22,.65)): t=tt(.5); add(FX,np.sin(2*np.pi*(48+20*np.exp(-t*30))*t)*np.exp(-t*11),t0+o,g*gg)
def s_taiko(t0,g=.3):
    t=tt(.8); f=55+45*np.exp(-t*18); add(FX,np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*5.5)+flt(rng.standard_normal(len(t)),900)*np.exp(-t*40)*.3,t0,g)
def s_plink(t0,g=.05):
    t=tt(1.2); add(FX,(np.sin(2*np.pi*1174.7*t)+.35*np.sin(2*np.pi*2349*t))*np.exp(-t*4.5),t0,g,rng.uniform(-.3,.3))
def s_sea(t0,g=.06,until=None):
    d=max(1,(until or t0+5)-t0); t=tt(d); b=flt(flt(np.cumsum(rng.standard_normal(len(t))),30,'high'),500); b/=np.abs(b).max()+1e-9
    add(FX,b*np.minimum(1,t/1.5)*np.minimum(1,(d-t)/1.5)*(.6+.4*np.sin(2*np.pi*.12*t)**2),t0,g)
for e in PLAN.get('sfx',[]):
    fn=globals()['s_'+e['type']]; kw={k:(T(v) if k=='until' else v) for k,v in e.items() if k not in ('type','at','every','gain')}
    if 'gain' in e: kw['g']=e['gain']
    if 'notes' in kw: kw['notes']=tuple(kw['notes'])
    if 'every' in e and e['type']!='sea' :
        t=T(e['at']); u=kw.pop('until')
        while t<u: fn(t,**kw); t+=e['every']
    else: fn(T(e['at']),**kw)

# ---------------- voice + mix ----------------
sr=TL['sr']; vo=np.zeros(N)
for k,(a,b) in TL['cue'].items():
    x=np.load(f'{P}/vo/{k}.npy').astype(np.float64); x=resample_poly(x,SR,sr) if sr!=SR else x; i=int(a*SR); vo[i:i+len(x)]+=x[:N-i]
vo=flt(vo,85,'high'); vo/=np.abs(vo).max()+1e-9; vo=np.tanh(vo*1.6)/np.tanh(1.6)
irn=int(.35*SR); ti=np.arange(irn)/SR; ir=rng.standard_normal(irn)*np.exp(-ti*14); ir/=np.sqrt((ir**2).sum()); vo=vo+fftconvolve(vo,ir)[:N]*.05
duck=1-PLAN.get('duck',.6)*np.clip(flt(np.abs(vo),5,'low',1)/.05,0,1)
if np.abs(M).max()>0: M=M/np.abs(M).max()*PLAN.get('music_level',.42)*duck
if np.abs(FX).max()>0: FX=FX/max(1,np.abs(FX).max())*PLAN.get('sfx_level',.55)
out=(M+FX+np.stack([vo,vo])*.9)[:,:int(TOTAL*SR)]; f=int(.8*SR); out[:,-f:]*=np.linspace(1,0,f)
out/=np.abs(out).max()/.95; sf.write(f'{P}/mix.wav',out.T,SR); print('ok mix.wav',round(TOTAL,2),'s')
