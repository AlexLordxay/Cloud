import sys, math, numpy as np
from PIL import Image, ImageFilter
import astronomy as A
import sky_cal as SC
OBS=SC.OBS; W,H=SC.W,SC.H
TEX=np.asarray(Image.open('/home/user/cloud/planetarium/textures/moon.jpg').convert('L'),np.float32)/255
TH,TW=TEX.shape
def hz(body,t):
    e=A.Equator(body,t,OBS,True,True); h=A.Horizon(t,OBS,e.ra,e.dec,A.Refraction.Normal); return h.azimuth,h.altitude
def star_hz(ra,dec,t):
    h=A.Horizon(t,OBS,ra,dec,A.Refraction.Normal); return h.azimuth,h.altitude
def draw_moon(img,sky,cam,t,fac):
    maz,malt=sky.pl['Moon'][0],sky.pl['Moon'][1]
    vm=SC.enu(maz,malt); px,py,z=sky.project(vm[None,:],cam); x0,y0=float(px[0]),float(py[0])
    f,r,u,fp=cam
    dist=A.GeoMoon(t).Length()*149597870.7
    rad=math.atan(1737.4/dist)*fp*fac
    saz,salt=sky.pl['Sun'][0],sky.pl['Sun'][1]; vs=SC.enu(saz,salt)
    p2=vm+0.02*(vs-vm); p2/=np.linalg.norm(p2); qx,qy,_=sky.project(p2[None,:],cam)
    d=np.array([qx[0]-x0,-(qy[0]-y0)]); d/=np.linalg.norm(d)
    # celestial north at the Moon
    e=A.Equator(A.Body.Moon,t,OBS,True,True); 
    nz=star_hz(e.ra,min(89.9,e.dec+0.3),t); vn=SC.enu(*nz); nx_,ny_,_=sky.project(vn[None,:],cam)
    N=np.array([nx_[0]-x0,-(ny_[0]-y0)]); N/=np.linalg.norm(N); R=np.array([N[1],-N[0]])
    ph=math.radians(A.Illumination(A.Body.Moon,t).phase_angle)
    s=np.array([math.sin(ph)*d[0],math.sin(ph)*d[1],math.cos(ph)])
    ss=3; n=int(rad*2+8)
    ys,xs=np.mgrid[0:n*ss,0:n*ss]/ss
    X=(xs-n/2)/rad; Y=-(ys-n/2)/rad; r2=X**2+Y**2; m=r2<=1; Z=np.sqrt(np.clip(1-r2,0,1))
    U=X*R[0]+Y*R[1]; V=X*N[0]+Y*N[1]
    lat=np.arcsin(np.clip(V,-1,1)); lon=np.arctan2(U,Z)
    tv=TEX[((0.5-lat/np.pi)*(TH-1)).astype(int),(((lon/(2*np.pi)+0.5)%1)*(TW-1)).astype(int)]
    mu0=X*s[0]+Y*s[1]+Z*s[2]; mu=Z
    I=np.where(mu0>0,2*mu0/(mu0+mu+1e-6),0)
    lum=np.clip(tv*1.25*np.clip(I,0,1.4)+tv*0.025,0,None)*m
    col=np.array([1.0,0.97,0.9]) if malt>18 else np.array([1.0,0.86,0.66])
    big=np.zeros((n*ss,n*ss,3),np.float32)+lum[...,None]*col
    small=np.asarray(Image.fromarray((np.clip(big,0,1)*255).astype(np.uint8)).resize((n,n),Image.LANCZOS),np.float32)/255
    a=np.asarray(Image.fromarray((m*255).astype(np.uint8)).resize((n,n),Image.LANCZOS),np.float32)/255
    X0,Y0=int(round(x0-n/2)),int(round(y0-n/2))
    out=img.copy()
    # glow around the Moon
    frac=(1+math.cos(ph))/2
    yy,xx=np.mgrid[0:H,0:W]; d2=np.sqrt((xx-x0)**2+(yy-y0)**2)/max(rad,1)
    glow=(np.exp(-np.clip(d2-1,0,None)*1.6)*0.22+np.exp(-np.clip(d2-1,0,None)*0.25)*0.05)*frac
    out=out+glow[...,None]*np.array([0.75,0.8,0.9])
    y1,y2,x1,x2=max(0,Y0),min(H,Y0+n),max(0,X0),min(W,X0+n)
    if y2>y1 and x2>x1:
        sub=small[y1-Y0:y2-Y0,x1-X0:x2-X0]; aa=a[y1-Y0:y2-Y0,x1-X0:x2-X0][...,None]
        out[y1:y2,x1:x2]=out[y1:y2,x1:x2]*(1-aa*0.25)+sub
    return out
PLEI=[(3.7914,24.1051,2.87),(3.8192,24.0534,3.62),(3.7479,24.1133,3.70),(3.7637,24.3678,3.87),(3.7724,23.9484,4.18),(3.7533,24.4672,4.30),(3.8197,24.1367,5.05),(3.7468,24.2894,5.45),(3.7651,24.5545,5.76)]
STARS={'Регул':(10.1395,11.9672,1.35,(0.8,0.88,1.0)),'Спіка':(13.4199,-11.1613,0.97,(0.75,0.85,1.0)),'Антарес':(16.4901,-26.432,1.06,(1.0,0.62,0.45))}
def bright_point(img,cam,sky,az,alt,mag,col,t):
    v=SC.enu(az,alt); px,py,z=sky.project(v[None,:],cam)
    if z[0]<=0: return img
    x,y=float(px[0]),float(py[0]); a=10**(-0.4*(mag-1.0)); core=1.0+0.5*math.log1p(a)
    R0=40; y1,y2,x1,x2=max(0,int(y-R0)),min(H,int(y+R0+1)),max(0,int(x-R0)),min(W,int(x+R0+1))
    if y2<=y1 or x2<=x1: return img
    yy,xx=np.mgrid[y1:y2,x1:x2]; d2=(xx-x)**2+(yy-y)**2
    prof=np.exp(-d2/(core**2))*1.5*min(1.5,a**0.5)+np.exp(-d2/((core*3)**2))*0.1*min(2,a)
    img[y1:y2,x1:x2]+=prof[...,None]*np.array(col); return img
