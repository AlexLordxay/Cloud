# «Бетельгейзе» (long version) — the voice track from two takes: voice_raw.mp3 (the main text) and voice_add.mp3
# (four added lines), joined into voice_all.mp3 (raw, 1 s gap, add) and laid out with even ~0.5 s pauses and a 2-s
# pause before the closing question. Writes scene.json's narration parts and prints the timeline (video seconds).
import json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
RAW_LEN = 44.93; OFF = RAW_LEN + 1.0          # where voice_add starts inside voice_all.mp3
# (source start, source end, label); 'add' ones are offsets in voice_add.mp3
BLOCKS = [
    ('raw', 0.0, 4.61, 'hook + удень'),
    ('raw', 4.93, 12.85, 'Бетельгейзе, плече Оріона; розмір'),
    ('add', 0.0, 13.96, 'потьмяніння 2019, хмара пилу'),
    ('add', 14.51, 18.37, 'супутниця Сіварха'),
    ('raw', 13.38, 18.22, 'колапс ядра, спалах як Місяць'),
    ('add', 18.86, 24.60, 'нейтрино'),
    ('raw', 18.64, 27.74, 'місяцями вдень, тіні; згасне, без плеча'),
    ('add', 25.21, 32.09, 'нейтронна зоря'),
    ('raw', 28.21, 42.39, 'безпечно 548 св. р.; коли; цієї зими'),
    ('raw', 42.96, 44.67, 'питання'),
]
GAP = 0.50
t = 0.15; parts = []; timeline = []
for i, (src, a, b, lab) in enumerate(BLOCKS):
    if i == len(BLOCKS) - 1: t += 2.0 - GAP          # the 2-s pause before the question
    s0 = a + (OFF if src == 'add' else 0.0); s1 = b + (OFF if src == 'add' else 0.0)
    # take 0.12 s of the silence around the cut so words aren't clipped
    parts.append([round(max(0.0, s0 - 0.08), 3), round(s1 + 0.12, 3), round(t - 0.08 if s0 > 0.08 else t, 3)])
    timeline.append((round(t, 2), round(t + (b - a), 2), lab))
    t += (b - a) + GAP
subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', os.path.join(HERE, 'voice_raw.mp3'), '-i', os.path.join(HERE, 'voice_add.mp3'),
                '-filter_complex', '[0:a]apad=pad_dur=1.0[a0];[a0][1:a]concat=n=2:v=0:a=1', '-c:a', 'libmp3lame', '-q:a', '2',
                os.path.join(HERE, 'voice_all.mp3')], check=True)
sc = json.load(open(os.path.join(HERE, 'scene.json')))
end = timeline[-1][1]
sc['duration'] = round(end + 3.6, 2)
sc['narration']['file'] = 'voice_all.mp3'
sc['narration']['parts'] = parts
json.dump(sc, open(os.path.join(HERE, 'scene.json'), 'w'), ensure_ascii=False, indent=2)
for a, b, lab in timeline: print(f'{a:6.2f} – {b:6.2f}  {lab}')
print('duration', sc['duration'])
