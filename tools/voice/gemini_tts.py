#!/usr/bin/env python3
"""DCSCrew voice takes with the Gemini API (runs on Toni's PC; Python 3 standard library only).

Makes one raw WAV per line of a lines file, in the crew voice (default: "Algenib"). The WAVs are the
raw takes: the intercom effect, lead-in / tail, Vorbis .ogg and the vol80/60/40/20 copies are made
afterwards with tools/voice/intercom_chain.sh (in the Claude workspace, or anywhere with ffmpeg).

Lines file (UTF-8), one clip per line:   file name | text to say
    cp_t4_high | T four high.
    cp_ng_high | N G high.
Blank lines and lines starting with # are skipped. Spell out letters and numbers the way they must
be spoken ("T four", "N G").

API key: set the environment variable GEMINI_API_KEY, or type it when the script asks (it is not
shown and not saved). Never paste the key into a chat.

Use (PowerShell, from the repository folder):
    python tools\\voice\\gemini_tts.py lines.txt --out takes
Options: --voice Algenib  --model gemini-3.1-flash-tts-preview  --style "Read in a calm, clear voice:"
         --takes 2 (two takes of each line: name_1.wav, name_2.wav)
"""
import argparse, base64, getpass, json, os, sys, time, urllib.error, urllib.request, wave

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def read_lines(path):
    out = []
    with open(path, encoding="utf-8-sig") as f:
        for n, raw in enumerate(f, 1):
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            if "|" not in s:
                sys.exit(f"{path} line {n}: write 'file name | text'")
            name, text = (x.strip() for x in s.split("|", 1))
            name = name[:-4] if name.lower().endswith((".ogg", ".wav")) else name
            if not name or not text:
                sys.exit(f"{path} line {n}: file name or text missing")
            out.append((name, text))
    return out


def request(key, model, voice, text):
    body = {
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
        },
    }
    req = urllib.request.Request(API.format(model=model), data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.load(r)
    for part in data["candidates"][0]["content"]["parts"]:
        inline = part.get("inlineData") or part.get("inline_data")
        if inline and inline.get("data"):
            return base64.b64decode(inline["data"]), inline.get("mimeType", "")
    raise RuntimeError("no audio in the answer: " + json.dumps(data)[:300])


def rate_of(mime):
    # e.g. "audio/L16;codec=pcm;rate=24000"
    for p in mime.split(";"):
        if p.strip().startswith("rate="):
            return int(p.split("=", 1)[1])
    return 24000


def save(path, pcm, mime):
    if pcm[:4] == b"RIFF":                       # already a WAV file
        open(path, "wb").write(pcm)
        return
    with wave.open(path, "wb") as w:             # raw 16-bit mono PCM
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate_of(mime)); w.writeframes(pcm)


def main():
    a = argparse.ArgumentParser(description="DCSCrew voice takes with the Gemini API")
    a.add_argument("lines"); a.add_argument("--out", default="takes")
    a.add_argument("--voice", default="Algenib"); a.add_argument("--model", default="gemini-3.1-flash-tts-preview")
    a.add_argument("--style", default="", help="optional instruction put before each line")
    a.add_argument("--takes", type=int, default=1)
    o = a.parse_args()
    lines = read_lines(o.lines)
    key = os.environ.get("GEMINI_API_KEY") or getpass.getpass("Gemini API key (not shown): ").strip()
    if not key:
        sys.exit("no API key")
    os.makedirs(o.out, exist_ok=True)
    print(f"{len(lines)} line(s), voice {o.voice}, model {o.model} -> {o.out}")
    bad = 0
    for name, text in lines:
        for t in range(1, o.takes + 1):
            fn = os.path.join(o.out, f"{name}.wav" if o.takes == 1 else f"{name}_{t}.wav")
            prompt = f"{o.style} {text}".strip()
            for attempt in range(3):
                try:
                    pcm, mime = request(key, o.model, o.voice, prompt)
                    save(fn, pcm, mime)
                    print(f"  {fn}  ({text})")
                    break
                except urllib.error.HTTPError as e:
                    msg = e.read().decode("utf-8", "replace")[:300]
                    if e.code in (429, 500, 503) and attempt < 2:
                        time.sleep(5 * (attempt + 1)); continue
                    print(f"  FAILED {name}: HTTP {e.code} {msg}"); bad += 1; break
                except Exception as e:
                    print(f"  FAILED {name}: {e}"); bad += 1; break
    print("done" if not bad else f"done, {bad} failed")
    print("Next: zip the folder and upload it to Claude (the intercom effect and .ogg files are made there).")


if __name__ == "__main__":
    main()
