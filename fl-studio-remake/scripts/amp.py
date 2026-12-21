"""Offline chain for a trusted locally installed VST3 or built-in effects."""
import argparse
from pathlib import Path
import numpy as np
from pedalboard import Pedalboard, HighpassFilter, LowpassFilter, Distortion, Reverb, load_plugin
from pedalboard.io import AudioFile

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("source")
p.add_argument("out",type=Path)
p.add_argument("--plugin")
p.add_argument("--param",action="append",default=[])
p.add_argument("--list",action="store_true")
p.add_argument("--drive",type=float,default=6)
p.add_argument("--room",type=float,default=.08)
p.add_argument("--hp",type=float,default=85)
p.add_argument("--lp",type=float,default=6200)
a = p.parse_args()
if not 0<=a.room<=1 or not 0<a.hp<a.lp or a.out.exists():
    p.error("check room, filters and unused output filename")
if a.plugin:
    fx = load_plugin(str(Path(a.plugin).resolve()))
    if a.list:
        for key,param in fx.parameters.items():
            print(key,param.raw_value)
        raise SystemExit
    for setting in a.param:
        key,value = setting.split("=",1)
        if not 0<=float(value)<=1:
            p.error("raw values must be 0..1")
        fx.parameters[key].raw_value = float(value)
else:
    if a.list or a.param:
        p.error("use --plugin for --list or --param")
    fx = Distortion(drive_db=a.drive)
chain = Pedalboard([HighpassFilter(a.hp),fx,LowpassFilter(a.lp),
                    Reverb(room_size=.34,wet_level=a.room,dry_level=1-a.room)])
with AudioFile(a.source) as f:
    sr = f.samplerate
    x = f.read(f.frames)
y = chain(np.pad(x,((0,0),(0,int(sr*.75)))),sr)
if not np.isfinite(y).all() or not np.any(y):
    p.error("invalid output")
y *= min(.92/abs(y).max(),np.sqrt(np.mean(x*x)/max(1e-12,np.mean(y[:,:x.shape[1]]**2))))
with AudioFile(str(a.out),"w",sr,y.shape[0]) as f:
    f.write(y)
