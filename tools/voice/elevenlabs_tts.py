#!/usr/bin/env python3
"""DCSCrew voice takes with the ElevenLabs API (runs on Toni's PC; Python 3 standard library only).
Makes one raw MP3 per line of a lines file, in one ElevenLabs voice (default: George). The MP3s are the
raw takes: the intercom effect, lead-in / tail, Vorbis .ogg and the vol80/60/40/20 copies are made
afterwards with tools/voice/make_clips.sh (in the Claude workspace).
Lines file (UTF-8), one clip per line:   file name | text to say
    bombs_away | Bombs away!
Blank lines and lines starting with # are skipped; anything after "  #" on a line is a note and is not spoken.
A take that already exists in the output folder is skipped, so a stopped run can be started again
without paying twice.
API key: set the environment variable ELEVENLABS_API_KEY, or type it when the script asks (it is not
shown and not saved). Never paste the key into a chat.
Use (PowerShell, from the repository folder):
    python tools\\voice\\elevenlabs_tts.py tools\\voice\\george\\lines_mosquito_george.txt --out takes_george
Options: --voice JBFqnCBsd6RMkjVDRZzb (George)  --model eleven_v4  --only name1,name2  --dry-run
"""
import argparse, getpass, json, os, sys, time, urllib.error, urllib.request

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128"
GEORGE = "JBFqnCBsd6RMkjVDRZzb"


def read_lines(path):
    out = []
    with open(path, encoding="utf-8-sig") as f:
        for n, raw in enumerate(f, 1):
            s = raw.split("  #", 1)[0].strip()
            if not s or s.startswith("#"):
                continue
            if "|" not in s:
                sys.exit(f"{path} line {n}: write 'file name | text'")
            name, text = (x.strip() for x in s.split("|", 1))
            name = name[:-4] if name.lower().endswith((".ogg", ".wav", ".mp3")) else name
            if not name or not text:
                sys.exit(f"{path} line {n}: file name or text missing")
            out.append((name, text))
    return out


def request(key, model, voice, text):
    body = {"text": text, "model_id": model}
    req = urllib.request.Request(API.format(voice=voice), data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "xi-api-key": key,
                                          "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main():
    a = argparse.ArgumentParser(description="DCSCrew voice takes with the ElevenLabs API")
    a.add_argument("lines"); a.add_argument("--out", default="takes")
    a.add_argument("--voice", default=GEORGE); a.add_argument("--model", default="eleven_v4")
    a.add_argument("--only", default="", help="comma-separated file names: make just these")
    a.add_argument("--dry-run", action="store_true", help="list the lines and the character count, call nothing")
    o = a.parse_args()
    lines = read_lines(o.lines)
    if o.only:
        want = {x.strip() for x in o.only.split(",")}
        lines = [l for l in lines if l[0] in want]
    os.makedirs(o.out, exist_ok=True)
    todo = [(n, t) for n, t in lines if not os.path.exists(os.path.join(o.out, n + ".mp3"))]
    chars = sum(len(t) for _, t in todo)
    print(f"{len(lines)} line(s), {len(todo)} still to make, about {chars} characters (credits), voice {o.voice}, model {o.model} -> {o.out}")
    if o.dry_run:
        for n, t in todo:
            print(f"  {n} | {t}")
        return
    key = os.environ.get("ELEVENLABS_API_KEY") or getpass.getpass("ElevenLabs API key (not shown): ").strip()
    if not key:
        sys.exit("no API key")
    bad = 0
    for name, text in todo:
        fn = os.path.join(o.out, name + ".mp3")
        for attempt in range(3):
            try:
                audio = request(key, o.model, o.voice, text)
                open(fn, "wb").write(audio)
                print(f"  {fn}  ({text})")
                break
            except urllib.error.HTTPError as e:
                msg = e.read().decode("utf-8", "replace")[:300]
                if e.code in (429, 500, 503) and attempt < 2:
                    time.sleep(5 * (attempt + 1)); continue
                print(f"  FAILED {name}: HTTP {e.code} {msg}"); bad += 1
                if e.code in (401, 402):
                    sys.exit("stopping: the key was refused or the credits ran out")
                break
            except Exception as e:
                print(f"  FAILED {name}: {e}"); bad += 1; break
    print("done" if not bad else f"done, {bad} failed (run it again to retry just those)")
    print("Next: zip the folder and upload it to Claude (the intercom effect and .ogg files are made there).")


if __name__ == "__main__":
    main()
