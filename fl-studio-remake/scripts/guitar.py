"""Compile beat-based guitar tablature to per-string MIDI."""
import argparse
import json
from pathlib import Path
from common import mido, save, dump, PPQ

KINDS = {"pick","mute","hammer","pull","slide","bend","down","up","harmonic","slap","pop"}


def compile_tab(data):
    bpm = data["bpm"]
    tuning = data.get("tuning",[40,45,50,55,59,64])
    span = data.get("bend_range", 4)
    if not 1<=len(tuning)<=8 or not 1<=span<=24 or not 10<=bpm<=500:
        raise ValueError("check tuning, tempo, bend_range")
    program = data.get("program",29)
    tracks, log = {}, []
    for c, base in enumerate(tuning):
        seq = []
        def put(t, kind, **kw):
            seq.append((t,mido.Message(kind,channel=c,**kw)))
        put(0,"program_change",program=program)
        for cc, v in [(101,0),(100,0),(6,span),(38,0),(101,127),(100,127)]:
            put(0,"control_change",control=cc,value=v)
        jobs = []
        for e in data["events"]:
            kind = e.get("art","pick")
            if kind not in KINDS or e["beat"]<0 or e["dur"]<=0:
                raise ValueError(e)
            if "shape" in e:
                if kind not in ("up","down") or len(e["shape"])!=len(tuning):
                    raise ValueError(e)
                active = [i for i,f in enumerate(e["shape"]) if f is not None]
                if c not in active:
                    continue
                if kind=="up":
                    active.reverse()
                r = active.index(c)
                delay = e.get("ms",32)*bpm/60000*r/max(1,len(active)-1)
                jobs.append((e["beat"]+delay,e["shape"][c],e,r))
            elif e["string"] == len(tuning)-c:
                jobs.append((e["beat"],e["fret"],e,0))
            elif not 1<=e["string"]<=len(tuning):
                raise ValueError(e)
        jobs.sort(key=lambda x:x[0])
        for i,(t,fret,e,rank) in enumerate(jobs):
            kind = e.get("art","pick")
            n = base+fret
            if not 0<=fret<=24:
                raise ValueError("fret outside 0..24")
            stop = min(e["beat"]+e["dur"],jobs[i+1][0] if i+1<len(jobs) else 1e9)
            if kind=="mute":
                stop = min(stop,t+e.get("gate",.19))
            if stop-t < 2/PPQ or t<0:
                raise ValueError(f"string collision or short stroke at {t}")
            if kind in ("hammer","pull"):
                if not i or (fret-jobs[i-1][1])*(1 if kind=="hammer" else -1)<=0:
                    raise ValueError("invalid hammer/pull direction")
            velocity = e.get("vel",70 if kind in ("hammer","pull","up") else 94)-rank*3
            vel = min(127,max(1,velocity))
            switch = data.get("switches",{}).get(kind)
            if switch is not None:
                put(max(0,t-.04),"note_on",note=switch,velocity=96)
                put(stop,"note_off",note=switch)
            put(t,"note_on",note=n,velocity=vel)
            if kind in ("slide","bend") and switch is None:
                delta = e["semitones"]
                if abs(delta)>span or (kind=="slide" and not 0<=fret+delta<=24):
                    raise ValueError("check pitch range or target fret")
                start = e.get("delay",.18 if kind=="bend" else .04)
                arrive = e.get("arrive",.66)
                if not 0<=start<arrive<=1:
                    raise ValueError("invalid curve")
                steps = min(96,max(2,int((stop-t)*PPQ)-2))
                for j in range(steps+1):
                    u = min(1,max(0,(j/steps-start)/(arrive-start)))
                    put(t+(stop-t-1/PPQ)*j/steps,"pitchwheel",
                        pitch=round(8191*delta/span*u*u*(3-2*u)))
                put(stop,"pitchwheel",pitch=0)
            put(stop,"note_off",note=n)
            log.append(dict(beat=t,end=stop,string=len(tuning)-c,fret=fret,note=n,art=kind,velocity=vel))
        if jobs:
            tracks[f"String {len(tuning)-c}"] = seq
    if not log:
        raise ValueError("empty tab")
    return tracks, sorted(log,key=lambda e:e["beat"])


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tab",type=Path)
    p.add_argument("out",type=Path)
    a = p.parse_args()
    data = json.loads(a.tab.read_text(encoding="utf-8-sig"))
    tracks, log = compile_tab(data)
    a.out.mkdir(parents=True)
    save(a.out/"guitar.mid",data["bpm"],tracks)
    dump(a.out/"strokes.json",log)
    print(len(log),"notes",len(tracks),"strings")
