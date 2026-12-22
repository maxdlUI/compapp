from fx import *
from fx import _xx,_yy,_r2
import fx
RED=(60,60,255); INK=(28,16,10); GREEN=(120,220,60)
TOT=1025
# word timing from the voice track (start frame, line, share per word)
VO=json=None
def fr_(p): import cv2 as c; return c.imread(p,-1)
# ---------------------------------------------------------------- helpers
def vhs(x,g,a):
    r=np.random.default_rng(g); x=f32(x); gr=x.mean(2,keepdims=True); x=gr+(x-gr)*(1-.35*a); x[...,2]=np.roll(x[...,2],int(12*a),1); x[...,0]=np.roll(x[...,0],-int(8*a),1)
    off=(np.sin(np.arange(H)*.021+g)*4+r.normal(0,1.5,H))*a; bands=[int((g*97+c*640)%(H+200)-100) for c in range(3)]
    for c,y in enumerate(bands):
        for q in range(max(0,y),min(H,y+90)): off[q]+=130*math.sin((q-y)/90*3.14)*a*(1 if c%2 else -1)
    x=cv2.remap(x,(_xx+off[:,None]).astype(np.float32),_yy,1,borderMode=2)
    for y in bands:
        y0,y1=max(0,y),min(H,y+90)
        if y1>y0: n=(r.random((y1-y0,W))>.80).astype(np.float32); x[y0:y1]+=cv2.blur(n,(17,1))[...,None]*230*a
    x*=1-.2*a*(np.arange(H)%4<2)[:,None,None]; return u8(x)
