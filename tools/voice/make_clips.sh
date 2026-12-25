#!/bin/sh
# DCSCrew: raw voice takes (WAV) -> finished crew clips. For each <name>.wav in TAKES_DIR:
#   intercom_chain.sh, then <name>.ogg (Vorbis q5, 44.1 kHz mono) in SOUNDS_DIR and the
#   vol80/60/40/20 copies (linear 0.8 / 0.6 / 0.4 / 0.2) in SOUNDS_DIR/volNN, and checks each file starts with OggS.
# Use: make_clips.sh TAKES_DIR SOUNDS_DIR      (needs ffmpeg with libvorbis, python3)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
[ -d "$1" ] && [ -d "$2" ] || { echo "use: make_clips.sh TAKES_DIR SOUNDS_DIR"; exit 2; }
T=$(mktemp -d)
for f in "$1"/*.wav "$1"/*.mp3; do
    [ -e "$f" ] || continue
    n=$(basename "$f"); n=${n%.*}
    ffmpeg -v error -y -i "$f" -af "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse" "$T/trim.wav"
    "$HERE/intercom_chain.sh" "$T/trim.wav" "$T/proc.wav"
    ffmpeg -v error -y -i "$T/proc.wav" -c:a libvorbis -q:a 5 -ar 44100 -ac 1 "$2/$n.ogg"
    for v in 80 60 40 20; do
        mkdir -p "$2/vol$v"
        ffmpeg -v error -y -i "$T/proc.wav" -af "volume=0.$((v / 10))" -c:a libvorbis -q:a 5 -ar 44100 -ac 1 "$2/vol$v/$n.ogg"
    done
    for o in "$2/$n.ogg" "$2"/vol*/"$n.ogg"; do [ "$(head -c 4 "$o")" = "OggS" ] || { echo "not Ogg: $o"; exit 1; }; done
    echo "$n.ogg + 4 volume copies"
done
rm -rf "$T"
