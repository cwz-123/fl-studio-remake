"""Make a local, tempo-adjusted A/B listening file. Requires ffmpeg."""
import argparse
import math
import subprocess
import wave
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "mix", "output"):
        p.add_argument(name, type=Path)
    for key, default in (("a", 0), ("b", 0), ("seconds", 6), ("speed", 0.75)):
        p.add_argument("--" + key, type=float, default=default)
    x = p.parse_args()
    if not all(map(math.isfinite, [x.a, x.b, x.seconds, x.speed])) or min(x.a, x.b) < 0 or not (0 < x.seconds <= 60 and 0.5 <= x.speed <= 2):
        p.error("起点须非负，时长在 0 到 60 秒之间，速度为 0.5 到 2")
    if x.output.suffix.lower() != ".wav" or x.output.exists():
        p.error("请选择未占用的 .wav 输出路径")
    pieces = []
    for path, start in [(x.reference, x.a), (x.mix, x.b)]:
        if not path.is_file():
            p.error(f"找不到文件 {path}")
        pcm = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-ss", str(start),
            "-i", str(path.resolve()), "-map", "0:a:0", "-af",
            f"atrim=duration={x.seconds},atempo={x.speed}", "-ac", "2",
            "-ar", "48000", "-f", "s16le", "pipe:1"])
        if not pcm or len(pcm) / 192000 + 0.08 < x.seconds / x.speed:
            p.error(f"{path} 片段不足，请缩短时长或检查起点")
        pieces.append(pcm)
    with x.output.open("xb") as stream, wave.open(stream, "wb") as out:
        out.setparams((2, 2, 48000, 0, "NONE", ""))
        out.writeframes(bytes(96000).join(pieces))


if __name__ == "__main__":
    main()
