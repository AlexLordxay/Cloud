#!/bin/bash
# «Квадрантиди»: ./build.sh [sound] — титри, голос, музика -> videos/quadrantids.mp4 (кадри — film.py range; MUS — гучність музики: автор просить значно тихішу за голос)
set -e; cd "$(dirname "$0")/../.."; S=quadrantids; K=work/$S; D=74.6; FF=$(python3 -c "import imageio_ffmpeg as i; print(i.get_ffmpeg_exe())")
if [ "$1" != sound ]; then python3 compose.py $S; fi
[ -f $K/music.wav ] || python3 scenes/$S/music.py; python3 voice.py $S
MIX="[1:a]volume=2.0,asplit=2[v0][sc];[v0]acompressor=threshold=-24dB:ratio=3:attack=6:release=140:makeup=1,volume=${VG:-10}dB[v];[0:a]volume=1.0[m];[m][sc]sidechaincompress=threshold=0.05:ratio=2.6:attack=90:release=1100[md];[md]volume=${MUS:-0.16}[mq];[2:a]volume=${WIND:-0.35}[fx];[mq][fx][v]amix=inputs=3:normalize=0,volume=-0.6dB,alimiter=limit=0.82:attack=4:release=120:level=false[a]"
if [ "$1" = sound ]; then $FF -y -loglevel error -i $K/music.wav -i $K/voice.wav -i $K/sfx.wav -i ../$S.mp4 -filter_complex "$MIX" -map "[a]" -map 3:v -c:v copy -c:a aac -b:a 192k -ar 48000 -movflags +faststart -t $D $K/new.mp4; mv -f $K/new.mp4 ../$S.mp4; echo "done: звук"; exit; fi
$FF -y -loglevel error -i $K/music.wav -i $K/voice.wav -i $K/sfx.wav -framerate 30 -i $K/out/f_%05d.jpg -filter_complex "$MIX" -map "[a]" -map 3:v -vf hqdn3d=0.6:0.6:2.5:2.5 -c:v libx264 -preset slow -crf 20 -maxrate 8M -bufsize 16M -x264-params aq-mode=3 -pix_fmt yuv420p -profile:v high -c:a aac -b:a 192k -ar 48000 -movflags +faststart -t $D ../$S.mp4; echo "done: videos/$S.mp4"
