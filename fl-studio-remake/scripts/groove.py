"""Original four-bar GM backing for the Shore example. Starts on beat zero."""
import argparse
from pathlib import Path
from common import mido, save

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("output",type=Path)
p.add_argument("--style",choices=["city","rock","club"],default="city")
p.add_argument("--bpm",type=float,default=108)
a = p.parse_args()
tracks = {}


def add(label,ch,program,beat,dur,pitch,vel):
    if label not in tracks:
        tracks[label] = [] if ch==9 else [(0,mido.Message("program_change",channel=ch,program=program))]
    tracks[label].extend([(beat,mido.Message("note_on",channel=ch,note=pitch,velocity=vel)),
                          (beat+dur,mido.Message("note_off",channel=ch,note=pitch))])


for bar,(bass,chord) in enumerate([(36,[52,55,59,64]),(31,[50,57,59,66]),(33,[52,55,60,64]),(29,[48,57,60,64])]):
    b = bar*4
    kicks = {"city":[0,1.5,2],"rock":[0,.75,2,2.5],"club":[0,1,2,3]}[a.style]
    for i,k in enumerate(kicks):
        add("Kit",9,0,b+k,.1,36,113 if i==0 else 100)
        add("Bass",6,36 if a.style=="city" else 33,b+k,.41,bass,103 if i==0 else 87)
    if a.style=="city":
        add("Bass",6,36,b+2.77,.18,bass+12,85)
    for k in [1,3]:
        add("Kit",9,0,b+k,.1,38,104)
    for i in range(8 if bar<3 else 6):
        add("Kit",9,0,b+i*.5,.12,46 if i==7 else 42,58 if i%2 else 76)
    if bar==3:
        for i,n in enumerate([47,45,41]):
            add("Kit",9,0,b+3.25+i*.25,.17,n,85+i*10)
    for k in ([.5,1.75,3] if a.style=="city" else [0,2]):
        for i,n in enumerate(chord):
            add("Keys",7,4 if a.style=="city" else 0,b+k+i*.012,.45,n,58+i*4)
    if bar>=2:
        for n in chord[1:]:
            add("Strings",8,48,b,3.94,n+12,42+bar*5)
save(a.output,a.bpm,tracks)
