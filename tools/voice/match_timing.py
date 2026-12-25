#!/usr/bin/env python3
"""Finished crew clips from new raw takes, with the lead-in and tail of the clips they replace.
For each take <name>.mp3/.wav in TAKES: find the current <name>.ogg in the OLD folders (first match), measure its
lead-in (silence before the speech) and tail (after), trim the take's own silence, run intercom_chain.sh with
LEAD_MS / TAIL_S set to those, and write <name>.ogg plus the vol80/60/40/20 copies to OUT.
A take with no current clip gets the chain's defaults (150 ms / 0.5 s).
Use: match_timing.py TAKES OUT OLD_DIR [OLD_DIR ...]      (needs ffmpeg with libvorbis, numpy)
"""
import os, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def pcm(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "44100", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(float)


def lead_tail(path):
    x, w = pcm(path), 441                           # 10 ms windows
    e = np.array([np.sqrt(np.mean(x[i:i + w] ** 2)) for i in range(0, len(x) - w, w)])
    idx = np.where(e > e.max() * 0.08)[0]
    return idx[0] * 0.01, (len(e) - 1 - idx[-1]) * 0.01


def main():
    takes, out, olds = sys.argv[1], sys.argv[2], sys.argv[3:]
    for v in (80, 60, 40, 20):
        os.makedirs(os.path.join(out, f"vol{v}"), exist_ok=True)
    tmp = tempfile.mkdtemp()
    for f in sorted(os.listdir(takes)):
        name, ext = os.path.splitext(f)
        if ext.lower() not in (".mp3", ".wav"):
            continue
        old = next((os.path.join(d, name + ".ogg") for d in olds if os.path.exists(os.path.join(d, name + ".ogg"))), None)
        lead, tail = lead_tail(old) if old else (0.15, 0.5)
        trim, proc = os.path.join(tmp, "trim.wav"), os.path.join(tmp, "proc.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(takes, f), "-af",
                        "silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
                        "silenceremove=start_periods=1:start_threshold=-50dB,areverse", trim], check=True)
        env = dict(os.environ, LEAD_MS=str(int(round(lead * 1000))), TAIL_S=f"{tail:.2f}")
        subprocess.run(["sh", os.path.join(HERE, "intercom_chain.sh"), trim, proc], check=True, env=env)
        dst = os.path.join(out, name + ".ogg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", proc, "-c:a", "libvorbis", "-q:a", "5", "-ar", "44100",
                        "-ac", "1", dst], check=True)
        for v in (80, 60, 40, 20):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", proc, "-af", f"volume=0.{v}", "-c:a", "libvorbis",
                            "-q:a", "5", "-ar", "44100", "-ac", "1", os.path.join(out, f"vol{v}", name + ".ogg")],
                           check=True)
        for p in [dst] + [os.path.join(out, f"vol{v}", name + ".ogg") for v in (80, 60, 40, 20)]:
            if open(p, "rb").read(4) != b"OggS":
                sys.exit(f"not an Ogg file: {p}")
        print(f"{name:24s} lead {lead:.2f} s, tail {tail:.2f} s" + ("" if old else "  (no current clip: defaults)"))


if __name__ == "__main__":
    main()
