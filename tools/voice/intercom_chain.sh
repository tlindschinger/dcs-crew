#!/bin/sh
# DCSCrew intercom chain, rebuilt 18 Dec 2026 to match the Gazelle / OH-6A clips (Gemini TTS "algenib" takes):
#   band 320 Hz - 4.5 kHz, presence lift around 1.5 kHz, light compression, 150 ms lead-in, 0.5 s tail,
#   speech peak -1.8 dBFS, intercom hiss about -42 dB RMS.   Use: chain.sh in.wav out.wav
#   Lead-in / tail can be set: LEAD_MS=20 TAIL_S=0.06 chain.sh in.wav out.wav (number and word pieces).
#   TARGET_LUFS=-17.5: set the voice loudness (limited peaks) instead of only the peak (ElevenLabs takes).
set -e
T=$(mktemp -d)
ffmpeg -v error -y -i "$1" -af "aresample=44100,highpass=f=300:poles=2,highpass=f=300:poles=2,\
lowpass=f=4500:poles=2,lowpass=f=5500:poles=2,equalizer=f=1500:t=o:w=1.2:g=12,equalizer=f=450:t=o:w=1:g=3,\
equalizer=f=3200:t=o:w=1:g=-2,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,\
adelay=${LEAD_MS:-150}|${LEAD_MS:-150},apad=pad_dur=${TAIL_S:-0.5}" -ac 1 "$T/v.wav"
PK=$(ffmpeg -hide_banner -i "$T/v.wav" -af volumedetect -f null - 2>&1 | sed -n 's/.*max_volume: \(-*[0-9.]*\) dB/\1/p')
G=$(python3 -c "print(-1.8-($PK))")
PRE=""
# COMPRESS=1: a gentle compressor before the gain, for a very spiky take (crest ~13 dB) that the limiter
# would otherwise hold under the target (22 Dec 2026: Mi-8 engineer fe_drift_back)
if [ -n "$COMPRESS" ]; then PRE="acompressor=threshold=-30dB:ratio=4:attack=5:release=120:makeup=1,"; fi
LIM=""
if [ -n "$TARGET_LUFS" ]; then
    # 22 Dec 2026 (Ryan, ElevenLabs): peaky takes came out up to 4 dB quieter than the Gemini clips at the same
    # peak. With TARGET_LUFS set, the voice is set to that loudness instead (gain at most +8 dB over the peak
    # level; MAX_BOOST_DB to change), and a limiter keeps the peaks at -1.8 dBFS.
    I=$(ffmpeg -hide_banner -i "$T/v.wav" -af "${PRE}volume=${G}dB,ebur128" -f null - 2>&1 | sed -n 's/^ *I: *\(-*[0-9.]*\) LUFS/\1/p' | tail -1)
    G=$(python3 -c "g=$G; i=float('${I:--70}' or -70); print(g if i < -60 else g + max(0.0, min(${MAX_BOOST_DB:-8}, $TARGET_LUFS - i)))")   # < -60: too short to measure (one word): peak level only
    LIM=",alimiter=limit=0.81:attack=2:release=50:level=false"
fi

ffmpeg -v error -y -i "$T/v.wav" -filter_complex "[0:a]${PRE}volume=${G}dB${LIM}[v];\
anoisesrc=c=white:a=0.028:r=44100,highpass=f=300,lowpass=f=6500:poles=2,lowpass=f=6500:poles=2[n];\
[v][n]amix=inputs=2:duration=first:normalize=0[o]" -map "[o]" -ac 1 -ar 44100 "$2"
rm -rf "$T"
