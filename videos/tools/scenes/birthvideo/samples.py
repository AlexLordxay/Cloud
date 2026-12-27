import sys; sys.path[:0]=['scenes/birthvideo','.']; which=sys.argv[1:]; sys.argv=['x','none']
import film as F, sysmap, sysrig as Y, daycomp as DC, compose as C, numpy as np
from PIL import Image, ImageDraw, ImageFilter
E=F.E; P='/tmp/claude-0/s/431662140774/scratchpad/'
def T(im,x,y,s,size,col=(255,255,255),w=600,file='Commissioner.ttf',al=1.0,anchor='mm'):
    f=C.font(file,size,w)
    for bl in (7,3,0): l=Image.new('RGBA',im.size,(0,0,0,0)); ImageDraw.Draw(l).multiline_text((x,y+(2 if bl else 0)),s,font=f,fill=((0,0,0,int(200*al)) if bl else (*col,int(255*al))),anchor=anchor,align='center',spacing=16); im.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
def head(im,big,l1,l2=None):
    T(im,540,330,big,78,(247,190,98),600,'Unbounded.ttf'); T(im,540,425,l1,50,w=700)
    if l2: T(im,540,492,l2,33,(225,232,240),500)
def fin(a,name,fn):
    im=Image.fromarray(E.to_u8(a)).convert('RGBA'); C.draw_logo(im,46,170,1.0,0.0); fn(im); im.convert('RGB').save(P+name,quality=92)
cap=lambda im,s,y=1590,z=46: T(im,540,y,s,z,w=700)
if '1' in which:
    ld=F.load; F.load=lambda p: ld('work/birthvideo/exr_t/soul.exr') if '/hook/' in p else ld(p); fin(F.frame(1.5),'s1.jpg',lambda im:T(im,540,1610,'Це — ти',66,w=700,file='Unbounded.ttf')); F.load=ld
def labels(im,L,skip=(),big=False):
    for n in Y.NM+['Sun']:
        if n in skip or 'm_'+n not in L: continue
        x,y,r=L['m_'+n]
        if not (60<x<1020 and 100<y<1800): continue
        T(im,x,y+r+34,Y.UK.get(n,'Сонце'),34 if not big else 44,(170,215,255) if n=='Earth' else (255,240,214),700)
if '2' in which:
    L={}; a=sysmap.shot(F,3.4,L); fin(a,'s2.jpg',lambda im:(labels(im,L,('Sun',),True),cap(im,'Того дня планети\nстояли саме так',1660)))
if '3' in which:
    L={}; a=sysmap.shot(F,14.2,L); fin(a,'s3.jpg',lambda im:(T(im,540,330,'6 січня 1999',72,(247,190,98),600,'Unbounded.ttf'),labels(im,L,('Sun',)),cap(im,'І крізь них летіло\nтвоє світло',1690)))
if '6' in which:
    L={}; a=sysmap.shot(F,9.7,L); fin(a,'s6.jpg',lambda im:labels(im,L,('Sun','Saturn'),True))
if '7' in which:
    L={}; a=sysmap.shot(F,0.4,L); fin(a,'s7.jpg',lambda im:labels(im,L,('Sun',),True))
if '4' in which:
    L={}; a=DC.city(F,1.0,LAB=L); a=E.post(a.astype(F.F3),seed=1,grain=.006,expo=1.25,bloom=.45,thr=.95,sat=1.1,vig=.25)
    def fn(im):
        head(im,'12:00','Небо над Чернівцями','без денного світла')
        for k,v in L.items():
            if k.startswith('p_') and k[2:] not in ('Уран','Нептун'): T(im,min(max(v[0],110),970),v[1]+(74 if k!='p_Сонце' else 84),k[2:],36,(255,240,214),700)
            if k.startswith('c_') and 60<v[0]<1020 and v[1]>560: T(im,v[0]-40,v[1]+185,k[2:],32,(150,200,255),600)
        cap(im,'Опівдні над містом\nстояли саме ці зорі',1690)
    fin(a,'s4.jpg',fn)
if '5' in which:
    c=F.STILLCAM(); D=F.rays(c); img=DC.day(D,232.0)*.80; a=F.load('work/birthvideo/day_house.exr'); b=F.load('work/birthvideo/day_house_win.exr'); img=img*(1-a[...,3:])+a[...,:3]*.80*F.F3((1.02,.99,.95))+b[...,:3]*1.05; x,y,z=E.project(c,F.G.WINP); yy,xx=np.mgrid[:E.H,:E.W]; d=np.hypot(xx-float(x[0]),(yy-float(y[0]))*.7)/70; img=img+(np.exp(-np.maximum(d-1,0)/1.1)*.16+.05/(1+(d/3)**2))[...,None]*F.F3((1,.66,.30))
    a=E.post(img.astype(F.F3),seed=1,grain=.006,expo=1.0,bloom=.45,thr=.95,sat=1.06,vig=.26); fin(a,'s5.jpg',lambda im:(head(im,'12:00','6 січня 1999 · Чернівці'),T(im,540,1610,'І у Всесвіті стало\nна одну прекрасну\nлюдину більше',58,w=700,file='Unbounded.ttf')))
