"""Track monophonic pitch against a MIDI target for bends and slides."""
import argparse
import csv
import subprocess
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks, correlate

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("file",type=Path)
p.add_argument("csv",type=Path)
p.add_argument("--start",type=float,default=0)
p.add_argument("--seconds",type=float,default=5)
p.add_argument("--target",type=int,required=True)
a = p.parse_args()
if not 0<=a.start or not 0<a.seconds<=60 or not 28<=a.target<=96:
    p.error("check range")
sr = 22050
raw = subprocess.check_output(["ffmpeg","-v","error","-ss",str(a.start),"-i",str(a.file.resolve()),
                               "-t",str(a.seconds),"-ac","1","-ar",str(sr),"-f","f32le","pipe:1"])
x = np.frombuffer(raw,dtype="<f4")
if len(x)<2048:
    p.error("need at least 100 ms")
period = sr/(440*2**((a.target-69)/12))
with a.csv.open("x",newline="") as f:
    w = csv.writer(f)
    w.writerow(["time_s","midi","cents_from_target","periodicity","rms_dbfs"])
    for i in range(0,len(x)-2047,220):
        y = x[i:i+2048].astype(float)
        y -= y.mean()
        rms = 20*np.log10(max(1e-8,np.sqrt(np.mean(y*y))))
        z = correlate(y,y,method="fft")[2047:]
        z /= max(1e-12,z[0])
        peaks = find_peaks(z,height=.42)[0]
        peaks = peaks[(peaks>period*.65)&(peaks<period*1.56)]
        stamp = round(a.start+(i+1024)/sr,4)
        if not len(peaks) or rms<-55:
            w.writerow([stamp,"","","",round(rms,1)])
            continue
        k = peaks[z[peaks].argmax()]
        lag = k+.5*(z[k-1]-z[k+1])/(z[k-1]+z[k+1]-2*z[k])
        midi = 69+12*np.log2(sr/lag/440)
        w.writerow([stamp,round(midi,3),round(100*(midi-a.target),1),round(z[k],3),round(rms,1)])
