"""Simple synthetic string timing monitor, not a sampled guitar."""
import argparse
from pathlib import Path
import numpy as np
from scipy.io.wavfile import write
from common import notes, mido

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("midi")
p.add_argument("wav",type=Path)
p.add_argument("--square",action="store_true",help="collapse strums to nearest eighth and flatten dynamics")
p.add_argument("--bank",type=Path,help="JSON map: MIDI root number to list of sample paths")
a = p.parse_args()
import subprocess
import json
bank = {}
used = {}
if a.bank:
    for root,files in json.loads(a.bank.read_text(encoding="utf-8-sig")).items():
        if not isinstance(files,list) or not files:
            p.error("each root needs a list of sample files")
        bank[int(root)] = []
        used[int(root)] = 0
        for name in files:
            path = (a.bank.parent/name).resolve()
            raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-ar","44100","-ac","1","-f","f32le","pipe:1"])
            sample = np.frombuffer(raw,dtype="<f4")
            if not np.any(sample):
                p.error("empty sample")
            bank[int(root)].append(sample)
rows, tempos = notes(a.midi)
if not rows or len(set(tempos.values()))!=1:
    p.error("need constant tempo notes")
sec = tempos[0]/1e6
sr = 44100
audio = np.zeros(int((max(t+d for t,d,*_ in rows)*sec+1)*sr))
bend = {i:[(-1,0)] for i in range(16)}
mid = mido.MidiFile(a.midi)
for m in mid.tracks:
    tick = 0
    span = 2
    for msg in m:
        tick += msg.time
        if msg.type=="control_change" and msg.control==6:
            span = msg.value
        if msg.type=="pitchwheel":
            bend[msg.channel].append((tick/mid.ticks_per_beat*sec,msg.pitch*span/8192))
for t,d,n,v,tr,ch in rows:
    if a.square:
        t,v = round(t*2)/2,85
    start = round(t*sec*sr)
    b = np.array(sorted(bend[ch]))
    x = np.arange(round((d*sec+.09)*sr))/sr
    pitch = n+np.interp(x+t*sec,b[:,0],b[:,1])
    phase = np.cumsum(2*np.pi*440*2**((pitch-69)/12)/sr)
    amp = np.minimum(1,x*650)*np.exp(-1.9*x-65*np.maximum(x-d*sec,0))
    if bank:
        root = min(bank,key=lambda k:abs(k-n))
        samples = bank[root]
        sample = samples[used[root]%len(samples)]
        used[root] += 1
        pos = np.cumsum(2**((pitch-root)/12))-1
        voice = np.interp(pos,np.arange(len(sample)),sample,right=0)
        voice *= np.exp(-65*np.maximum(x-d*sec,0))
    else:
        voice = amp*sum(np.sin(i*phase)*np.exp(-i*x)/i**1.4 for i in range(1,10))
    audio[start:start+len(x)] += voice*(v/100)**1.4
with a.wav.open("xb") as f:
    write(f,sr,(audio*28000/max(1e-8,abs(audio).max())).astype(np.int16))
