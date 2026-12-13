import numpy as np, sys
from PIL import Image, ImageFilter
tex=np.asarray(Image.open('/home/user/cloud/planetarium/textures/moon.jpg').convert('L'),dtype=np.float32)/255
TH,TW=tex.shape
W,H,R,cx,cy=1200,800,290,600,320
def render(penumbra=False):
    ss=2
    ys,xs=np.mgrid[0:H*ss,0:W*ss]/ss
    nx=(xs-cx)/R; ny=-(ys-cy)/R
    r2=nx**2+ny**2; m=r2<=1
    nz=np.sqrt(np.clip(1-r2,0,1))
    lat=np.arcsin(np.clip(ny,-1,1)); lon=np.arctan2(nx,nz)
    u=((lon/(2*np.pi)+0.5)%1)*(TW-1); v=(0.5-lat/np.pi)*(TH-1)
    val=tex[v.astype(int),u.astype(int)]
    val=val**0.95*1.08
    shade=np.ones_like(val)
    if penumbra:
        # Earth's penumbra from the lower left: a soft darkening, strongest at the limb
        d=np.clip(((-nx-ny*0.6)/1.2+0.15),0,1)
        shade=1-0.55*d**1.6
    img=np.zeros((H*ss,W*ss,3),np.float32)
    col=np.array([1.0,0.985,0.96])
    if penumbra: tint=np.stack([shade, shade**1.05, shade**1.15],-1)
    else: tint=shade[...,None]
    img[m]=(val[...,None]*col*tint)[m]
    im=Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).resize((W,H),Image.LANCZOS)
    a=np.asarray(im,np.float32)/255
    # soft glow + faint stars
    glow=np.asarray(im.filter(ImageFilter.GaussianBlur(40)),np.float32)/255
    a=np.clip(a+glow*0.35,0,1)
    rng=np.random.default_rng(7)
    for _ in range(140):
        x,y=rng.integers(0,W),rng.integers(0,H)
        if (x-cx)**2+(y-cy)**2<(R+60)**2: continue
        b=rng.uniform(0.15,0.6); a[y,x]=np.maximum(a[y,x],b)
    bg=np.array([4,6,12])/255
    a=np.maximum(a,bg)
    return Image.fromarray((a*255).astype(np.uint8))
render().save(sys.argv[1]+'/fullmoon.jpg',quality=86)
render(True).save(sys.argv[1]+'/penumbral.jpg',quality=86)
