import json,glob
from fx import *
import fx
from PIL import Image
fx.SCRUB.clear()
PINKX=1130
def bw(im,a=1.,g=None):
    x=f32(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)); x=np.clip((x-118)*1.18+104,0,255)[...,None]; return u8(f32(im)*(1-a)+x*a)
def punch(g,g0,k=.09,n=16): return 1+k*(1-eo((g-g0)/n,4))
def shot(n,p,g,g0,z=1.14,cx=1130,cy=765,push=.0006,k=.09,rot=0,hits=(),h=H,sat=1.18):
    im=src(n,p) if n in('d1','d2','d3','hit2','pc') else raw(n,int(round(p))); zz=z*punch(g,g0,k)*(1+push*(g-g0)); dx=dy=r=0
    for a,amp in hits:
        x,y,q=shake(g,a,amp,.84,3); dx+=x; dy+=y; r+=q
        if g>=a: zz*=1+.05*(amp/24)*.86**(g-a)
    s=h/1440*zz; vh=h/s/2
    cy=min(max(cy,52+vh),1440-vh-2)
    M=cv2.getRotationMatrix2D((cx,cy),rot+r,s); M[0,2]+=W/2-cx+dx; M[1,2]+=h/2-cy+dy
    o=warp(im,M,(W,h),cv2.BORDER_REFLECT_101,cv2.INTER_CUBIC)
    return grade(o,sat)
FT='fonts/lilita-one.ttf'
@functools.lru_cache(maxsize=120)
def capt(t,size):
    f=ImageFont.truetype(FT,size); o=max(8,int(size*.085)); w=int(f.getlength(t))+o*2+40; a,d=f.getmetrics(); im=Image.new('LA',(w,a+d+o*2+40))
    A=Image.new('L',im.size,0); ImageDraw.Draw(A).text((o+20,o+20),t,255,font=f,stroke_width=o,stroke_fill=255)
    F=Image.new('L',im.size,0); ImageDraw.Draw(F).text((o+20,o+20),t,255,font=f)
    A=np.array(A);F=np.array(F); ys=np.where(A.max(1)>0)[0]; return A[ys[0]:ys[-1]+1],F[ys[0]:ys[-1]+1]
CAP=[(0,'How is'),(21,'your duo'),(53,'winning'),(76,'every'),(100,'fight'),(127,'when you'),(144,'play'),(157,'the same'),(181,'hours?'),(220,'See,'),(242,'you load'),(266,'Creative'),(296,'and'),(305,'freebuild'),(332,"till you're"),(352,'bored'),(378,'He opens'),(418,'Repline'),(455,'5 minutes'),(490,'edits'),(518,'5 minutes'),(538,'freebuild'),(573,'5 minutes'),(591,'piece control'),(640,'The timer'),(667,'runs'),(686,'right in'),(711,'his game'),(744,"It's free"),(781,'so'),(800,'try it'),(829,'before'),(844,'he carries'),(871,'you'),(883,'again'),(900,'')]
def yc(g):
    # captions sit on the seam in split screen, lower third-ish otherwise
    ks=[(127,0,960),(220,0,1290),(400,0,960),(455,0,1290),(744,0,960)]
    y=1330
    for k,a,b in ks:
        if g>=k: y=b
    return y
def caption(im,g):
    for (a,t),(b,_) in zip(CAP,CAP[1:]):
        if a<=g<b: break
    if not t: return im
    sz=178 if len(t)<=9 else 158 if len(t)<=11 else 140
    A,F=capt(t,sz); q=g-a; s=interp(q,[(0,.82),(3,1.07),(7,1.),(99,1.)]) if g>2 else 1.; s*=min(1,960/A.shape[1])
    if a==0: s=min(1,960/A.shape[1])
    y=yc(g); al=place(A,W/2,y,s); fi=place(F,W/2,y,s)
    im=shadow(im,al,0,12,14,.45); im=ink(im,al,(14,10,8)); return ink(im,fi,(255,255,255))
def rgba(p): 
    x=cv2.imread(p,-1); return x[...,:3],x[...,3]
@functools.lru_cache(maxsize=80)
def ov(i,e): return rgba(f'ov/{i}_{e:03d}.png')
def paste(im,bgr,a,cx,cy,s,sh=.5):
    h,w=a.shape; M=np.float32([[s,0,cx-w*s/2],[0,s,cy-h*s/2]]); fl=cv2.INTER_AREA if s<.9 else cv2.INTER_CUBIC
    pre=(f32(bgr)*(f32(a)/255)[...,None]); fg=cv2.warpAffine(pre,M,(W,H),flags=fl); al=np.clip(cv2.warpAffine(f32(a),M,(W,H),flags=fl)/255,0,1)
    if sh: im=shadow(im,u8(al*255),0,22,30,sh)
    return u8(f32(im)*(1-al[...,None])+fg)
