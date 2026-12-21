"""Original deterministic dry string-like tones. Not a realism benchmark."""
import numpy as np
from scipy.io.wavfile import write
from pathlib import Path
import sys

SR = 44100
p = Path(sys.argv[1])
p.mkdir(exist_ok=True)


def tone(n,d):
    t = np.arange(round(d*SR))/SR
    phase = 2*np.pi*440*2**((n-69)/12)*t
    return sum(np.sin(i*phase)/i**1.7 for i in range(1,7))*np.exp(-2*t)*np.minimum(1,500*t)*np.minimum(1,100*(d-t))


def wav(name,x):
    write(p/name,SR,(x*29000/np.max(abs(x))).astype(np.int16))


if __name__=="__main__":
    wav("root.wav",tone(60,2))
    wav("line.wav",np.concatenate([np.r_[tone(n,.4),np.zeros(4410)] for n in [60,64,67,72,71,67,64,62,60,64,67,72,71,67,64,62]]))
    wav("triads.wav",np.concatenate([np.r_[sum(tone(n,.86) for n in triad),np.zeros(6174)] for triad in [[60,64,67],[57,60,64],[53,57,60],[55,59,62]]]))
