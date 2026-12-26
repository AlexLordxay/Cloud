# Вклейки по паузах: лютнева фраза (fix_raw.mp3) у voice_raw.mp3, тоді груднева (fix2_raw.mp3, «найбільша повня року») -> voice_fixed.mp3
import subprocess, numpy as np
R = 48000
def rd(p): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).copy()
def act(x):
    n=480; e=np.sqrt(np.mean(x[:len(x)//n*n].reshape(-1,n)**2,1)); i=np.where(e>10**(-38/20))[0]; return i[0]*n, (i[-1]+1)*n
def rms(x): f=x[:len(x)//480*480].reshape(-1,480); e=np.mean(f**2,1); return np.sqrt(e[e>1e-4].mean())
T = lambda t: int(t * R)
def put(a, name, t0, t1, c0, c1):
    """замінити мовлення t0…t1 (с) фразою з файлу; c0, c1 — місця розрізу в паузах"""
    f = rd(name); s, e = act(f); g = rms(a[T(t0):T(t1)]) / rms(f[s:e]); seg = f[max(0, s - T(.12)):e + T(.15)] * g; k = T(.03); seg[:k] *= np.linspace(0, 1, k); seg[-k:] *= np.linspace(1, 0, k)
    A, B = a[:T(c0)].copy(), a[T(c1):].copy(); A[-k:] *= np.linspace(1, 0, k); B[:k] *= np.linspace(0, 1, k); o = np.concatenate([A, seg, B]); print(name, 'gain dB %.2f shift %.3f len %.2f speech %.2f' % (20 * np.log10(g), (len(o) - len(a)) / R, len(o) / R, (e - s) / R)); return o
out = put(rd('voice_raw.mp3'), 'fix_raw.mp3', 13.5, 20.2, 13.43, 20.31)
out = put(out, 'fix2_raw.mp3', 59.03, 63.35, 58.92, 63.50); print('peak', abs(out).max())
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(R),'-ac','1','-i','-','-b:a','192k','voice_fixed.mp3'],input=np.clip(out,-1,1).astype(np.float32).tobytes(),check=True)
