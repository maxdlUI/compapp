import cv2,numpy as np,functools,os,math
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
W,H=1080,1920
GOLD=(58,194,255); PINK=(190,120,255); WHITE=(250,248,246); NAVY=(40,21,11); CYAN=(255,214,60)
rng=np.random.default_rng(7)
def clamp(x,a=0.,b=1.): return max(a,min(b,x))
def lin(g,a,b): return clamp((g-a)/(b-a))
def eo(x,p=3): return 1-(1-clamp(x))**p
def ei(x,p=3): return clamp(x)**p
def eio(x): x=clamp(x); return x*x*(3-2*x)
def back(x,s=1.7): x=clamp(x)-1; return x*x*((s+1)*x+s)+1
def lerp(a,b,t): return a+(b-a)*t
def interp(g,pts):
    for (a,x),(b,y) in zip(pts,pts[1:]):
        if g<=b: return lerp(x,y,clamp((g-a)/(b-a)))
    return pts[-1][1]
# ---------- footage
SCRUB={'hero':(53,1155,1080,1420,1160),'echo':(0,1155,1080,1420,1160),'k1':(27,1155,1080,1420,1160),'k2':(25,1105,905,1480,960),'k3':(18,1105,905,1480,960),'k4':(14,1105,905,1480,960),
 'trkA':(0,1105,905,1480,960)}
@functools.lru_cache(maxsize=14)
def raw(n,f):
    N=len(os.listdir(f'src/{n}')); f=int(clamp(f,1,N)); im=cv2.imread(f'src/{n}/{f:04d}.jpg')
    if n in SCRUB and f>=SCRUB[n][0]:      # other players' names out
        _,x0,y0,x1,y1=SCRUB[n]; r=im[y0:y1,x0:x1]; b=cv2.blur(cv2.medianBlur(r,31),(41,41)); m=np.zeros(r.shape[:2],np.float32); m[14:-14,20:-20]=1; m=cv2.GaussianBlur(m,(0,0),7)[...,None]
        im[y0:y1,x0:x1]=(b*m+r*(1-m)).astype('u1')
    return im
@functools.lru_cache(maxsize=14)
def mraw(n,f):
    p=f'mat/{n}/{int(f):04d}.png'
    if not os.path.exists(p):
        fs=sorted(int(x[:4]) for x in os.listdir(f'mat/{n}')); f=min(fs,key=lambda q:abs(q-f)); p=f'mat/{n}/{f:04d}.png'
    m=cv2.imread(p,0)
    if n=='echo':   # name plate sits on her leg: keep only skin and pink there
        c=cv2.cvtColor(raw(n,int(f))[1020:1205,1150:1500],cv2.COLOR_BGR2HSV); k=(((c[...,0]<16)|(c[...,0]>148))&(c[...,1]>38)&(c[...,2]>95)).astype('u1')*255; k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,np.ones((41,41))); k=cv2.morphologyEx(k,cv2.MORPH_OPEN,np.ones((15,15))); m[1020:1205,1150:1500]=np.minimum(m[1020:1205,1150:1500],cv2.GaussianBlur(k,(0,0),2))
    if n=='hero' and f<48: m[:600]=0
    return m
_dis=None
@functools.lru_cache(maxsize=6)
def flow(n,a,b):
    global _dis
    if _dis is None: _dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    A=cv2.resize(cv2.cvtColor(raw(n,a),cv2.COLOR_BGR2GRAY),(1280,720),interpolation=cv2.INTER_AREA); B=cv2.resize(cv2.cvtColor(raw(n,b),cv2.COLOR_BGR2GRAY),(1280,720),interpolation=cv2.INTER_AREA)
    F=_dis.calc(A,B,None); return cv2.resize(F,(2560,1440))*2
_gx,_gy=np.meshgrid(np.arange(2560,dtype=np.float32),np.arange(1440,dtype=np.float32))
@functools.lru_cache(maxsize=400)
def jump(n,a):
    """the game camera itself cuts here: never blend across it"""
    A=cv2.resize(raw(n,a),(320,180),interpolation=cv2.INTER_AREA); B=cv2.resize(raw(n,a+1),(320,180),interpolation=cv2.INTER_AREA); F=cv2.resize(flow(n,a,a+1),(320,180))/8
    gx,gy=np.meshgrid(np.arange(320,dtype=np.float32),np.arange(180,dtype=np.float32)); W2=cv2.remap(B,gx+F[...,0],gy+F[...,1],1,borderMode=1); e=np.abs(A.astype(np.float32)-W2).mean(2)[20:160,60:260]; return float((e>30).mean())>.07
