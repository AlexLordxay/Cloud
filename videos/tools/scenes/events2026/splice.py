# Вклейка лютневої фрази (fix_raw.mp3) у voice_raw.mp3 по паузах -> voice_fixed.mp3
import subprocess, numpy as np
R = 48000
def rd(p): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).copy()
def act(x):
    n=480; e=np.sqrt(np.mean(x[:len(x)//n*n].reshape(-1,n)**2,1)); i=np.where(e>10**(-38/20))[0]; return i[0]*n, (i[-1]+1)*n
def rms(x): f=x[:len(x)//480*480].reshape(-1,480); e=np.mean(f**2,1); return np.sqrt(e[e>1e-4].mean())
a, f = rd('voice_raw.mp3'), rd('fix_raw.mp3'); s, e = act(f); T=lambda t:int(t*R)
old = a[T(13.5):T(20.2)]; g = rms(old)/rms(f[s:e]); pre, post = T(.12), T(.15)
seg = f[max(0,s-pre):e+post]*g; k=T(.03); seg[:k]*=np.linspace(0,1,k); seg[-k:]*=np.linspace(1,0,k)
A, B = a[:T(13.43)].copy(), a[T(20.31):].copy(); A[-k:]*=np.linspace(1,0,k); B[:k]*=np.linspace(0,1,k)
out = np.concatenate([A, seg, B]); print('fix', len(f)/R, s/R, e/R, 'gain dB', 20*np.log10(g), 'shift', len(out)/R-len(a)/R, 'len', len(out)/R, 'peak', abs(out).max())
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(R),'-ac','1','-i','-','-b:a','192k','voice_fixed.mp3'],input=np.clip(out,-1,1).astype(np.float32).tobytes(),check=True)