def scene(name,when_local,az,alt,vfov,fac=2.0,extra=(),pleiades=False,top=0.27,utc_off=2):
    y,mo,d,h,mi=when_local; t=A.Time.Make(y,mo,d,h-utc_off,mi,0) if h>=utc_off else A.Time.Make(y,mo,d,h,mi,0).AddDays(-utc_off/24)
    sky=SC.SkyUA(t); sky.mfrac=A.Illumination(A.Body.Moon,t).phase_fraction
    fp=(H/2)/math.tan(math.radians(vfov/2)); pxdeg=fp*math.pi/180
    camalt=alt-(H/2-top*H)/pxdeg
    im=sky.render(az,camalt,vfov,0.0,twinkle=False)
    cam=sky.camera(az,camalt,vfov)
    img=np.asarray(im,np.float32)/255
    if False:
        for ra,de,m in PLEI[1:]:
            a2,h2=star_hz(ra,de,t); img=bright_point(img,cam,sky,a2,h2,m+0.3,(0.78,0.86,1.0),t)
    for nm in ():
        ra,de,m,c=STARS[nm]; a2,h2=star_hz(ra,de,t); img=bright_point(img,cam,sky,a2,h2,m,c,t)
    if sky.pl['Moon'][1]>-1: img=draw_moon(img,sky,cam,t,fac)
    Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).save(f'/tmp/claude-0/s/419786314978/scratchpad/cal/site/{name}.jpg',quality=86)
    print(name,'sun',round(sky.pl['Sun'][1],1),'moon',[round(v,1) for v in sky.pl['Moon'][:2]])
def mid(t_local,bodies,stars=()):
    y,mo,d,h,mi=t_local; t=A.Time.Make(y,mo,d,h,mi,0).AddDays(-2/24)
    pts=[hz(b,t) for b in bodies]+[star_hz(*STARS[s][:2],t) for s in stars]
    az=math.degrees(math.atan2(sum(math.sin(math.radians(p[0])) for p in pts),sum(math.cos(math.radians(p[0])) for p in pts)))%360
    return az,sum(p[1] for p in pts)/len(pts)
J=[]
def go(name,tl,bodies,stars=(),vfov=20,fac=2.0,pleiades=False,top=0.17):
    if pleiades:
        y,mo,d,h,mi=tl; t=A.Time.Make(y,mo,d,h,mi,0).AddDays(-2/24); p=[hz(A.Body.Moon,t),star_hz(3.7914,24.1051,t)]
        az=math.degrees(math.atan2(sum(math.sin(math.radians(q[0])) for q in p),sum(math.cos(math.radians(q[0])) for q in p)))%360; alt=sum(q[1] for q in p)/2
    else: az,alt=mid(tl,bodies,stars)
    scene(name,tl,az,alt,vfov,fac,stars,pleiades,top)
which=sys.argv[1:] or ['all']
L=[('c_pleiades_dec',(2026,12,22,2,20),[A.Body.Moon],(),9,1.0,True),
('c_jupiter_dec',(2026,12,27,23,40),[A.Body.Moon,A.Body.Jupiter],('Регул',),20,2.0,False),
('c_mars_dec',(2026,12,28,23,0),[A.Body.Moon,A.Body.Mars],(),26,2.0,False),
('c_jupiter_jan',(2027,1,24,1,0),[A.Body.Moon,A.Body.Jupiter],(),14,1.6,False),
('c_pleiades_feb',(2027,2,14,19,0),[A.Body.Moon],(),9,1.0,True),
('c_regulus_feb',(2027,2,20,22,0),[A.Body.Moon],('Регул',),14,1.6,False),
('c_antares_feb',(2027,2,28,6,0),[A.Body.Moon],('Антарес',),16,1.6,False),
('c_pleiades_mar',(2027,3,13,23,0),[A.Body.Moon],(),12,1.2,True),
('c_trio_mar',(2027,3,19,19,0),[A.Body.Moon,A.Body.Mars,A.Body.Jupiter],(),26,2.0,False),
('c_spica_mar',(2027,3,24,4,0),[A.Body.Moon],('Спіка',),16,1.6,False)]
for n,tl,b,s,v,f,pl in L:
    if 'all' in which or n in which: go(n,tl,b,s,v,f,pl)
# wide views
W_=[('w_venus_jan',(2027,1,3,6,50),A.Body.Venus,60),('w_mercury_feb',(2027,2,3,17,45),A.Body.Mercury,50),
('w_jupiter_opp',(2027,2,11,0,30),A.Body.Jupiter,60),('w_mars_opp',(2027,2,19,22,0),A.Body.Mars,60)]
for n,tl,b,v in W_:
    if 'all' in which or n in which:
        az,alt=mid(tl,[b]); scene(n,tl,az,alt,v,2.0,(),False,0.2)
