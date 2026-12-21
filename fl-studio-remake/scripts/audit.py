"""Compare constant-tempo MIDI against guide MIDI. Outputs JSON; never edits inputs."""
import argparse
import json
from common import notes, mido
from collections import defaultdict


def read(path):
    rows, tempos = notes(path)
    if len(set(tempos.values()))>1:
        raise ValueError("Variable tempo: split by section before comparison")
    unit = tempos[0]/1000
    return [(round(t*unit,2),n,round(d*unit,2),tr,ch,v) for t,d,n,v,tr,ch in rows]


def compare(guide, take, tolerance=35, window=180):
    result = defaultdict(list)
    used = set()
    busy = {}
    for t,n,d,tr,ch,v in take:
        key = tr,ch,n
        if t<busy.get(key,-1)-.01:
            result["overlap"].append([t,n,tr,ch])
        busy[key] = t+d
        if d<32:
            result["short"].append([t,n,d])
    for t,n,d,*_ in guide:
        pool = [(abs(t-y[0]),i) for i,y in enumerate(take) if i not in used and abs(t-y[0])<=window and y[1]==n]
        if not pool:
            result["missing"].append([t,n])
            continue
        diff,i = min(pool)
        used.add(i)
        a,_,length,*_ = take[i]
        if diff>tolerance:
            result["late" if a>t else "early"].append([t,n,round(a-t,2)])
        if abs(length-d)>max(70,.3*d):
            result["duration"].append([t,n,d,length])
    for i,(t,n,*_) in enumerate(take):
        if i not in used:
            result["extra"].append([t,n])
    result["matched"] = len(used)
    return dict(result)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("guide")
    p.add_argument("take")
    p.add_argument("--tolerance",type=float,default=35)
    p.add_argument("--window",type=float,default=180)
    a = p.parse_args()
    if not 0<=a.tolerance<=a.window:
        p.error("invalid tolerance")
    print(json.dumps(compare(read(a.guide),read(a.take),a.tolerance,a.window),indent=2))
