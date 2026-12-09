# Loudness and pitch (f0, librosa.pyin) of each phrase of a voice recording: a phrase far above the rest was shouted.
#   python3 scenes/birth_month1/voice_check.py scenes/<scene>/voice_raw.mp3
# per-phrase loudness and pitch of a voice recording: phrases between pauses (silence >= 0.25 s at -40 dB)
import sys, numpy as np, librosa
y, sr = librosa.load(sys.argv[1], sr=22050)
intervals = librosa.effects.split(y, top_db=34, frame_length=1024, hop_length=256)
# merge gaps shorter than 0.25 s
segs = []
for a, b in intervals:
    if segs and (a - segs[-1][1]) / sr < 0.25: segs[-1][1] = b
    else: segs.append([a, b])
f0, vf, vp = librosa.pyin(y, fmin=70, fmax=500, sr=sr, frame_length=2048, hop_length=256)
rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=256)[0]
print(f"{'from':>6} {'to':>6}  {'dB':>6} {'peak':>6} {'f0med':>6} {'f0p90':>6} {'f0max':>6}")
for a, b in segs:
    fa, fb = a // 256, b // 256
    f = f0[fa:fb]; f = f[~np.isnan(f)]
    r = rms[fa:fb]
    db = 20 * np.log10(np.mean(r) + 1e-9); pk = 20 * np.log10(np.max(np.abs(y[a:b])) + 1e-9)
    if len(f) < 3: f = np.array([0.0])
    print(f"{a/sr:6.2f} {b/sr:6.2f}  {db:6.1f} {pk:6.1f} {np.median(f):6.0f} {np.percentile(f,90):6.0f} {np.max(f):6.0f}")
