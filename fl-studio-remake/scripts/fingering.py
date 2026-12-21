"""Find a low-movement fingering for a monophonic MIDI phrase."""
import argparse
from common import notes, mido, dump, save
from guitar import compile_tab
from pathlib import Path


def arrange(rows, position, tuning, max_fret):
    layers = []
    costs = {None:0}
    last = 0
    for t,d,n,v,*_ in rows:
        if t < last-1e-6:
            raise ValueError("monophonic input required. Check overlaps or use --solo")
        last = t+d
        back, current = {}, {}
        for i,base in enumerate(tuning):
            fret = n-base
            if not 0<=fret<=max_fret:
                continue
            key = (len(tuning)-i,fret)
            def cost(prev):
                movement = 0 if prev is None else .9*abs(prev[0]-key[0])+abs(prev[1]-fret)
                return costs[prev]+movement+.4*abs(fret-position)
            best = min(costs,key=cost)
            current[key] = cost(best)
            back[key] = best
        if not current:
            raise ValueError(f"MIDI {n} outside fretboard at beat {t}")
        costs = current
        layers.append(back)
    key = min(costs,key=costs.get)
    events = []
    for (t,d,n,v,*_),back in zip(reversed(rows),reversed(layers)):
        events.append(dict(beat=t,dur=d,string=key[0],fret=key[1],vel=v,art="pick"))
        key = back[key]
    return events[::-1]


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("midi")
    p.add_argument("out",type=Path)
    p.add_argument("--position",type=int,default=5)
    p.add_argument("--max-fret",type=int,default=22)
    p.add_argument("--tuning",nargs="+",type=int,default=[40,45,50,55,59,64])
    a = p.parse_args()
    rows, tempos = notes(a.midi)
    if len(set(tempos.values()))!=1:
        p.error("constant tempo required")
    data = dict(bpm=mido.tempo2bpm(tempos[0]),tuning=a.tuning,
                events=arrange(rows,a.position,a.tuning,a.max_fret))
    tracks,log = compile_tab(data)
    a.out.mkdir(parents=True)
    dump(a.out/"tab.json",data)
    save(a.out/"strings.mid",data["bpm"],tracks)