def src(n,p,matte=False):
    """frame at fractional position, true in-between frames from optical flow"""
    a=int(math.floor(p)); t=p-a
    if t<.04: return (raw(n,a),mraw(n,a)) if matte else raw(n,a)
    if t>.96: return (raw(n,a+1),mraw(n,a+1)) if matte else raw(n,a+1)
    if jump(n,a):
        k=a if t<.5 else a+1; return (raw(n,k),mraw(n,k)) if matte else raw(n,k)
    Ff=flow(n,a,a+1); Fb=flow(n,a+1,a)
    def mk(A,B):
        x=cv2.remap(A,_gx-t*Ff[...,0],_gy-t*Ff[...,1],1,borderMode=cv2.BORDER_REPLICATE); y=cv2.remap(B,_gx-(1-t)*Fb[...,0],_gy-(1-t)*Fb[...,1],1,borderMode=cv2.BORDER_REPLICATE)
        return cv2.addWeighted(x,1-t,y,t,0)
    im=mk(raw(n,a),raw(n,a+1))
    return (im,mk(mraw(n,a),mraw(n,a+1))) if matte else im
def cam(cx=1130,cy=722,z=1.1,rot=0,dx=0,dy=0):
    s=H/1440*z; M=cv2.getRotationMatrix2D((cx,cy),rot,s); M[0,2]+=W/2-cx+dx; M[1,2]+=H/2-cy+dy; return M
def warp(im,M,size=(W,H),border=cv2.BORDER_REFLECT_101,interp=cv2.INTER_LINEAR): return cv2.warpAffine(im,M,size,flags=interp,borderMode=border)
def view(im,**k): return warp(im,cam(**k),interp=cv2.INTER_CUBIC)
def mblur(im,cams,border=cv2.BORDER_REFLECT_101):
    acc=np.zeros((H,W,3),np.float32)
    for c in cams: acc+=warp(im,c,border=border)
    return (acc/len(cams)).astype('u1')
def f32(x): return x.astype(np.float32)
def u8(x): return np.clip(x,0,255).astype('u1')
# ---------- grade / optics
_yy,_xx=np.mgrid[0:H,0:W].astype(np.float32); _r2=((_xx-W/2)/(W*.72))**2+((_yy-H/2)/(H*.62))**2
VIG=np.clip(1.06-.34*_r2,.0,1.06)[...,None]
_l=np.arange(256)/255.
def _curve(c,lift,gain): 
    s=1/(1+np.exp(-((_l**1.28)-.47)*c)); s=(s-s[0])/(s[-1]-s[0]); return np.clip((lift+(gain-lift)*s)*255,0,255).astype('u1')
LUT=np.dstack([_curve(3.6,.05,.955),_curve(3.8,.012,.95),_curve(4.0,.0,.985)])
def grade(im,sat=1.22):
    im=cv2.LUT(im,LUT); g=f32(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY))[...,None]; return u8(g+(f32(im)-g)*sat)
def bloom(im,th=200,amt=.55,s=22):
    th=max(th,222); amt*=.62
    sm=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA); hi=np.clip(f32(sm)-th,0,255)*(255/(255-th)); b=cv2.resize(cv2.GaussianBlur(hi,(0,0),s/2),(W,H)); return u8(f32(im)+b*amt)
