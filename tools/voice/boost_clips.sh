#!/bin/sh
# DCSCrew: make installed crew clips louder (v1.51, Toni 25 Dec: the voices were too quiet in the cockpit).
# For each NAME (one per line in LIST, without .ogg; spaces allowed) in SOUNDS_DIR:
#   compressor (threshold -30 dB, ratio 4) -> gain to TARGET_LUFS (default -11.5; clips under 0.4 s measured
#   looped, v1.56) -> limiter at -1.8 dBFS -> NAME.ogg and the vol80/60/40/20 copies, OggS checked.
# Ends at about -13 LUFS (the limiter takes about 1.5 dB). Prints: name, LUFS before, LUFS after.
# Use: boost_clips.sh LIST SOUNDS_DIR       (needs ffmpeg with libvorbis, python3)
LIST="$1"; S="$2"; TARGET="${TARGET_LUFS:--11.5}"
T=$(mktemp -d)
I() { ffmpeg -nostdin -nostats -i "$1" -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | tail -1 | awk '{print $2}'; }
# v1.56 (Toni, 27 Dec: Mi-8 "2" and "4" quieter): a clip under 0.4 s measures -70 LUFS (the gate needs 400 ms
# blocks) and only got +5 dB - some were 13 dB short. Measured looped 5 times instead, then gained like the rest.
IL() { v=$(I "$1"); case "$v" in -70*|"") ffmpeg -nostdin -nostats -stream_loop 4 -i "$1" -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | tail -1 | awk '{print $2}';; *) echo "$v";; esac; }
while IFS= read -r n; do
    [ -n "$n" ] && [ -f "$S/$n.ogg" ] || continue
    i0=$(I "$S/$n.ogg")
    ffmpeg -nostdin -v error -y -i "$S/$n.ogg" -af "acompressor=threshold=-30dB:ratio=4:attack=5:release=150:makeup=1" -ar 44100 -ac 1 "$T/c.wav"
    i=$(IL "$T/c.wav")
    g=$(python3 -c "i=float('${i:--70}' or -70); print(5.0 if i < -60 else $TARGET - i)")
    ffmpeg -nostdin -v error -y -i "$T/c.wav" -af "volume=${g}dB,alimiter=limit=0.81:attack=2:release=50:level=false:latency=1" -ar 44100 -ac 1 "$T/p.wav"
    ffmpeg -nostdin -v error -y -i "$T/p.wav" -c:a libvorbis -q:a 5 -ar 44100 -ac 1 "$S/$n.ogg"
    for v in 80 60 40 20; do
        mkdir -p "$S/vol$v"
        ffmpeg -nostdin -v error -y -i "$T/p.wav" -af "volume=0.$((v / 10))" -c:a libvorbis -q:a 5 -ar 44100 -ac 1 "$S/vol$v/$n.ogg"
    done
    for o in "$S/$n.ogg" "$S"/vol*/"$n.ogg"; do [ "$(head -c 4 "$o")" = "OggS" ] || { echo "not Ogg: $o"; exit 1; }; done
    echo "$n|$i0|$(IL "$S/$n.ogg")"
done < "$LIST"
rm -rf "$T"
