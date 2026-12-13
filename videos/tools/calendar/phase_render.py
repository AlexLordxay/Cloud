import numpy as np, math
from PIL import Image, ImageFilter
tex=np.asarray(Image.open('/home/user/cloud/planetarium/textures/moon.jpg').convert('L'),np.float32)/255
TH,TW=tex.shape
W,H,R,cx,cy=1200,800,250,600,250
def render(phase_deg,lit_right,name):
    ss=2; ys,xs=np.mgrid[0:H*ss,0:W*ss]/ss
    X=(xs-cx)/R; Y=-(ys-cy)/R; r2=X**2+Y**2; m=r2<=1; Z=np.sqrt(np.clip(1-r2,0,1))
    lat=np.arcsin(np.clip(Y,-1,1)); lon=np.arctan2(X,Z)
    val=tex[((0.5-lat/np.pi)*(TH-1)).astype(int),(((lon/(2*np.pi)+0.5)%1)*(TW-1)).astype(int)]
    p=math.radians(phase_deg); sx=math.sin(p)*(1 if lit_right else -1); sz=math.cos(p)
    mu0=X*sx+Z*sz; I=np.where(mu0>0,2*mu0/(mu0+Z+1e-6),0)
    lum=np.clip(val*1.15*np.clip(I,0,1.4)+val*0.02,0,1)*m
    img=np.zeros((H*ss,W*ss,3),np.float32)+lum[...,None]*np.array([1.0,0.98,0.95])
    im=Image.fromarray((img*255).astype(np.uint8)).resize((W,H),Image.LANCZOS)
    a=np.asarray(im,np.float32)/255; g=np.asarray(im.filter(ImageFilter.GaussianBlur(30)),np.float32)/255
    a=np.clip(a+g*0.3,0,1); a=np.maximum(a,np.array([4,6,12])/255)
    rng=np.random.default_rng(3)
    for _ in range(120):
        x,y=rng.integers(0,W),rng.integers(0,H)
        if (x-cx)**2+(y-cy)**2<(R+50)**2: continue
        a[y,x]=np.maximum(a[y,x],rng.uniform(0.12,0.45))
    Image.fromarray((a*255).astype(np.uint8)).save('site/'+name,quality=86)
render(90,True,'moon_first.jpg'); render(90,False,'moon_last.jpg')
