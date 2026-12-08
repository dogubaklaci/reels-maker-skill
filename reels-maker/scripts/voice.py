#!/usr/bin/env python3
"""Narration + timeline.  lines.json -> vo/<id>.npy clips + cues.json

lines.json: [{"id":"h1","text":"You got a raise.","gap":0.15,"length":0.92}, ...]
  gap    : silence before the line (s). Scene changes ~0.6-0.75, same scene 0.25-0.35, dramatic pause 0.4.
  length : Piper length_scale (1.0 normal, <1 faster, >1 slower). Hook lines ~0.9.
  text   : split with " | " to get exact sync points inside a line, e.g.
           "Then came a nicer apartment. | Plus four hundred."  -> cues.json sub["x1"] = [time "Plus" starts]
cues.json: {"cue":{id:[start,end]}, "sub":{id:[t,...]}, "total":sec, "sr":..., "voice":...}
Usage: voice.py PROJECT [--voice en_US-ryan-high] [--tail 1.8]
"""
import argparse, json, os, sys, numpy as np
ap=argparse.ArgumentParser(); ap.add_argument('project'); ap.add_argument('--voice',default='en_US-ryan-high')
ap.add_argument('--tail',type=float,default=1.8); ap.add_argument('--gap',type=float,default=.3); ap.add_argument('--length',type=float,default=1.0)
a=ap.parse_args(); P=a.project
model=os.path.expanduser(f'~/.cache/reels/voices/vits-piper-{a.voice}/{a.voice}.onnx')
if not os.path.exists(model): sys.exit(f'voice not found, run: bash setup.sh {a.voice}')
import warnings; warnings.filterwarnings('ignore')
from piper import PiperVoice, SynthesisConfig
v=PiperVoice.load(model); sr=v.config.sample_rate
os.makedirs(f'{P}/vo',exist_ok=True)
def synth(text,ls):
    x=np.concatenate([c.audio_float_array for c in v.synthesize(text,syn_config=SynthesisConfig(length_scale=ls,noise_scale=.62,noise_w_scale=.75))])
    i=np.where(np.abs(x)>0.02)[0]; return x[max(0,i[0]-150):i[-1]+int(.06*sr)]
t=0.0; cue={}; sub={}
for L in json.load(open(f'{P}/lines.json')):
    parts=[p.strip() for p in L['text'].split('|') if p.strip()]; ls=L.get('length',a.length)
    clips=[]; offs=[]; pos=0
    for i,p in enumerate(parts):
        if i:
            g=np.zeros(int(L.get('part_gap',.12)*sr),np.float32); clips.append(g); pos+=len(g); offs.append(pos/sr)
        c=synth(p,ls); clips.append(c); pos+=len(c)
    x=np.concatenate(clips).astype(np.float32); np.save(f"{P}/vo/{L['id']}.npy",x)
    t+=L.get('gap',a.gap); d=len(x)/sr
    cue[L['id']]=[round(t,3),round(t+d,3)]
    if offs: sub[L['id']]=[round(t+o,3) for o in offs]
    print(f"{L['id']:>4}  {t:6.2f} → {t+d:6.2f}  {L['text'][:60]}"); t+=d
json.dump({'cue':cue,'sub':sub,'total':round(t+a.tail,2),'sr':sr,'voice':a.voice},open(f'{P}/cues.json','w'),indent=1)
print('total',round(t+a.tail,2),'s')
