"""Local audio to notes, beat grid, key, chord and spectral candidates."""
import argparse
import subprocess
from pathlib import Path
import numpy as np
from scipy import signal
import onnxruntime as ort
from common import dump, save, mido
from fetch_model import MODEL, verify

SR = 22050
NAMES = "C C# D D# E F F# G G# A A# B".split()


def decode(x, model, threshold, low, high):
    cfg = ort.SessionOptions()
    cfg.intra_op_num_threads = 2
    session = ort.InferenceSession(verify(Path(model).read_bytes()), cfg)
    pad = 15*256
    size = 43844
    hop = size - 2*pad
    data = np.pad(x, (pad, size))
    frames = []
    for start in range(0, len(x), hop):
        a, b = session.run(["StatefulPartitionedCall:1", "StatefulPartitionedCall:2"],
                           {session.get_inputs()[0].name: data[None, start:start+size, None]})
        frames.append(np.stack([a[0,15:-15], b[0,15:-15]], axis=2))
    dt = hop / 142 / SR
    matrix = np.concatenate(frames)[:int(np.ceil(len(x)/SR/dt))]
    result = []
    for pitch in range(low, high+1):
        level, attack = matrix[:,pitch-21].T
        peaks = signal.find_peaks(attack, height=threshold, distance=6, prominence=.10)[0]
        gate = max(.12, threshold*.55)
        # Retain held notes at the crop boundary and clear frame-only attacks.
        regions = np.flatnonzero(np.diff(np.r_[0, level >= gate].astype(int)) == 1)
        starts = sorted(set(peaks) | {i for i in regions if not np.any(abs(peaks-i)<=5)})
        for i, j in zip(starts, starts[1:]+[len(level)]):
            end = i
            while end < j and (end < i+2 or level[end] >= gate or np.any(level[end+1:min(j,end+3)] >= gate)):
                end += 1
            score = float(level[i:end].max())
            if end-i >= 5 and score >= threshold*.85:
                result.append((round(i*dt,4), round(min(len(x)/SR,end*dt),4), pitch, round(score,3)))
    return sorted(result)


def pulse(x):
    mag = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x,1024)[::256]*np.hanning(1024)))
    flux = np.maximum(0,np.diff(np.log1p(mag),axis=0)).sum(axis=1)
    ac = signal.correlate(flux-flux.mean(),flux-flux.mean())[len(flux)-1:]
    lags = np.arange(28,min(87,len(ac)))
    lag = lags[np.argmax(ac[lags])]
    return round(60*SR/256/int(lag),2)


def harmony(rows, bpm, length, offset):
    total = np.zeros(12)
    chords = []
    for t in np.arange(offset,length,120/bpm):
        hist = np.zeros(12)
        for a,b,n,w in rows:
            hist[n%12] += max(0,min(t+120/bpm,b)-max(t,a))*w
        total += hist
        candidates = []
        for root, name in enumerate(NAMES):
            for third, suffix in [(4,""),(3,"m")]:
                v = hist[[(root+i)%12 for i in (0,third,7)]]
                candidates.append((float(v.sum()+v.min()), name+suffix, v.min()>0))
        _, chord, valid = max(candidates)
        chords.append([round(float(t),3),chord if valid else "?"])
    keys = []
    for suffix, profile in [(" major",[6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]),
                            (" minor",[6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])]:
        for i, name in enumerate(NAMES):
            keys.append((float(np.corrcoef(total,np.roll(profile,i))[0,1]) if total.std() else 0,name+suffix))
    return [k for _,k in sorted(keys,reverse=True)[:2]] if np.count_nonzero(total)>=3 else [], chords


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("audio")
    p.add_argument("out", type=Path)
    p.add_argument("--solo",action="store_true")
    p.add_argument("--model", default=MODEL)
    for k,v in dict(start=0., seconds=240., bpm=0., threshold=.48, low=21, high=108, grid=0, strength=.5, offset=0.).items():
        p.add_argument("--"+k,type=type(v),default=v)
    a = p.parse_args()
    if not (0 <= a.start and 0 < a.seconds <= 600 and 21<=a.low<=a.high<=108 and 0<a.threshold<1 and 0<=a.strength<=1 and 0<=a.grid<=32 and 0<=a.offset<a.seconds and (a.bpm==0 or 10<=a.bpm<=500)):
        p.error("invalid range")
    raw = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-ss",str(a.start),"-i",str(Path(a.audio).resolve()),"-t",str(a.seconds),"-map","0:a:0","-ar",str(SR),"-ac","1","-f","f32le","pipe:1"])
    x = np.frombuffer(raw,dtype="<f4")
    if len(x)<SR or max(abs(x))<1e-6 or not np.isfinite(x).all():
        p.error("need >= 1 second of non-silent audio")
    bpm = a.bpm or pulse(x[:SR*45])
    rows = decode(x/max(abs(x))*.85,a.model,a.threshold,a.low,a.high)
    if not rows:
        p.error("no notes detected, check source/range/threshold")
    raw_count = len(rows)
    candidates = rows
    if a.solo:
        rows = []
        for r in sorted(candidates,key=lambda r:-r[3]):
            if not any(min(r[1],y[1])-max(r[0],y[0]) > .035 or abs(r[0]-y[0])<.06 for y in rows):
                rows.append(r)
        rows.sort()
        rows = [(t,min(end,rows[i+1][0] if i+1<len(rows) else end),n,w)
                for i,(t,end,n,w) in enumerate(rows)]
    key, chords = harmony(candidates,bpm,len(x)/SR,a.offset)
    f, power = signal.welch(x,SR,nperseg=4096)
    bands = [0,120,400,2000,6000,11026]
    report = dict(source_start=a.start,bpm=bpm,estimated=not a.bpm,key_candidates=key,
                  chords=chords, rms_dbfs=float(10*np.log10(np.mean(x*x))),peak_dbfs=float(20*np.log10(abs(x).max())),
                  power_fraction={str(i):float(power[(f>=i)&(f<j)].sum()/max(power.sum(),1e-20)) for i,j in zip(bands,bands[1:])},
                  candidates=candidates if a.solo else [],columns=["start_s","end_s","midi","frame_score"],notes=rows)
    events = []
    last = {}
    for t,end,n,w in reversed(rows):
        beat = t*bpm/60
        if a.grid:
            phase = (t-a.offset)*bpm/60
            beat = max(0,beat+a.strength*(round(phase*a.grid)/a.grid-phase))
        stop = min(last.get(n,1e9), max(beat+1/480,end*bpm/60))
        if stop-beat < .001:
            continue
        events.extend([(beat,mido.Message("note_on",note=n,velocity=min(120,round(32+86*w)))),
                       (stop,mido.Message("note_off",note=n))])
        last[n] = beat
    a.out.mkdir(parents=True)
    dump(a.out/"analysis.json", report)
    save(a.out/"notes.mid",bpm,{"Draft":events})
    print(raw_count,"candidates", len(events)//2,"MIDI notes",bpm,"BPM",key)


if __name__=="__main__":
    main()
