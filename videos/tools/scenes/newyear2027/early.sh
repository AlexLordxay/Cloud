#!/bin/bash
# «Небо новорічної ночі», версія до свята: compose.py + audio.js + sfx.py + early.py зроблено; тут — кодування (музика тихіша: 0.38 замість 0.6)
set -e; cd "$(dirname "$0")/../.."; K=work/newyear2027/early; D=75.6; FF=$(python3 -c "import imageio_ffmpeg as i; print(i.get_ffmpeg_exe())")
MIX="[1:a]volume=2.0,asplit=3[v][sc][sc2];[0:a]volume=${MUS:-0.38}[m];[m][sc]sidechaincompress=threshold=0.04:ratio=3:attack=60:release=800[md];[2:a][sc2]sidechaincompress=threshold=0.05:ratio=2.2:attack=40:release=600[fx];[md][fx][v]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st=74.1:d=1.5[a]"
$FF -y -loglevel error -i $K/music.wav -i $K/voice.wav -i $K/sfx.wav -framerate 30 -i $K/f_%05d.jpg -filter_complex "$MIX" -map "[a]" -map 3:v -vf hqdn3d=0.8:0.8:3.5:3.5 -c:v libx264 -preset medium -crf 21 -maxrate 8M -bufsize 16M -x264-params aq-mode=3 -pix_fmt yuv420p -profile:v high -c:a aac -b:a 192k -ar 48000 -movflags +faststart -t $D ../newyear2027.mp4; echo done