def rewicon(o,g,a):
    L=np.zeros((H,W),'u1')
    for sx in(0,120): cv2.fillPoly(L,[np.int32([[500+sx,860],[380+sx,960],[500+sx,1060]])],255,cv2.LINE_AA)
    o=shadow(o,L,0,6,18,.5*a); return ink(o,L,WHITE,a*(1 if (g//4)%3 else .45))
def bar(o,pos,pins,a=1.):
    """replay scrubber: shows where in the match we are"""
    x0,x1,y=110,930,1440; X=lambda t:int(lerp(x0,x1,t)); L=np.zeros((H,W),'u1'); cv2.line(L,(x0,y),(x1,y),255,10,cv2.LINE_AA); o=shadow(o,L,0,4,14,.6*a); o=ink(o,L,WHITE,.35*a); L[:]=0; cv2.line(L,(x0,y),(X(pos),y),255,10,cv2.LINE_AA); o=ink(o,L,WHITE,.95*a); L[:]=0; cv2.circle(L,(X(pos),y),20,255,-1,cv2.LINE_AA); o=ink(o,L,WHITE,a)
    for t,kind,s in pins:
        if s<=0: continue
        L=np.zeros((H,W),'u1'); cx,cy=X(t),y-62; r=int(30*s)
        if kind=='x': cv2.circle(L,(cx,cy),r,255,-1,cv2.LINE_AA); o=ink(o,L,RED,a); L[:]=0; q=int(12*s); cv2.line(L,(cx-q,cy-q),(cx+q,cy+q),255,8,cv2.LINE_AA); cv2.line(L,(cx+q,cy-q),(cx-q,cy+q),255,8,cv2.LINE_AA); o=ink(o,L,WHITE,a)
        else: r=int(44*s); cv2.circle(L,(cx,cy-10),r,255,-1,cv2.LINE_AA); cv2.fillPoly(L,[np.int32([[cx-18,cy+22],[cx+18,cy+22],[cx,cy+48]])],255,cv2.LINE_AA); o=ink(o,L,GOLD,a); m=word('!','ArchivoBlack',int(60*s)); o=ink(o,place(m,cx,cy-10),INK,a)
    return o
def lines(o,rows,g,hold=None,sh=.5):
    """rows: (text,width,y,colour,start frame,rot). every row slams in on its own word"""
    for t,w,y,c,s0,rot in rows:
        k=g-s0
        if k<0: continue
        m=fit(t,w); s=lerp(1.55,1,eo(lin(k,0,7))) if s0>0 else 1; a=eo(lin(k,-1,3)) if s0>0 else 1; l=place(m,W/2-20,y,s=s,rot=rot); o=shadow(o,l,0,12,22,sh*a); o=ink(o,l,c,a,hold=hold)
    return o
def cutout(n,f,ex=None):
    """layers of a frozen frame: player, enemy, empty background"""
    im=raw(n,f).copy(); a=mraw(n,f).copy(); en=np.zeros_like(a); im[:400,2215:]=cv2.blur(im[:400,2215:],(151,151)); im[1290:,1900:]=cv2.blur(im[1290:,1900:],(121,121))
    if n=='dth' and f==130: a[:]=0   # hologram moment: the whole picture stays one layer
    if ex:
        x0,x1,y0,y1=ex; from seg import run
        c=im[max(0,y0-60):min(1440,y1+60),x0-60:min(2560,x1+60)]; e=run(c); en[max(0,y0-60):min(1440,y1+60),x0-60:min(2560,x1+60)]=(np.clip((e-.3)/.5,0,1)*255).astype('u1')
    fg=np.maximum(a,en); sm=cv2.resize(im,(640,360),interpolation=cv2.INTER_AREA); hole=cv2.dilate(cv2.resize(fg,(640,360)),np.ones((11,11)))
    bg=cv2.resize(cv2.inpaint(sm,(hole>10).astype('u1')*255,6,cv2.INPAINT_TELEA),(2560,1440),interpolation=cv2.INTER_CUBIC); hb=cv2.GaussianBlur(cv2.dilate(fg,np.ones((21,21))),(0,0),7); hb=(f32(hb)/255)[...,None]
    return a,en,u8(f32(im)*(1-hb)+f32(bg)*hb)
@functools.lru_cache(3)
def cut(n,f,ex): return cutout(n,f,ex)
def cool(im,k=1.): g=f32(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY))[...,None]/255; t=np.float32((70,34,22))*(1-g)+np.float32((235,205,190))*g; return u8(f32(im)*(1-k*.72)+t*k*.72*(.9)+f32(im)*0)
def ring(o,x,y,g,s,col=RED):
    L=np.zeros((H,W),'u1'); R=int(190*s); 
    for i in range(4): cv2.ellipse(L,(int(x),int(y)),(R,R),g*2.2+i*90,0,58,255,11,cv2.LINE_AA)
    cv2.circle(L,(int(x),int(y)),int(R*.80),255,3,cv2.LINE_AA); o=shadow(o,L,0,4,14,.6); return ink(o,L,col)
def cross(o,x,y,s,a=1.):
    L=np.zeros((H,W),'u1'); q=int(92*s); cv2.line(L,(int(x-q),int(y-q)),(int(x+q),int(y+q)),255,34,cv2.LINE_AA); cv2.line(L,(int(x+q),int(y-q)),(int(x-q),int(y+q)),255,34,cv2.LINE_AA); o=shadow(o,L,0,8,18,.6*a); return ink(o,L,RED,a)
def frozen(n,f,ex,cx,z,k,cy=722,amt=1.):
    """bullet-time move: layers slide at their own depth"""
    pl,en,bg=cut(n,f,ex); im=raw(n,f); base=cam(cx,cy,z); d=(cx-1500)
    B=cam(cx-d*.10,cy,z*.985); E=cam(cx,cy,z); P=cam(cx+d*.16,cy+6,z*1.05); o=cool(grade(warp(bg,B)),amt); im2=im
    if ex: me=warp(en,E,border=0); st=outline(me,7); o=shadow(o,st,10,16,24,.5); o=ink(o,st,RED,.95); o=over(o,grade(warp(im,E),1.3),me)
    mp=warp(pl,P,border=0); o=shadow(o,mp,18,26,40,.6); o=over(o,grade(warp(im,P),1.35),mp); return o,mp,E
# ---------------------------------------------------------------- A  0-100
HOOK=[("YOU DIDN'T LOSE",900,300,WHITE,0,0),('THIS FIGHT',640,480,WHITE,0,0)]
EA=(1860,2420,330,1330); EB=(1980,2360,360,1010)
def hook(o,g,hold):
    o=lines(o,HOOK,1,hold); k=g-72; s=1+.0*k; m=fit('HERE.',560); p=1+.22*math.exp(-max(0,k)/4.)*(k>=0); l=place(m,W/2-20,690,s=p); o=shadow(o,l,0,12,22,.5); o=ink(o,l,GOLD,1,hold=hold)
    if k>=2:
        t=eo(lin(k,2,8)); L=np.zeros((H,W),'u1'); cv2.line(L,(210,742),(int(lerp(210,850,t)),int(lerp(742,640,t))),255,30,cv2.LINE_AA); o=shadow(o,L,0,6,14,.5); o=ink(o,L,RED)
    return o
def sA(g):
    if g<22:
        p=interp(g,[(0,126),(22,130)]); im,m=src('dth',p,True); C=cam(lerp(1050,1010,eio(g/22)),722,lerp(1.13,1.1,g/22)); o=grade(warp(im,C)); mm=warp(m,C,border=0); o=u8(f32(o)*.86); o=hook(o,g,None)
        o=bar(o,.94+.03*g/22,[]); return finish(bloom(o,215,.5),g)
    k=g-22; q=eio(lin(g,42,72)); cx=lerp(1010,1990,q); z=lerp(1.10,1.02,q)+.03*lin(g,72,100)
    o,mp,E=frozen('dth',130,EA,cx,z,k,amt=eio(lin(g,40,66))); T=E@np.array([2130,700,1.])
    if g>=58: s=back(lin(g,58,70),1.6); o=ring(o,T[0],T[1]+60,g,1.25*s+.4*(1-lin(g,58,70)))
    v=abs(eio(lin(g+1,42,72))-q)*980*1.4
    if v>6: o=cv2.blur(o,(int(v)|1,1))
    o=hook(o,g,None); o=bar(o,.97,[(.97,'x',back(lin(g,76,84),2.4))])
    if k<20: T0=(520,980); o=shock(o,T0[0],T0[1],60+k*70,70,60*(1-k/20)); o=radial_ca(o,.03*(1-lin(k,0,12)))
    if k<4: o=flash(o,[.9,.55,.25,.1][k]) 
    if g>=74: d=shake(g,74,16); o=cv2.warpAffine(o,np.float32([[1,0,d[0]],[0,1,d[1]]]),(W,H),borderMode=2)
    return finish(bloom(o,225,.4),g,6)
def rewfrom(n,p,sp,cx,z=1.1):
    acc=np.zeros((H,W,3),np.float32); M=cam(cx,722,z)
    for i in range(4): acc+=warp(raw(n,int(round(p+sp*i/4))),M)
    return grade(u8(acc/4))
def sR1(g):   # 100-125 short rewind
    k=g-100; t=eio(k/25); p=lerp(130,96,t); o=rewfrom('dth',p,3,lerp(1990,1960,t)); a=min(1,k/3)*(1-ei(lin(g,119,125),3)); o=vhs(o,g,a); o=rewicon(o,g,a); o=bar(o,lerp(.97,.83,t),[(.97,'x',1)]); return finish(o,g,7*a,False)
def sB(g):    # 125-200
    k=g-125; q=eio(lin(g,140,196)); o,mp,E=frozen('dth',96,EB,lerp(2030,1960,q),lerp(1.12,1.2,q),k,cy=lerp(700,722,q)); T=E@np.array([2140,660,1.])
    s=back(lin(k,3,14),1.8); o=ring(o,T[0],T[1],g,.95*s)
    o=lines(o,[('NOT HERE',860,340,WHITE,127,0),('EITHER.',620,560,GOLD,150,0)],g,None)
    if g>=160: s=lerp(2.2,1,eo(lin(g,160,166))); o=cross(o,T[0],T[1],s*1.1,lin(g,159,163)); 
    o=bar(o,.83,[(.97,'x',1),(.83,'x',back(lin(g,160,168),2.4))])
    if k<4: o=flash(o,.5*(1-k/4))
    if g>=160: d=shake(g,160,18); o=cv2.warpAffine(o,np.float32([[1,0,d[0]],[0,1,d[1]]]),(W,H),borderMode=2)
    return finish(bloom(o,225,.4),g,6)
def sR2(g):   # 200-250 long rewind, all the way to before the round
    k=g-200; t=k/50; e=ei(t,1.6) if t<1 else 1; p=lerp(128,1,e); sp=2+7*t
    if k<42: o=rewfrom('rw',p,sp,1130)
    else: o=rewfrom('lob',lerp(70,40,lin(k,42,50)),4,1060,1.08)
    a=min(1,k/3); o=zoomblur(o,.10*t); o=vhs(o,g,a); o=rewicon(o,g,a); o=bar(o,lerp(.83,.05,e),[(.97,'x',1),(.83,'x',1)]); return finish(o,g,8,False)
# ---------------------------------------------------------------- C 250-375 storm over the lobby, letters stand behind the hill
def grassmask(im):
    h=cv2.cvtColor(cv2.GaussianBlur(im,(0,0),3),cv2.COLOR_BGR2HSV); m=((h[...,0]>18)&(h[...,0]<62)&(h[...,1]>70)).astype('u1')*255; m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((9,9))); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((45,45))); m[900:]=255
    N,L,S,_=cv2.connectedComponentsWithStats(m); 
    if N>1: m=(L==1+S[1:,4].argmax()).astype('u1')*255
    return cv2.GaussianBlur(m,(0,0),2)
