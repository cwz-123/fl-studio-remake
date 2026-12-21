"""Build a sampler sketch from the user's blank FL 20 Basic template."""
import argparse
import struct
from pathlib import Path
from common import notes, mido


def read(path):
    b = path.read_bytes()
    if b[:4]!=b"FLhd" or b[14:18]!=b"FLdt" or int.from_bytes(b[18:22],"little")!=len(b)-22:
        raise ValueError("invalid FLP")
    i, rows = 22, []
    while i<len(b):
        kind = b[i]
        i += 1
        size = 1 << (kind//64)
        if kind>=192:
            size = shift = 0
            while True:
                byte = b[i]
                i += 1
                size |= (byte&127)<<shift
                if byte<128:
                    break
                shift += 7
                if shift>28:
                    raise ValueError("bad length")
        rows.append((kind,b[i:i+size]))
        i += size
    if i!=len(b):
        raise ValueError("truncated")
    return b[:18], rows


def event(k,x):
    if isinstance(x,int):
        x = x.to_bytes(1<<(k//64),"little")
    if isinstance(x,str):
        x = (x+chr(0)).encode("utf-16le")
    b = bytearray([k])
    if k>=192:
        n = len(x)
        while n>127:
            b.append(128+(n&127))
            n >>= 7
        b.append(n)
    return bytes(b)+x


def build(template, midi, out, samples):
    header, rows = read(template)
    kinds = [k for k,d in rows]
    if not (rows[0][1].startswith(b"20.") and kinds.count(64)==4 and kinds.count(233)==1
            and 224 not in kinds and not dict(rows)[233] and kinds[22]==231 and kinds[28]==64
            and kinds[69]==196 and kinds[196]==99 and 203 in kinds[28:70]):
        raise ValueError("Expected untouched FL Studio 20 Minimal/Basic template")
    if any(not s.is_file() or s.suffix.lower()!=".wav" for s in samples):
        raise ValueError("Supply local WAV samples tuned to MIDI 60")
    data, tempos = notes(midi)
    tracks = sorted(set(r[4] for r in data))
    if not 1<=len(tracks)<=32 or len(set(tempos.values()))!=1 or len(samples) not in (1,len(tracks)):
        raise ValueError("1..32 note tracks, constant tempo, one WAV or one WAV per track")
    source = mido.MidiFile(midi)
    names = [source.tracks[i].name or f"Part {i}" for i in tracks]
    colors = [0xc59047,0xa95aca,0x62ac54,0x458ee0,0xb46b83,0x788bd0,0xa29f44,0x9c5a65]
    ppq = int.from_bytes(header[12:14],"little")
    size = round(max(t+d for t,d,*_ in data)*ppq)+1
    tempo = round(mido.tempo2bpm(tempos[0])*1000)
    if not 10000<=tempo<=522000 or any(n>119 for _,_,n,*_ in data):
        raise ValueError("outside FL range")
    new = [(k,{156:tempo,9:0}.get(k,d)) for k,d in rows[:23]]
    clips, titles = [], []
    for j, tr in enumerate(tracks):
        buf = b"".join(struct.pack("<IHHII8B",round(t*ppq),16384,j,max(1,round(d*ppq)),n,120,0,64,0,64,min(127,v),128,128)
                       for t,d,n,v,i,c in data if i==tr)
        new.extend([(65,j+1),(224,buf)])
        titles.extend([(65,j+1),(193,names[j]),(150,colors[j%8]),(157,4294967295),(158,4294967295),(164,size)])
        clips.append(struct.pack("<IHHIHH",0,20480,20481+j,size,499-j,0)+bytes.fromhex("7800400040648080")+struct.pack("<II",0,size))
    new.extend(rows[23:28])
    for j,name in enumerate(names):
        changes = {64:j,203:name,128:colors[j%8],196:str(samples[j%len(samples)].resolve()),22:j+1}
        new.extend((k,changes.get(k,d)) for k,d in rows[28:70])
        if not j:
            new.extend(titles)
    for k,d in rows[196:]:
        if k==233:
            d = b"".join(clips)
        if k==238:
            j = int.from_bytes(d[:4],"little")-1
            if 0<=j<len(names):
                new.extend([(238,d[:4]+struct.pack("<I",colors[j%8])+d[8:]),(239,names[j])])
                continue
        new.append((k,d))
    body = b"".join(event(*r) for r in new)
    with out.open("xb") as f:
        f.write(header[:10]+struct.pack("<H",len(tracks))+header[12:]+struct.pack("<I",len(body))+body)
    print(len(tracks),"tracks",len(data),"notes. Sampler sketch only. CC/bends require original MIDI.")


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("template","midi","out"):
        p.add_argument(name,type=Path)
    p.add_argument("samples",nargs="+",type=Path)
    a = p.parse_args()
    build(a.template,a.midi,a.out,a.samples)