def overlay(im,g):
    if not 458<=g<744: return im
    if g<518: i,e,g0=0,min(2,(g-458)//24),458
    elif g<573: i,e,g0=1,min(2,(g-518)//24),518
    elif g<648: i,e,g0=2,min(2,(g-573)//28),573
    else:       # time lapse of the real timer: 4:57 -> 0:03
        i=2; g0=573; e=3+5*int(round(58*eio((g-648)/78)))
    b,a=ov(i,min(e,293)); q=g-g0; y=330
    if g0==458: y=lerp(-160,330,back(q/14,1.3)); s=.80
    else: s=.80*interp(q,[(0,1.07),(9,1.),(999,1.)])
    s*=lerp(1,1.1,eio((g-640)/24)); y+=lerp(0,40,eio((g-640)/24))
    if g>=736: y=lerp(y,-200,ei((g-736)/8,2))
    return paste(im,b,a,W/2,y,s)
SEAM=7
def split(top,bot,y=960):
    im=np.zeros((H,W,3),'u1'); y=int(y); im[:max(0,y-SEAM)]=top[960-(y-SEAM):960] if y<960 else top[:y-SEAM]
    im[y+SEAM:]=bot[-(H-y-SEAM):]; return im
_app=None
def app(g):
    global _app
    if _app is None: _app=cv2.imread('app/quick-ph.png')
    sc=330*eio((g-420)/22); z=1.0+.10*eio((g-424)/24)
    y0=int(sc); crop=_app[y0:y0+1040]; o=cv2.resize(crop,(W,960),interpolation=cv2.INTER_AREA)
    if z>1.001: o=cv2.warpAffine(o,cv2.getRotationMatrix2D((330,640),0,z),(W,960),flags=cv2.INTER_CUBIC,borderMode=2)
    return o
def cursor(im,g,x,y,a=1):
    t=lin(g,441,449); r=lerp(18,74,eo(t)); al=(1-t)*a
    if g>=441 and al>0: 
        l=np.zeros((H,W),'u1'); cv2.circle(l,(int(x),int(y)),int(r),255,9,cv2.LINE_AA); im=ink(im,l,(255,255,255),al)
    q=lin(g,430,441); s=1-.16*math.sin(math.pi*lin(g,438,446)); l=np.zeros((H,W),'u1'); cx,cy=x+lerp(260,0,eo(q)),y+lerp(160,0,eo(q)); cv2.circle(l,(int(cx),int(cy)),int(34*s),255,-1,cv2.LINE_AA); im=shadow(im,l,0,6,10,.5); im=ink(im,l,(255,255,255),.86*min(1,q*4)); return im
_dk=None
def site(g):
    global _dk
    if _dk is None: _dk=cv2.imread('app/home-ph.png')
    z=1+.0004*(g-744); o=cv2.resize(_dk[60:1100],(W,960),interpolation=cv2.INTER_AREA)
    return cv2.warpAffine(o,cv2.getRotationMatrix2D((80,330),0,z),(W,960),flags=cv2.INTER_CUBIC,borderMode=2)
_pill=None
def pill(im,g):
    global _pill
    if g<757: return im
    if _pill is None:
        f=ImageFont.truetype('fonts/Barlow.ttf',64); 
        t='repline.pages.dev'; tw=int(f.getlength(t)); w,h=tw+190,124; S=Image.new('RGBA',(w*2,h*2),(0,0,0,0)); d=ImageDraw.Draw(S); d.rounded_rectangle((0,0,w*2-1,h*2-1),h,fill=(12,15,22,255)); S=S.resize((w,h),Image.LANCZOS)
        L=Image.open('/home/user/compapp/daily-pro-routine/marketing/video-assets/logo/repline-logo-transparent.png').convert('RGBA').resize((88,88),Image.LANCZOS); S.alpha_composite(L,(26,18)); d=ImageDraw.Draw(S); d.text((134,h/2),t,(255,255,255,255),font=f,anchor='lm'); a=np.array(S); _pill=(a[...,2::-1].copy(),a[...,3].copy())
    q=g-757; s=interp(q,[(0,.5),(6,1.06),(11,1),(999,1)])
    return paste(im,_pill[0],_pill[1],W/2,1128,s,.55)
def scene(g):
    if g<53:  return shot('d2',interp(g,A1),g,0,z=1.16,cx=1200,cy=800,k=0,hits=((SH1,26),))
    if g<100: return shot('d3',interp(g,A2),g,53,z=1.10,cx=1190,cy=800,hits=((SH2,30),))
    if g<127: return shot('d1',interp(g,A3),g,100,z=1.16,cx=1180,cy=770,hits=((SH3,24),))
    if g<220:
        y=lerp(0,960,back((g-127)/15,1.1)); t=shot('rep',18+(g-127),g,127,z=1.30,cx=1110,cy=880,k=.0,h=960); b=shot('spy',1+(g-127),g,127,z=1.30,cx=1110,cy=900,k=0,h=960)
        if g<142:
            y=min(y,960); base=shot('d1',interp(g,A3),g,100,z=1.16,cx=1180,cy=770); o=base.copy(); k=int(y)
            if k>0: o[:k]=t[960-k:]; o[1920-k:]=b[:k]; o[max(0,k-SEAM):k]=0; o[1920-k:1920-k+SEAM]=0
            return o
        return split(t,b)
    if g<296: return shot('lob',6+(g-220),g,220,z=1.10,cx=1130,cy=760)
    if g<332: return shot('fb1',4+(g-296)*2.0,g,296,z=1.14)
    if g<352: return shot('fb2',30+(g-332)*2.0,g,332,z=1.14,rot=0)
    if g<378:
        if g<359: return shot('bor',26+(g-352)*1.0,g,352,z=1.12)
        im=shot('bor',33,g,359,z=1.24,k=.05,push=.0035); return bw(im)
    if g<400: return shot('rep',52+(g-378),g,378,z=1.16,cx=1110,cy=790)
    if g<455:
        b=shot('rep',52+(g-378),g,378,z=1.30,cx=1110,cy=900,k=0,h=960); t=app(g); y=960*back((g-400)/14,1.0)
        if g<414:
            bg=shot('rep',52+(g-378),g,378,z=1.16,cx=1110,cy=790); M=np.float32([[1,0,0],[0,1,min(y,1000)-960]]); T_=cv2.warpAffine(t,M,(W,H)); m=np.zeros((H,W),'u1'); m[:int(min(y,960))]=255; k=eio((g-400)/14); M2=np.float32([[1,0,0],[0,1,960]]); 
            low=cv2.warpAffine(b,M2,(W,H),borderMode=cv2.BORDER_REPLICATE); im=u8(f32(bg)*(1-k)+f32(low)*k); m2=(m>0)[...,None]; im=np.where(m2,T_,im); yy=int(min(y,960)); im[max(0,yy-SEAM):yy+SEAM]=0; return im
        return cursor(split(t,b),g,335,772) if g>=430 else split(t,b)
    if g<518: return shot('ed',10+(g-455),g,455,z=1.14,cy=780)
    if g<573: return shot('frb',14+(g-518)*2,g,518,z=1.16,cy=760)
    if g<640: return shot('pc',86+(g-573)*.65,g,573,z=1.16,cy=770)
    if g<744: return shot('tim',40+(g-640),g,640,z=1.14,cy=770)
    if g<829: return split(site(g),shot('you',6+(g-744),g,744,z=1.28,cx=1130,cy=860,h=960))
    t=shot('fin',7+(g-829),g,829,z=1.28,cx=1130,cy=800,h=960,k=.07)
    if g<CUT: b=shot('hit2',lerp(HH-22,HH+2,(g-829)/(CUT-829)),g,829,z=1.28,cx=1130,cy=930,h=960,hits=((CUT-4,16),))
    else: b=bw(shot('hit2',HH+2,g,CUT,z=1.42,cx=1130,cy=930,h=960,k=.06,push=.002))
    return split(t,b)
CUT=871; HH=44
SH1,SH2,SH3=32,76,106
F1,F2,F3=34,46,44
def setshots(a,b,c):
    global A1,A2,A3
    A1=[(0,a-15),(SH1,a),(SH1+8,a+3),(53,a+13)]; A2=[(53,b-20),(SH2,b),(SH2+8,b+3),(100,b+12)]; A3=[(100,c-7),(SH3,c),(127,c+14)]
setshots(F1,F2,F3)
CUTS=[53,100,220,296,332,378,455,518,573,640,829]
def render(g):
    im=scene(g)
    for h_,a in((SH1,.0),(SH2,.0),(SH3,.0),(359,.55)): 
        if 0<=g-h_<4 and a: im=flash(im,a*(1-(g-h_)/4))
    for c in CUTS:
        if 0<=g-c<4: im=zoomblur(im,.05*(1-(g-c)/4),(W/2,H/2),7)
    im=bloom(im,232,.3); im=overlay(im,g); im=pill(im,g); im=caption(im,g)
    return finish(im,g,2.2,False)
