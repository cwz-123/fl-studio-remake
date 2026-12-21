"""Apply targeted start/duration/pitch/velocity changes to plain MIDI notes."""
import argparse
import json
from pathlib import Path
from common import mido, notes


def edit(path, changes, out):
    mid = mido.MidiFile(path)
    notes(path)
    for tr,track in enumerate(mid.tracks):
        t = 0
        held = {}
        events = []
        for msg in track:
            t += msg.time
            if msg.type=="end_of_track":
                continue
            event = [t,msg]
            events.append(event)
            if msg.type not in ("note_on","note_off"):
                continue
            k = msg.channel,msg.note
            if msg.type=="note_on" and msg.velocity:
                if k in held:
                    raise ValueError("ambiguous overlapping notes")
                held[k] = event
            elif k in held:
                on = held.pop(k)
                key = [tr,on[0],k[0],k[1]]
                for c in changes:
                    if c["at"]!=key:
                        continue
                    if c.get("applied"):
                        raise ValueError("ambiguous edit")
                    c["applied"] = True
                    on[0] += c.get("shift",0)
                    event[0] += c.get("shift",0)+c.get("extend",0)
                    if not 0<=on[0]<event[0]:
                        raise ValueError("invalid time")
                    on[1].velocity = c.get("velocity",on[1].velocity)
                    if not on[1].velocity:
                        raise ValueError("velocity must be positive")
                    on[1].note = msg.note = c.get("pitch",msg.note)
        track.clear()
        last = 0
        active = set()
        for tick,msg in sorted(events,key=lambda r:r[0]):
            if msg.type in ("note_on","note_off"):
                pair = msg.channel,msg.note
                if msg.type=="note_on" and msg.velocity:
                    if pair in active:
                        raise ValueError("edit creates same-note overlap")
                    active.add(pair)
                else:
                    active.discard(pair)
            track.append(msg.copy(time=tick-last))
            last = tick
        track.append(mido.MetaMessage("end_of_track",time=max(0,t-last)))
    if not all(c.get("applied") for c in changes):
        raise ValueError("missing target")
    with out.open("xb") as f:
        mid.save(file=f)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("midi")
    p.add_argument("changes",type=Path)
    p.add_argument("output",type=Path)
    a = p.parse_args()
    edit(a.midi,json.loads(a.changes.read_text(encoding="utf-8-sig")),a.output)