@functools.lru_cache(6)
def clouds(seed):
    r=np.random.default_rng(seed); n=np.zeros((H//2,W),np.float32)
    for s,a in((4,1.),(9,.6),(20,.35),(46,.2),(100,.1)): n+=cv2.resize(r.random((max(2,s//2)+2,s)).astype(np.float32),(W,H//2),interpolation=cv2.INTER_CUBIC)*a
    n=(n-n.min())/(n.max()-n.min()); w=np.clip(np.arange(W)/260.,0,1)[None,:]; n=(n*w+n[:,::-1][:, :]*0+np.roll(n,260,1)*(1-w)) if False else n; e=260; b=n[:,-e:].copy(); t=np.linspace(0,1,e,dtype=np.float32)[None,:]; n=n.copy(); n[:,:e]=b[:,::-1]*(1-t)+n[:,:e]*t; return np.vstack([n,n[::-1]])
def bolt(seed,x0,y1):
    r=np.random.default_rng(seed); L=np.zeros((H,W),'u1'); G=np.zeros((H,W),'u1')
    def run(x,y,yend,w,d):
        P=[(x,y)]
        while y<yend: x+=r.normal(0,34); y+=r.uniform(18,52); P.append((x,y)); 
        for (a,b),(c,e) in zip(P,P[1:]): cv2.line(L,(int(a),int(b)),(int(c),int(e)),255,w,cv2.LINE_AA)
        if d<2:
            for q in P[2::3]:
                if r.random()<.5: run(q[0],q[1],q[1]+r.uniform(80,260),max(2,w-4),d+1)
    run(x0,-20,y1,9,0); return L
def extr(o,m,cx,base,s,tilt,hold,depth=26,face=GOLD,side=(12,60,120),ry=0.):
    """solid letters standing upright at base line, seen slightly from below"""
    h,w=m.shape
    for j in range(depth,-1,-1):
        z=1-j*.0052; hw=w*s/2*z; hh=h*s*z; dx=ry*j*2.2; x=cx+dx; b=base-j*tilt; top=.94; q=np.float32([[x-hw*top,b-hh],[x+hw*top,b-hh],[x+hw,b],[x-hw,b]]); X=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),q); l=cv2.warpPerspective(m,X,(W,H)); o=ink(o,l,face if j==0 else tuple(np.float32(side)*(1.25-.8*j/depth)),1,hold=hold)
    return o
def sC(g):
    k=g-250; p=interp(g,[(250,42),(375,114)]); im,m=src('lob',p,True); q=k/125; C=cam(lerp(1020,1000,q),lerp(700,680,q),lerp(1.12,1.24,eio(q))); v=warp(im,C); mm=warp(m,C,border=0); gm=np.maximum(warp(grassmask(im),C,border=0),0); 
    L1=[(0,1.),(3,.2),(5,.9),(70,.9),(73,.25),(76,.6)]; fl=max([a*math.exp(-(k-t)/4.) if k>=t else 0 for t,a in L1])
    n=np.roll(clouds(5),int(k*2.2),1)*.6+np.roll(clouds(9),-int(k*3.4),1)*.4; n=np.clip((n-.32)*2.0,0,1); sky=np.float32((26,12,22))*(1-n[...,None])+np.float32((46,30,150))*n[...,None]; sky*= (.75+.6*np.clip(_yy/900,0,1))[...,None]; sky+=fl*np.float32((210,180,200))*(.35+.65*n[...,None])*.8
    o=u8(sky)
    if k<9 or 70<=k<80: b=bolt(3 if k<9 else 11,760 if k<9 else 250,760); gl=cv2.resize(cv2.GaussianBlur(cv2.resize(b,(W//4,H//4)),(0,0),7),(W,H)); A=1-(k if k<9 else k-70)/10; o=u8(f32(o)+f32(gl)[...,None]*2.2*A*np.float32((1,.75,.95))); o=ink(o,b,(255,240,250),A)
    gg=(f32(gm)/255)[...,None]; ground=f32(grade(v))*np.float32((.62,.50,.42))*(.75+fl*1.1); 
    hill=np.maximum(gm,mm)
    if k>=64:
        t=k-64; r1=back(lin(t,0,13),1.3); r2=back(lin(t,14,27),1.3); hy=interp(k,[(0,770),(125,800)]); m1=word('0 MIN','Anton',400); m2=word('WARM-UP','Anton',400); s1=700/m1.shape[1]; s2=900/m2.shape[1]
        o=extr(o,m1,W/2-20,hy-262+(1-r1)*760,s1,1.5,None,ry=-.9); 
        if t>=14: o=extr(o,m2,W/2-20,hy+18+(1-r2)*420,s2*1.0,1.5,None,face=WHITE,side=(70,50,60),ry=-.9)
    o=u8(f32(o)*(1-gg)+ground*gg); 
    if k<64: o=lines(o,[('YOU LOST IT',860,330,WHITE,253,0),('HERE.',600,560,GOLD,284,0)],g,None)
    st=outline(mm,4); o=ink(o,st,(170,90,255),.55); o=over(o,u8(f32(grade(v,1.35))*(.92+.5*fl)),mm)
    # rain
    r=np.random.default_rng(g); R=np.zeros((H,W),'u1')
    for _ in range(150): x,y,l=r.uniform(-100,W),r.uniform(-100,H),r.uniform(40,130); cv2.line(R,(int(x),int(y)),(int(x+l*.22),int(y+l)),int(r.uniform(60,170)),int(r.integers(1,4)),cv2.LINE_AA)
    o=ink(o,R,(255,225,215),.5); o=bar(o,.05,[(.97,'x',1),(.83,'x',1),(.05,'pin',back(lin(k,3,12),2.2))])
    if k<16: o=shock(o,W/2,800,k*95,90,60*(1-k/16)); o=radial_ca(o,.03*(1-k/16))
    for t0 in(0,77,91):
        if k>=t0: d=shake(k,t0,26 if t0==0 else 14,.82,t0); o=cv2.warpAffine(o,np.float32([[1,0,d[0]],[0,1,d[1]]]),(W,H),borderMode=2)
    o=finish(flash(bloom(o,215,.6),.75*(1-k/3) if k<3 else 0),g,6)
    return tiles(o,lambda:sD(max(375,g)),g-359) if g>=359 else o
def tiles(a,bf,k):
    b=None; o=a.copy(); ys=[0,640,1280,1920]; xs=[0,360,720,1080]; order=[4,1,3,5,7,0,8,2,6]; app=lin(k,0,3); grid=u8(f32(a)*.35+np.float32((190,92,20))*.75)
    for i in range(9):
        r,c=divmod(i,3); y0,y1,x0,x1=ys[r],ys[r+1],xs[c],xs[c+1]; j=order.index(i); t0=3+j*.75; op=lin(k,t0+2.2,t0+7); t=u8(f32(a[y0:y1,x0:x1])*(1-app)+f32(grid[y0:y1,x0:x1])*app)
        if k>=t0: t=u8(f32(t)*.25+np.float32((235,240,244))*.75) if k<t0+1.5 else u8(f32(a[y0:y1,x0:x1])*.3+np.float32((120,128,130))*.7); cv2.line(t,(20,20),(339,619),(240,240,240),3,16); cv2.line(t,(339,20),(20,619),(240,240,240),3,16)
        cv2.rectangle(t,(4,4),(355,635),(255,238,190),5)
        if op<=0: o[y0:y1,x0:x1]=t; continue
        if b is None: b=bf()
        o[y0:y1,x0:x1]=b[y0:y1,x0:x1]
        if op<1:
            an=op*1.45; h=640; w=360; e=math.cos(an); dp=1+.35*math.sin(an); S=np.float32([[0,0],[w,0],[w,h],[0,h]]); D=np.float32([[0,0],[w*e,-h*(dp-1)/2],[w*e,h+h*(dp-1)/2],[0,h]]) if c!=2 else np.float32([[w-w*e,-h*(dp-1)/2],[w,0],[w,h],[w-w*e,h+h*(dp-1)/2]]); X=cv2.getPerspectiveTransform(S,D+np.float32([x0,y0])); o=over(o,u8(f32(cv2.warpPerspective(t,X,(W,H)))*(1-.5*op)),cv2.warpPerspective(np.full((h,w),255,'u1'),X,(W,H)))
    return o
# ---------------------------------------------------------------- phone in 3D
PW,PH=600,1290
def rrect(w,h,r): m=np.zeros((h*2,w*2),'u1'); r*=2; cv2.rectangle(m,(r,0),(w*2-r,h*2),255,-1); cv2.rectangle(m,(0,r),(w*2,h*2-r),255,-1); [cv2.circle(m,(x,y),r,255,-1) for x in(r,w*2-r-1) for y in(r,h*2-r-1)]; return cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA)
@functools.lru_cache(4)
def body(): return rrect(PW,PH,84),rrect(PW-28,PH-28,72)
def front(scr):
    b,s=body(); f=np.zeros((PH,PW,3),'u1'); f[:]=(20,17,16); sc=cv2.resize(scr,(PW-28,PH-28),interpolation=cv2.INTER_AREA); f[14:-14,14:-14]=over(f[14:-14,14:-14],sc,s); cv2.rectangle(f,(PW//2-62,38),(PW//2+62,38),(0,0,0),30,cv2.LINE_AA); return f
def quad3(w,h,cx,cy,s,rx,ry,rz,z=0.,F=2600.):
    P=np.array([[-w/2,-h/2,0],[w/2,-h/2,0],[w/2,h/2,0],[-w/2,h/2,0]],float); P[:,2]+=z; a,b,c=[math.radians(v) for v in(rx,ry,rz)]
    Rx=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]); Ry=np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]]); Rz=np.array([[math.cos(c),-math.sin(c),0],[math.sin(c),math.cos(c),0],[0,0,1]]); Q=P@(Rz@Rx@Ry).T*s; d=F/(F+Q[:,2]); return np.float32(np.stack([cx+Q[:,0]*d,cy+Q[:,1]*d],1))
def lay(o,img,mask,q,col=None,a=1.):
    x0,y0=np.floor(q.min(0)).astype(int)-2; x1,y1=np.ceil(q.max(0)).astype(int)+2; x0,y0=max(0,x0),max(0,y0); x1,y1=min(W,x1),min(H,y1)
    if x1-x0<2 or y1-y0<2: return o
    h,w=mask.shape[:2]; X=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),q-np.float32([x0,y0])); al=(f32(cv2.warpPerspective(mask,X,(x1-x0,y1-y0),flags=cv2.INTER_AREA))/255*a)[...,None]; r=o[y0:y1,x0:x1]; src_=np.float32(col) if img is None else f32(cv2.warpPerspective(img,X,(x1-x0,y1-y0),flags=cv2.INTER_AREA,borderMode=1)); r[:]=u8(f32(r)*(1-al)+src_*al); return o
def phone(o,scr,cx,cy,s,rx,ry,rz,glare=.0):
    b,_=body(); sh=np.zeros((H,W),'u1'); q=quad3(PW,PH,cx,cy+30,s*1.02,rx,ry,rz,30); cv2.fillConvexPoly(sh,np.int32(q),255); o=shadow(o,sh,int(ry*1.2),40,70,.6)
    for j in range(16,0,-1): o=lay(o,None,b,quad3(PW,PH,cx,cy,s,rx,ry,rz,j*3.2),tuple(np.float32((92,80,76))*(1.15 if j in(1,16) else .55+.02*j)))
    f=front(scr); gx=np.linspace(-1,1,PW)[None,:]+np.linspace(-.6,.6,PH)[:,None]; gl=np.exp(-((gx-glare)/.22)**2)*26; f=u8(f32(f)+gl[...,None]); return lay(o,f,b,quad3(PW,PH,cx,cy,s,rx,ry,rz,0))
@functools.lru_cache(20)
def ui(p): return fr_(p)
@functools.lru_cache(2)
def nightbg(): 
    n=clouds(21); o=np.zeros((H,W,3),np.float32); o[:]=np.float32((44,24,12)); a=np.exp(-((_yy-520-160*np.sin(_xx/260.)-120*n)/170)**2); b=np.exp(-((_yy-760-130*np.sin(_xx/310.+2)+90*n)/150)**2); o+=a[...,None]*np.float32((120,92,30))*(.5+n[...,None]); o+=b[...,None]*np.float32((130,40,86))*(.5+n[...,None]); r=np.random.default_rng(4)
    for _ in range(170): x,y=r.integers(0,W),r.integers(0,H); cv2.circle(o,(int(x),int(y)),int(r.integers(1,3)),(230,220,210),-1,cv2.LINE_AA)
    return o
def night(g): return u8(cv2.warpAffine(nightbg(),np.float32([[1.12,0,-65+60*math.sin(g/90.)],[0,1.12,-110+30*math.cos(g/70.)]]),(W,H),borderMode=2))
def sD(g):    # 375-475 one map, fifteen minutes
    k=g-375; o=night(g); t=eo(lin(k,-6,20),4); zoom=ei(lin(k,82,100),2.6); s=lerp(.86,.94,k/100)*(1+zoom*2.6); ry=lerp(-62,-14,t)+k*.12-zoom*4; press=1-.02*math.exp(-abs(k-74)/3.)
    if zoom>0: ry*=1-zoom
    cy=lerp(2500,1180,t)-zoom*(-0); by=.402    # button sits at 46 % of the page
    cx=W/2+10; tx=lerp(cx,W/2+zoom*150*2.6*.5,1 if zoom>0 else 0); cyz=cy+zoom*(1180-960+ (0.5-.457)*PH*3.2*.9) if zoom>0 else cy
    o=lines(o,[('ONE MAP.',760,300,WHITE,379,0),('15 MINUTES.',900,500,GOLD,410,0)],g if zoom<.3 else 0,None) if True else o
    o=phone(o,ui('ui/p1.png'),tx,cyz,s*press,lerp(16,5,t)*(1-zoom),ry,lerp(8,-3,t)*(1-zoom),lerp(-1.6,1.6,(k%60)/60))
    if 70<=k<94:       # tap on Start training
        q=quad3(PW,PH,tx,cyz,s*press,5*(1-zoom),ry,-3*(1-zoom)); X=cv2.getPerspectiveTransform(np.float32([[0,0],[PW,0],[PW,PH],[0,PH]]),q); b=X@np.array([PW*.31,PH*.457,1.]); b=b[:2]/b[2]; a=lin(k,70,74)*(1-lin(k,84,92)); L=np.zeros((H,W),'u1'); cv2.circle(L,(int(b[0]),int(b[1])),int(lerp(74,46,lin(k,70,75))),255,-1,cv2.LINE_AA); o=ink(o,L,WHITE,.45*a)
        if k>=75: L[:]=0; cv2.circle(L,(int(b[0]),int(b[1])),int(50+(k-75)*17),255,9,cv2.LINE_AA); o=ink(o,L,WHITE,a)
    o=zoomblur(o,.25*zoom); return finish(flash(bloom(o,220,.4),ei(lin(k,92,100),2)*.95),g,4)
# ---------------------------------------------------------------- E three sets, five minutes each in 1.25 s
SETS=[('e1',['EDIT','WALL'],[640,760],GOLD,0),('e2',['FREE','BUILD'],[660,800],WHITE,1),('e3',['PIECE','CONTROL'],[660,880],PINK,2)]
def overlay(o,i,k,L=75):
    n=int(23.99*lin(k,3,L-12)) if k<L-10 else 24; im=ui(f'ui/ov/{i}_{n:02d}.png'); h,w=im.shape[:2]; s=930/w*(lerp(1.25,1,back(lin(k,0,8),1.6)) if i==0 else 1)*(1+.05*math.exp(-(k-(L-10))/3.)*(k>=L-10)); q=quad3(w,h,W/2-20,330,s,0,0,0); sh=np.zeros((H,W),'u1'); cv2.fillConvexPoly(sh,np.int32(q),255); o=shadow(o,sh,0,18,34,.35); return lay(o,im[...,:3],im[...,3],q)
def base(i,g):
    n,tx,ws,col,_=SETS[i]; k=g-475-75*i; f=int(clamp((1+k*2.05,1+k*1.25,19+k*1.85)[i],1,159)); f=f if f%2 else f+1; im=raw(n,f); m=mraw(n,f); z=1.14-.05*k/75; C=cam(1075,735,z,rot=1.2*math.sin(k/16.)); v=warp(im,C); 
    v=grade(v,1.25); mm=warp(m,C,border=0); o=u8(f32(v)*.80)
    for r,(t,w) in enumerate(zip(tx,ws)):
        kk=k-2-r*9; 
        if kk<0: continue
        mw=fit(t,w); hh=(290,280,250)[i]; ys=hh/mw.shape[0]; y=600+r*(hh+34); 
        if i==0: l=place(mw,W/2-20,y,sx=1,sy=max(.02,back(lin(kk,0,9),1.8))*ys)
        elif i==1: l=place(mw,W/2-20,y+(1-back(lin(kk,0,10),1.5))*900,sy=ys)
        else: l=place(mw,W/2-20+(1-eo(lin(kk,0,8)))*(1100 if r else -1100),y,sy=ys,rot=-3)
        o=shadow(o,l,0,14,24,.4); o=ink(o,l,col)
    o=over(o,v,mm); o=overlay(o,i,k); o=radial_ca(o,.018*(1-lin(k,0,8)))
    if k>=65: o=flash(o,.10*(1-(k-65)/10),(140,235,120))
    return bloom(o,215,.45)
def cube(a,b,t):
    """both scenes sit on neighbouring faces of a turning cube"""
    o=night(540); an=t*90; F=2300.; S=W/2; fc=[]
    for im,off in((a,0),(b,90)):
        th=math.radians(off-an); P=[]
        for x,y in((-S,-H/2),(S,-H/2),(S,H/2),(-S,H/2)): X=x*math.cos(th)+S*math.sin(th); Z=-(-x*math.sin(th)+S*math.cos(th))+S+520*math.sin(t*math.pi); d=F/(F+Z); P.append((W/2+X*d,H/2+y*d))
        fc.append((abs(off-an),im,np.float32(P),math.cos(th)))
    for _,im,q,c in sorted(fc,key=lambda x:-x[0]):
        if c<=.02: continue
        o=lay(o,u8(f32(im)*(.35+.65*c)),np.full((H,W),255,'u1'),q)
    return o
def sE(g):
    if g<475: g=475
    k=g-475; i=min(2,k//75); kk=k-75*i; o=base(i,g)
    if i==0 and kk>=63: o=cube(o,base(1,550),eio(lin(kk,63,75))*.999)
    if i==1 and kk>=57:  # next set shows inside the letters, letters swallow the screen
        t=lin(kk,57,75); m=fit('NEXT',900); s=lerp(.0,1,back(lin(t,0,.38),1.7)) if t<.45 else math.exp(lerp(0,math.log(46),ei(lin(t,.45,1),1.6))); l=place(m,lerp(W/2-20,W/2-20-0,t),900,s=max(.02,s),sy=1.4) if t<.45 else place(m,W/2-20+255*(s-1),900,s=s,sy=1.4); b=base(2,625); o=shadow(o,l,0,14,30,.6*(1-t)); o=ink(o,outline(l,6),WHITE,1-lin(t,.6,.9)); o=over(o,b,l)
        if kk>=74: o=b
    if g<481: o=flash(o,.9*(1-lin(g,475,481)))
    if i==2 and kk>=60: return finish(o,g,5) if kk<62 else finish(shrink(o,lin(kk,62,75),g),g,5)
    return finish(o,g,5)
def shrink(img,t,g):  # picture folds back into the phone
    e=eio(t); b=night(g); h=int(lerp(H,1200,e)); sc=lerp(H/PH*1.06,.88,e); return phone(b,cv2.resize(img[:, 81:999],(585,1266),interpolation=cv2.INTER_AREA) if t>0 else img,W/2-20,lerp(960,1190,e),sc,0,lerp(0,16,e),0,3)
# ---------------------------------------------------------------- F it runs the timer, it's free (700-849)
def pill(o,txt,y,h,col,ink_,a,font='Barlow'):
    m=word(txt,font,int(h*.62)); w=m.shape[1]+int(h*.9); L=np.zeros((H,W),'u1'); r=rrect(w,h,h//2); x=int(W/2-20-w/2); L[y-h//2:y-h//2+h,x:x+w]=r; o=shadow(o,L,0,14,30,.5*a); o=ink(o,L,col,a); return ink(o,place(m,W/2-20,y),ink_,a)
def sF(g):
    k=g-700; o=night(g); f=ui(f'ui/ph/{int(clamp(k/9.6,0,15)):02d}.png'); go=eio(lin(g,778,796)); t=lin(k,0,8)
    if t<1: E=sE(699) if False else None
    ry=lerp(16,-20,eio(k/80))+go*0; o=phone(o,f,W/2-20,lerp(1190,1590,go),lerp(.88,.82,go),4+go*22,ry,lerp(0,-2,k/80),lerp(-1.5,1.8,(k%70)/70)); 
    if g<792: 
        o=lines(o,[('REPLINE RUNS',800,300,WHITE,703,0),('THE TIMER.',860,495,GOLD,733,0)],g,None) if g<784 else o
    if g>=784:
        kk=g-786; m=word('FREE','Anton',520); w=m.shape[1]; h=m.shape[0]; dr=max(0,1-lin(kk,0,7)); 
        if kk>=0:
            ryy=20*math.sin(kk/22.)-8; s=1.02*(1+1.6*ei(dr,2))
            for j in range(26,-1,-1): o=lay(o,None,m,quad3(w,h,W/2-20,470,s,-10,ryy,0,j*4.),GOLD if j==0 else tuple(np.float32((8,52,112))*(1.3-.8*j/26)))
            L=place(m,W/2,470); sw=np.exp(-((_xx+_yy*.4-lerp(-200,1900,lin(kk,10,34)))/70)**2)*120; mk=f32(cv2.warpPerspective(m,cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),quad3(w,h,W/2-20,470,s,-10,ryy,0,0)),(W,H)))/255; o=u8(f32(o)+(sw*mk)[...,None])
            if 7<=kk<24: o=shock(o,W/2,480,(kk-7)*85,80,46*(1-(kk-7)/17))
            a=eo(lin(kk,11,19)); 
            if a>0: o=pill(o,'repline.pages.dev',int(830+40*(1-a)),130,WHITE,INK,a)
            a=eo(lin(kk,17,25))
            if a>0: m2=word('Sign in: Pro free until 12 February','Barlow',50); l=place(m2,W/2-20,955+30*(1-a)); o=shadow(o,l,0,4,12,.7*a); o=ink(o,l,GOLD,a)
            d=shake(kk,7,24); o=cv2.warpAffine(o,np.float32([[1,0,d[0]],[0,1,d[1]]]),(W,H),borderMode=2)
    o=finish(bloom(o,222,.4),g,4)
    return o
# ---------------------------------------------------------------- G run it back (850-924) H the question (925-1024)
def chip(o,a=1.): return pill(o,'repline.pages.dev',1440,84,(24,16,12),WHITE,.92*a)
def sG(g):
    k=g-850; p=interp(g,[(850,20),(862,38),(925,51.4)]); im,m=src('hero',p,True); q=k/75; sh=shake(g,850,24); C=cam(lerp(1130,1160,q),722,interp(g,[(850,.72),(858,1.10),(925,1.26)]),rot=interp(g,[(850,-5),(860,1.4),(925,-1.6)]),dx=sh[0],dy=sh[1]); v=grade(warp(im,C),1.3); mm=warp(m,C,border=0); o=u8(f32(v)*.82)
    o=lines(o,[('NOW',380,270,WHITE,853,0),('RUN IT',620,520,WHITE,870,0),('BACK.',640,810,GOLD,888,0)],g,mm); o=over(o,v,mm)
    if k<9: o=zoomblur(o,.22*(1-k/9)); o=flash(o,[.95,.6,.35,.15,.05][k] if k<5 else 0)
    o=u8(f32(o)*(1-.35*lin(k,50,75))) if False else o; o=chip(o,eo(lin(k,6,14)))
    return finish(bloom(o,210,.5),g,5)
def sH(g):
    k=g-925; p=interp(g,[(925,52),(931,54),(1024,61)]); im=src('hero',p); q=k/100; d=shake(g,925,36,.88); C=cam(interp(g,[(925,1165),(935,1210),(968,1500),(1024,1720)]),722,1.06+.20*(1-eo(lin(k,0,10)))+.10*q,rot=2*(1-eo(lin(k,0,12)))+d[2]-1.2*q,dx=d[0],dy=d[1]); v=grade(warp(im,C),1.3); o=u8(f32(v)*lerp(.9,.62,lin(k,8,26))); T=C@np.array([1330,830,1.])
    r=np.random.default_rng(77); L=np.zeros((H,W),'u1')
    for _ in range(150): a=r.uniform(0,6.28); vv=r.uniform(12,66); ds=vv*(1-.92**k)/.08; l=vv*.92**k; x=T[0]+math.cos(a)*ds; y=T[1]+math.sin(a)*ds+.12*k*k; cv2.line(L,(int(x),int(y)),(int(x-math.cos(a)*l),int(y-math.sin(a)*l)),255,int(r.integers(2,8)),cv2.LINE_AA)
    o=ink(o,L,(140,220,255),1-lin(k,14,40),add=True)
    if k<22: o=shock(o,T[0],T[1],40+k*74,80,66*(1-k/22)); o=radial_ca(o,.035*(1-lin(k,0,14)))
    if k<3: o=255-o if k==0 else flash(o,.6/k)
    o=lines(o,[('WHAT KILLED YOU',900,330,WHITE,931,0),('LAST GAME?',820,530,GOLD,972,0)],g,None)
    a=eo(lin(k,40,50))
    if a>0:
        cy=int(1240+60*(1-a)); w,h=800,120; M=np.zeros((H,W),'u1'); M[cy-h//2:cy+h//2,W//2-20-w//2:W//2-20+w//2]=rrect(w,h,60); o=shadow(o,M,0,14,30,.5*a); o=ink(o,M,WHITE,.96*a); ops=['my edits','my aim','a third party','my nerves']; kk=max(0,k-50); i=min(3,kk//13); n=int(clamp((kk%13)*2.2,0,99)); t='Comment: '+ops[i][:n]; m=word(t,'Barlow',58); lx=W//2-20-w//2+56; y0=cy-m.shape[0]//2; bl=word('Comment: my','Barlow',58); 
        im2=np.zeros((H,W),'u1'); im2[y0:y0+m.shape[0],lx:lx+m.shape[1]]=m[:, :W-lx]; o=ink(o,im2,INK,a); 
        if (g//8)%2: cv2.rectangle(o,(lx+m.shape[1]+4,cy-30),(lx+m.shape[1]+9,cy+30),(58,194,255),-1)
    o=chip(o); return finish(bloom(o,215,.5),g,5)
MAP=[(0,100,sA),(100,125,sR1),(125,200,sB),(200,250,sR2),(250,375,sC),(375,475,sD),(475,700,sE),(700,850,sF),(850,925,sG),(925,1025,sH)]
