#!/bin/bash
# «2026-й у небі»: ./build.sh [sound]  (render.py first; «sound» = the picture stays, only the soundtrack)
set -e
cd "$(dirname "$0")/../.."
S=events2026; K=work/$S; D=$(python3 -c "import json;print(json.load(open('scenes/$S/scene.json'))['duration'])")
FF=$(python3 -c "import imageio_ffmpeg as i; print(i.get_ffmpeg_exe())")
if [ "$1" != sound ]; then python3 scenes/$S/render.py; python3 compose.py $S; fi
node audio.js $S; python3 scenes/$S/sfx.py; python3 voice.py $S
MIX="[1:a]volume=2.0,asplit=3[v][sc][sc2];[0:a]volume=0.6[m];[m][sc]sidechaincompress=threshold=0.04:ratio=3:attack=60:release=800[md];[2:a][sc2]sidechaincompress=threshold=0.05:ratio=2.2:attack=40:release=600[fx];[md][fx][v]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st=$(python3 -c "print($D-1.5)"):d=1.5[a]"
if [ "$1" = sound ]; then
  "$FF" -y -loglevel error -i $K/music.wav -i $K/voice.wav -i $K/sfx.wav -i ../$S.mp4 -filter_complex "$MIX" -map "[a]" -map 3:v -c:v copy -c:a aac -b:a 192k -ar 48000 -movflags +faststart -t $D $K/new.mp4 && mv -f $K/new.mp4 ../$S.mp4
else
  "$FF" -y -loglevel error -i $K/music.wav -i $K/voice.wav -i $K/sfx.wav -framerate 30 -i $K/out/f_%05d.jpg -filter_complex "$MIX" -map "[a]" -map 3:v -vf hqdn3d=0.8:0.8:3.5:3.5 -c:v libx264 -preset slow -crf 21 -maxrate 8M -bufsize 16M -x264-params aq-mode=3 -pix_fmt yuv420p -profile:v high -c:a aac -b:a 192k -ar 48000 -movflags +faststart -t $D ../$S.mp4
fi
echo "done: videos/$S.mp4"
