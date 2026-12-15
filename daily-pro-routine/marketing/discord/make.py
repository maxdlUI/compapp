import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
S=1024; OUT=512; FPS=30; DUR=4.0; N=int(FPS*DUR)
C=S/2; R=360; W=58; GAP=5.5
SH=[(245,245,247),(214,214,218),(178,178,184),(140,140,146),(104,104,110)]
TRACK=(22,22,24)
cl=lambda x:max(0.0,min(1.0,x))
def eo(t): t=cl(t); return 1-(1-t)**3
def eio(t): t=cl(t); return t*t*(3-2*t)
def back(t,s=2.2): t=cl(t)-1; return t*t*((s+1)*t+s)+1
def mix(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def scale(c,k): return tuple(int(v*k) for v in c)
def arc(d,a0,a1,col,r=R,w=W,cx=C,cy=C):
    if a1<=a0 or r<=w/2: return
    d.arc([cx-r,cy-r,cx+r,cy+r],a0-90,a1-90,fill=col,width=int(w))
def pt(a,r): a=math.radians(a-90); return (C+r*math.cos(a),C+r*math.sin(a))
seg=[(i*72+GAP/2,(i+1)*72-GAP/2) for i in range(5)]
# vignette center
g=Image.new("L",(S,S),0); ImageDraw.Draw(g).ellipse([C-R+W,C-R+W,C+R-W,C+R-W],fill=40); g=g.filter(ImageFilter.GaussianBlur(100))
BASE=Image.new("RGB",(S,S),(0,0,0)); BASE.paste((44,44,48),(0,0),g)
rnd=random.Random(7)
SPARK=[(rnd.uniform(0,360),rnd.uniform(380,900),rnd.uniform(0.5,1.0),rnd.uniform(3,9)) for _ in range(70)]
IMP=[[(rnd.uniform(-35,35),rnd.uniform(120,320)) for _ in range(10)] for _ in range(5)]
EXPL=1.0; BACK0=1.35; STEP=0.3; DONE=BACK0+4*STEP+0.42  # ~2.97
def seg_state(i,t):
    """return list of (dr, da, colour, alpha) ; alpha 0..1"""
    if t<0.55: return (0,0,SH[i],1)
    if t<EXPL: # wind-up: brighten + slight pull in
        k=eio((t-0.55)/0.45); return (-26*k, -8*k, mix(SH[i],(255,255,255),k), 1)
    st=BACK0+i*STEP
    if t<st: # blown out
        k=eo((t-EXPL)/0.35); return (-26+420*k, -8+70*k+i*6*k, (255,255,255), 1-k)
    p=back((t-st)/0.34)
    fresh=cl((t-st-0.34)/0.4)
    if t<DONE: return (394*(1-p), 70*(1-p), mix((255,255,255),(226,226,232),fresh), cl((t-st)/0.08))
    k=eio((t-DONE-0.25)/0.6); return (0,0,mix((255,255,255),SH[i],k),1)
frames=[]
for f in range(N):
    t=f/FPS
    im=BASE.copy(); d=ImageDraw.Draw(im)
    add=Image.new("RGB",(S,S),(0,0,0)); ad=ImageDraw.Draw(add)
    # dial ticks spin with the hand during the build
    spin = 0 if t<EXPL else (360*eio((t-EXPL)/(DONE-EXPL)) if t<DONE else 0)
    tb = 0.85 if (t<0.55 or t>DONE) else 0.45
    for k in range(12):
        a=k*30+spin*0.25; r0=R-W/2-46; r1=r0-(34 if k%3==0 else 22)
        d.line([pt(a,r0),pt(a,r1)],fill=scale((235,235,240),tb),width=8 if k%3==0 else 6)
    # track
    for a0,a1 in seg: arc(d,a0,a1,TRACK)
    # segments with motion trails
    for i,(a0,a1) in enumerate(seg):
        for gh in (4,3,2,1,0):
            tt=t-gh*0.022
            dr,da,col,al=seg_state(i,tt)
            if al<=0: continue
            moving = abs(dr)>2
            if gh and not moving: continue
            kk=al*(1 if gh==0 else 0.5/(gh+0.5))
            tgt=d if gh==0 else ad
            arc(tgt,a0+da,a1+da,scale(col,kk),r=R+dr,w=W*(1 if gh==0 else 0.85))
        # impact flash + debris when a segment lands
        st=BACK0+i*STEP+0.12
        if st<=t<st+0.4:
            p=(t-st)/0.4; mid=(a0+a1)/2
            for (da,dist) in IMP[i]:
                x,y=pt(mid+da*0.6,R+W/2+dist*eo(p)); s=max(1,7*(1-p))
                ad.ellipse([x-s,y-s,x+s,y+s],fill=scale((255,255,255),1-p))
            x,y=pt(mid,R); s=90*(1-p)+20
            ad.ellipse([x-s,y-s,x+s,y+s],fill=scale((255,255,255),0.35*(1-p)))
    # sweeping hand during the build
    if EXPL<=t<DONE+0.05:
        ha=360*eio((t-EXPL)/(DONE-EXPL))
        for j in range(14):
            a=ha-j*2.2; k=(1-j/14)**2
            ad.line([pt(a,-40),pt(a,R-W/2-20)],fill=scale((255,255,255),0.9*k),width=10 if j==0 else 14)
        d.ellipse([C-16,C-16,C+16,C+16],fill=(255,255,255))
    # done: flash, double shockwave, sparks
    if DONE<=t<DONE+1.0:
        p=(t-DONE)/1.0
        for off,wid in ((0,14),(0.12,8)):
            q=cl((p-off)/0.75)
            if 0<q<1:
                rr=R+20+q*240; c=int(255*(1-q)**1.5)
                ad.ellipse([C-rr,C-rr,C+rr,C+rr],outline=(c,c,c),width=max(2,int(wid*(1-q))))
        for a,dist,sp,sz in SPARK:
            q=eo(cl(p/0.8*sp*1.3))
            r0=R+q*(dist-R)*0.9
            x0,y0=pt(a,r0); x1,y1=pt(a,r0-40*(1-q)-6)
            c=int(255*(1-cl(p/0.85)))
            ad.line([(x1,y1),(x0,y0)],fill=(c,c,c),width=max(1,int(sz*(1-p))))
        fl=Image.new("L",(S,S),0); ImageDraw.Draw(fl).ellipse([C-R,C-R,C+R,C+R],fill=int(150*(1-cl(p/0.5))**2))
        fl=fl.filter(ImageFilter.GaussianBlur(70)); im.paste((255,255,255),(0,0),fl)
    # glint sweeping over the finished ring
    if DONE+0.45<=t<DONE+1.0:
        p=(t-DONE-0.45)/0.55; ga=-40+p*400
        for j in range(8):
            a=ga-j*3; k=(1-j/8)*0.6
            arc(ad,a,a+3,scale((255,255,255),k),w=W-6)
    glow=add.filter(ImageFilter.GaussianBlur(10))
    arr=np.asarray(im).astype(np.int32)+np.asarray(add).astype(np.int32)+np.asarray(glow).astype(np.int32)//1
    im=Image.fromarray(np.clip(arr,0,255).astype(np.uint8))
    # camera shake on impacts and on done
    sh=0
    for i in range(5):
        st=BACK0+i*STEP+0.12
        if st<=t<st+0.15: sh=max(sh,10*(1-(t-st)/0.15))
    if DONE<=t<DONE+0.25: sh=max(sh,22*(1-(t-DONE)/0.25))
    if sh>0:
        dx=int(rnd.uniform(-sh,sh)); dy=int(rnd.uniform(-sh,sh))
        im2=Image.new("RGB",(S,S),(0,0,0)); im2.paste(im,(dx,dy)); im=im2
    frames.append(im.resize((OUT,OUT),Image.LANCZOS))
frames[0].save("still2.png")
pal=[fr.convert("P",palette=Image.ADAPTIVE,colors=96) for fr in frames]
pal[0].save("repline-icon-v2.gif",save_all=True,append_images=pal[1:],duration=33,loop=0,optimize=True)
for k,ts in enumerate([0.85,1.2,1.75,2.4,3.02,3.3,3.6]): frames[int(ts*FPS)].save(f"g{k}.png")
import os; print(os.path.getsize("repline-icon-v2.gif"),len(frames),round(DONE,2))
