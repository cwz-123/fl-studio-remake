"""Timing shared by the guitar editor, transcription and QA. Units are beats."""
from pathlib import Path
import mido
import json

PPQ = 480


def save(path, bpm, tracks):
    if not 10 <= bpm <= 500:
        raise ValueError("BPM 10..500")
    mid = mido.MidiFile(ticks_per_beat=PPQ)
    mid.add_track("Tempo").append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
    for name, events in tracks.items():
        track = mid.add_track(name)
        last = 0
        for beat, message in sorted(events, key=lambda item: (round(item[0]*PPQ), item[1].type != "note_off")):
            tick = round(beat*PPQ)
            track.append(message.copy(time=tick-last))
            last = tick
    with Path(path).open("xb") as f:
        mid.save(file=f)


def notes(path):
    mid = mido.MidiFile(path)
    if mid.type == 2 or mid.ticks_per_beat <= 0:
        raise ValueError("Only PPQ format 0/1")
    rows, tempos = [], {0: 500000}
    for i, track in enumerate(mid.tracks):
        tick = 0
        held = {}
        for m in track:
            tick += m.time
            if m.type == "set_tempo":
                tempos[tick] = m.tempo
            if m.type not in ("note_on", "note_off"):
                continue
            k = m.channel, m.note
            if m.type == "note_on" and m.velocity:
                held.setdefault(k, []).append((tick, m.velocity))
            elif held.get(k):
                t, v = held[k].pop(0)
                rows.append((t/mid.ticks_per_beat, (tick-t)/mid.ticks_per_beat, m.note, v, i, m.channel))
        if any(held.values()):
            raise ValueError(f"Unclosed note in track {i}")
    return sorted(rows), tempos


def dump(path, data):
    with Path(path).open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