_GR=[np.random.default_rng(i).normal(0,1,(H//2,W//2)).astype(np.float32) for i in range(6)]
def finish(im,g,grain=5,vig=True):
    x=f32(im)
    if vig: x*=VIG
    x+=cv2.resize(_GR[g%6],(W,H))[...,None]*grain; return u8(x)
def chroma(im,d,ang=0):
    if d<.6: return im
    c,s=math.cos(ang)*d,math.sin(ang)*d; o=im.copy()
    o[...,2]=cv2.warpAffine(im[...,2],np.float32([[1,0,c],[0,1,s]]),(W,H),borderMode=1); o[...,0]=cv2.warpAffine(im[...,0],np.float32([[1,0,-c],[0,1,-s]]),(W,H),borderMode=1); return o
def radial_ca(im,k):
    if k<.0008: return im
    o=im.copy()
    for ch,z in ((2,1+k),(0,1-k)): o[...,ch]=cv2.warpAffine(im[...,ch],cv2.getRotationMatrix2D((W/2,H/2),0,z),(W,H),borderMode=2)
    return o
def shock(im,cx,cy,r,w,amp):
    """refracting shock ring"""
    dx=_xx-cx; dy=_yy-cy; d=np.sqrt(dx*dx+dy*dy)+1e-3; k=np.exp(-((d-r)/w)**2)*amp; o=cv2.remap(im,(_xx-dx/d*k).astype(np.float32),(_yy-dy/d*k).astype(np.float32),1,borderMode=2)
    return u8(f32(o)+(np.exp(-((d-r)/(w*.35))**2)*min(1,amp/40)*70)[...,None])
def flash(im,a,col=(255,255,255)): return im if a<=.01 else u8(f32(im)*(1-a)+np.float32(col)*a)
def zoomblur(im,k,c=(W/2,H/2),n=8):
    if k<.004: return im
    acc=np.zeros((H,W,3),np.float32)
    for i in range(n): acc+=cv2.warpAffine(im,cv2.getRotationMatrix2D(c,0,1+k*i/n),(W,H),borderMode=2)
    return (acc/n).astype('u1')
def shake(g,g0,amp,dec=.86,seed=0):
    if g<g0: return 0,0,0
    a=amp*dec**(g-g0); r=np.random.default_rng(int(g)*13+seed); return a*r.uniform(-1,1),a*r.uniform(-1,1),a*.03*r.uniform(-1,1)
# ---------- type
FONT={k:f'fonts/{k}.ttf' for k in('Anton','ArchivoBlack','Serif','Mono','Marker','Barlow')}
@functools.lru_cache(maxsize=200)
def word(t,font='Anton',size=400,track=0,stroke=0,fill=True):
    f=ImageFont.truetype(FONT[font],size); ws=[f.getlength(c) for c in t]; w=int(sum(ws)+track*(len(t)-1))+80; a,d=f.getmetrics(); im=Image.new('L',(w,a+d+80),0); dr=ImageDraw.Draw(im); x=40
    for c,cw in zip(t,ws):
        if fill: dr.text((x,40),c,255,font=f,stroke_width=stroke,stroke_fill=255)
        else:
            dr.text((x,40),c,255,font=f,stroke_width=stroke,stroke_fill=255); t2=Image.new('L',im.size,0); ImageDraw.Draw(t2).text((x,40),c,255,font=f); im=Image.fromarray(np.where(np.array(t2)>0,255-np.array(t2),np.array(im)).astype('u1')); dr=ImageDraw.Draw(im)
        x+=cw+track
    m=np.array(im); ys=np.where(m.max(1)>0)[0]; xs=np.where(m.max(0)>0)[0]; m=m[ys[0]:ys[-1]+1,xs[0]:xs[-1]+1]; return cv2.copyMakeBorder(m,4,4,4,4,cv2.BORDER_CONSTANT,value=0)
def fit(t,w,font='Anton',**k):
    m=word(t,font,400,**k); return word(t,font,int(400*w/m.shape[1]),**k)
def place(m,cx,cy,s=1,rot=0,sx=1,sy=1,shx=0):
    h,w=m.shape[:2]; r=math.radians(rot); c,si=math.cos(r),math.sin(r); A=np.array([[c,-si],[si,c]])@np.array([[s*sx,shx*s],[0,s*sy]]); t=np.array([cx,cy])-A@np.array([w/2,h/2]); return cv2.warpAffine(m,np.float32(np.hstack([A,t[:,None]])),(W,H),flags=cv2.INTER_AREA if s<.8 else 1)
def ink(im,m,col,a=1.,hold=None,add=False):
    al=f32(m)/255*a
    if hold is not None: al*=1-f32(hold)/255
    al=al[...,None]; return u8(f32(im)+np.float32(col)*al) if add else u8(f32(im)*(1-al)+np.float32(col)*al)
def over(im,fg,m,a=1.):
    al=(f32(m)/255*a)[...,None]; return u8(f32(im)*(1-al)+f32(fg)*al)
def shadow(im,m,dx,dy,s,a): 
    b=cv2.GaussianBlur(cv2.resize(cv2.warpAffine(m,np.float32([[1,0,dx],[0,1,dy]]),(W,H)),(W//4,H//4)),(0,0),s/4); al=(f32(cv2.resize(b,(W,H)))/255*a)[...,None]; return u8(f32(im)*(1-al))
def outline(m,w): return cv2.dilate(m,cv2.getStructuringElement(2,(2*w+1,2*w+1)))
