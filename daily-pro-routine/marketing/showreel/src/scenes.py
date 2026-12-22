from fx import *
from fx import _xx,_yy,_r2
import json
# =============== S0 raw clip in a plain timeline (0-99)
@functools.lru_cache(1)
def thumbs():
    seq=[('hero',53),('trkB',24),('trkB',60),('m1',8),('m6',8),('m5',8),('echo',30),('gl1',20),('gl2',40),('k1',28),('k2',25),('k3',23),('k4',24)]
    w=150; o=np.zeros((130,w*len(seq),3),'u1')
    for i,(n,f) in enumerate(seq): o[:,i*w:(i+1)*w-4]=cv2.resize(raw(n,f)[60:1380,520:2043],(w-4,130),interpolation=cv2.INTER_AREA)
    return o
def s0(g):
    im=np.zeros((H,W,3),'u1'); im[:]=(14,12,12)
    c=src('hero',1+g); z=1+.9*ei(lin(g,76,99),4); hw,hh=1080,608
    d=shake(g,84,1+10*lin(g,84,99),1.0); rot=0
    M=cv2.getRotationMatrix2D((1280,720),rot,1080/2560*z); M[0,2]+=W/2-1280+d[0]; M[1,2]+=820-720+d[1]
    fr=cv2.warpAffine(c,M,(W,H),flags=cv2.INTER_AREA); m=cv2.warpAffine(np.full(c.shape[:2],255,'u1'),M,(W,H)); im=over(im,fr,m)
    a=1-lin(g,84,92)
    if a>0:
        im=ink(im,place(word('raw clip','ArchivoBlack',118),W/2,380),WHITE,a)
        # timeline: thumbs slide towards the playhead, the edit block starts at the drop
        T=thumbs(); X=540+(100-g)*4.6; tw=T.shape[1]; y=1290
        cv2.rectangle(im,(0,y-14),(W,y+144),(26,23,23),-1)
        x0=int(X); 
        rawst=np.hstack([cv2.resize(raw('hero',f)[:,:],(231,130),interpolation=cv2.INTER_AREA) for f in (1,30,60)]); rx=x0-rawst.shape[1]
        s=max(0,-rx); e=min(rawst.shape[1],W-rx)
        if e>s: im[y:y+130,rx+s:rx+e]=u8(f32(rawst[:,s:e]).mean(2,keepdims=True)*.55)
        e=min(tw,W-x0)
        if e>0: im[y:y+130,x0:x0+e]=T[:,:e]; cv2.rectangle(im,(x0,y-6),(min(W,x0+tw),y+136),GOLD,6)
        lab=word('edit','ArchivoBlack',62); lx=x0+lab.shape[1]//2
        if x0<W: im=ink(im,place(lab,lx+6,y-66),GOLD)
        cv2.rectangle(im,(537,y-40),(543,y+170),WHITE,-1); cv2.fillPoly(im,[np.int32([[520,y-62],[560,y-62],[560,y-44],[540,y-24],[520,y-44]])],WHITE)
    im=chroma(im,16*ei(lin(g,80,99),2))
    return flash(im,.0)
# =============== S1 same moment, edited (100-224)
@functools.lru_cache(1)
def frz():
    """frozen shot: player, enemy, gun flash and a rebuilt empty background"""
    im=raw('hero',53); import onnxruntime as ort
    from seg import run
    a=mraw('hero',53).copy(); c=im[:,350:1790]; e=(run(c)*255).astype('u1'); en=np.zeros_like(a); en[:,350:1790]=e; en[:,:1300]=0; en[:770]=0; en[:,1560:]=0; gm=np.full((650,400),cv2.GC_BGD,'u1'); cr=im[790:1440,1190:1590]; gy=cv2.cvtColor(cr,cv2.COLOR_BGR2GRAY); gm[25:,45:330]=cv2.GC_PR_BGD; er=e[790:1440,840:1240]; gm[(er>60)&(gm==cv2.GC_PR_BGD)]=cv2.GC_PR_FGD; gm[(gy<70)&(er>120)]=cv2.GC_FGD; gm[(gy>150)&(gm==cv2.GC_PR_FGD)]=cv2.GC_PR_BGD
    cv2.setRNGSeed(1); cv2.grabCut(cr,gm,None,np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_MASK); k_=((gm==1)|(gm==3)).astype('u1'); k_=cv2.morphologyEx(k_,cv2.MORPH_CLOSE,np.ones((11,11))); NN,LL,SS,_c=cv2.connectedComponentsWithStats(k_)
    for ii in range(1,NN):
        if SS[ii][4]<1500: k_[LL==ii]=0
    en=np.zeros_like(a); en[790:1440,1190:1590]=cv2.GaussianBlur(k_*255,(0,0),1.6)
    b=f32(im); hot=((b[...,2]>225)&(b[...,2]-b[...,0]>12)).astype('u1')*255; z=np.zeros_like(hot); z[770:960,1170:1360]=hot[770:960,1170:1360]; hot=cv2.GaussianBlur(cv2.morphologyEx(z,cv2.MORPH_CLOSE,np.ones((9,9))),(0,0),4)
    fg=np.maximum(np.maximum(a,en),hot); sm=cv2.resize(im,(640,360),interpolation=cv2.INTER_AREA); hole=cv2.dilate(cv2.resize(fg,(640,360)),np.ones((13,13)))
    bg=cv2.resize(cv2.inpaint(sm,(hole>10).astype('u1')*255,7,cv2.INPAINT_TELEA),(2560,1440),interpolation=cv2.INTER_CUBIC); hb=cv2.GaussianBlur(cv2.dilate(fg,np.ones((25,25))),(0,0),8); hb=(f32(hb)/255)[...,None]
    return fg,u8(f32(im)*(1-hb)+f32(bg)*hb)
def halftone(gray,dark,light,cell=15,ang=22):
    a=math.radians(ang); u=(_xx*math.cos(a)+_yy*math.sin(a))/cell; v=(-_xx*math.sin(a)+_yy*math.cos(a))/cell
    d=np.sqrt((u-np.round(u))**2+(v-np.round(v))**2); r=np.sqrt(np.clip(cv2.GaussianBlur(f32(gray),(0,0),5)/255,0,1))*.74; k=np.clip((r-d)*cell*.7+.5,0,1)[...,None]
    return u8(np.float32(dark)*(1-k)+np.float32(light)*k)
def scribble(im,m,g,col,off=34,w=7):
    """hand-drawn outline, redrawn every 4 frames"""
    r=np.random.default_rng(g//4); mm=cv2.dilate(m,cv2.getStructuringElement(2,(2*off+1,)*2)); cs,_=cv2.findContours((cv2.GaussianBlur(mm,(0,0),9)>127).astype('u1'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    lay=np.zeros((H,W),'u1')
    for c in cs:
        if len(c)<300: continue
        p=c[::26,0].astype(np.float32); p+=r.normal(0,5,p.shape); cv2.polylines(lay,[np.int32(p)],True,255,w,cv2.LINE_AA)
        q=p+r.normal(0,7,p.shape)+4; cv2.polylines(lay,[np.int32(q[:len(q)//2])],False,255,max(2,w-3),cv2.LINE_AA)
    return ink(im,lay,col)
def s1(g):
    if g<150:
        p=interp(g,[(100,24),(110,41),(138,51),(141,52),(150,53)]); im,m=src('hero',p,True); q=lin(g,100,150)
        z=interp(g,[(100,.62),(107,1.04),(150,1.13)]); cx=lerp(1130,1160,eio(q)); r=interp(g,[(100,-4),(108,1.5),(150,-1.5)]); sh=shake(g,100,26)
        C=cam(cx=cx,cy=lerp(722,790,q),z=z,rot=r+sh[2],dx=sh[0],dy=sh[1]); o=grade(warp(im,C)); mm=warp(m,C,border=0)
        # letters drift apart as time slows down
        n=1+int(6*eio(lin(g,112,146))); t='SL'+'O'*n+'W'; a=eo(lin(g,109,115)); w=word(t,'Anton',330,track=int(6+10*lin(g,112,150))); s=min(1.35,980/w.shape[1]); 
        bgd=u8(f32(o)*(1-.38*eio(lin(g,108,125)))); o=over(bgd,o,mm)
        lay=place(w,W/2,455,sx=s,sy=1.42); o=ink(o,lay,WHITE,a,hold=mm)
        if g<109: o=zoomblur(o,.22*(1-lin(g,100,109))); o=radial_ca(o,.02*(1-lin(g,100,109)))
        o=bloom(o,185,.6); return finish(flash(o,[.95,.6,.3,.1][g-100] if g<104 else 0),g)
    if g<200:
        im=raw('hero',53); fg,bg=frz(); k=g-150; q=eo(k/50,2); alt=k>=25
        Cb=cam(1160,790,lerp(1.13,1.18,q),lerp(-1.5,-3.2,q)); Cf=cam(1160,800,lerp(1.13,1.27,q),lerp(-1.5,1.6,q),dx=lerp(0,10,q)); 
        b=warp(bg,Cb); gr=cv2.createCLAHE(3,(8,8)).apply(cv2.cvtColor(b,cv2.COLOR_BGR2GRAY)); o=halftone(gr,(66,14,40) if not alt else (12,18,24),(168,92,255) if not alt else (40,176,255))
        ck=warp(fg,Cf,border=0); f=grade(warp(im,Cf),1.35)
        # rays from the muzzle
        mz=(Cf@np.array([1300,850,1.])); rr=np.random.default_rng(k//3); ray=np.zeros((H,W),'u1')
        for i in range(34):
            an=rr.uniform(0,6.283); r0=rr.uniform(430,640); wd=rr.uniform(.006,.022); cv2.fillPoly(ray,[np.int32([[mz[0]+r0*math.cos(an),mz[1]+r0*math.sin(an)],[mz[0]+2400*math.cos(an-wd),mz[1]+2400*math.sin(an-wd)],[mz[0]+2400*math.cos(an+wd),mz[1]+2400*math.sin(an+wd)]])],255,cv2.LINE_AA)
        o=ink(o,ray,(250,240,255),.8)
        pop=back(lin(k,0,9),2.2) if not alt else back(lin(k,25,31),1.6)*.08+.92+0
        w=fit('FREEZE',1010); lay=place(w,W/2,470,s=lerp(1.9,1,eo(lin(k,0,8))),sy=1.55,rot=lerp(-2,-4,q))
        o=shadow(o,lay,14,18,10,.5); o=ink(o,lay,WHITE if not alt else (24,18,14),1)
        st=outline(ck,15); o=shadow(o,st,20,30,40,.55); o=ink(o,st,WHITE); o=over(o,f,ck); o=scribble(o,ck,k,GOLD if not alt else WHITE,off=52)
        if k<26: o=shock(o,mz[0],mz[1],60+k*62,70,58*(1-k/26))
        if k in(0,1): o=255-o
        if k==2: o=flash(o,.8)
        if k in(25,): o=flash(o,.5)
        o=radial_ca(o,.022*(1-lin(k,0,14))); d=shake(k,0,34); o=cv2.warpAffine(o,np.float32([[1,0,d[0]],[0,1,d[1]]]),(W,H),borderMode=2)
        return finish(bloom(o,225,.3),g,7)
    p=round(interp(g,[(200,53),(206,60),(225,92)])); im,m=src('hero',p,True); q=lin(g,200,225); d=shake(g,200,30)
    C=cam(lerp(1160,1090,eio(q)),lerp(800,722,q),interp(g,[(200,1.5),(208,1.12),(225,1.10)]),rot=d[2],dx=d[0],dy=d[1]); o=grade(warp(im,C)); o=bloom(o,185,.6)
    if g<206: o=zoomblur(o,.2*(1-lin(g,200,206)))
    o=finish(flash(o,.7*(1-lin(g,200,205))),g)
    if g>=209: o=tiles(o,lambda:s2(max(225,g)),g-209)
    return o
# --- transition: Fortnite edit grid (3x3 tiles get selected, then open)
def tiles(a,bf,k):
    b=None; o=a.copy(); ys=[0,640,1280,1920]; xs=[0,360,720,1080]; order=[4,1,3,5,7,0,8,2,6]; app=lin(k,0,3)
    grid=u8(f32(a)*.35+np.float32((190,92,20))*.75)
    for i in range(9):
        r,c=divmod(i,3); y0,y1,x0,x1=ys[r],ys[r+1],xs[c],xs[c+1]; j=order.index(i); t0=3+j*.75; op=lin(k,t0+2.2,t0+7); sel=k>=t0
        t=u8(f32(a[y0:y1,x0:x1])*(1-app)+f32(grid[y0:y1,x0:x1])*app)
        if sel: t=u8(f32(t)*.25+np.float32((235,240,244))*.75) if k<t0+1.5 else u8(f32(a[y0:y1,x0:x1])*.3+np.float32((120,128,130))*.7); cv2.line(t,(20,20),(339,619),(240,240,240),3,16); cv2.line(t,(339,20),(20,619),(240,240,240),3,16)
        cv2.rectangle(t,(4,4),(355,635),(255,238,190),5)
        if op<=0: o[y0:y1,x0:x1]=t
        else:
            if b is None: b=bf()
            o[y0:y1,x0:x1]=b[y0:y1,x0:x1]
            if op<1:   # tile swings away in perspective
                an=op*1.45; h=640; w=360; e=math.cos(an); dp=1+.35*math.sin(an); L=c!=2
                S=np.float32([[0,0],[w,0],[w,h],[0,h]]); D=np.float32([[0,0],[w*e,-h*(dp-1)/2],[w*e,h+h*(dp-1)/2],[0,h]]) if L else np.float32([[w-w*e,-h*(dp-1)/2],[w,0],[w,h],[w-w*e,h+h*(dp-1)/2]])
                Mx=cv2.getPerspectiveTransform(S,D+np.float32([x0,y0])); lay=cv2.warpPerspective(t,Mx,(W,H)); mk=cv2.warpPerspective(np.full((h,w),255,'u1'),Mx,(W,H)); o=over(o,u8(f32(lay)*(1-.5*op)),mk)
    return o
# =============== S2 text tracked into the world (225-324)
@functools.lru_cache(1)
def TR():
    from trktest import track
    p='trk.npz'
    if not os.path.exists(p):
        A,_=track('trkB',24,16,35,[(560,170),(1750,170),(1750,900),(560,900)]); B,_=track('trkB',58,46,76,[(900,300),(1900,300),(2100,1440),(500,1440)])
        def smooth(D):
            ks=sorted(D); X=np.array([D[k].ravel() for k in ks]); Y=X.copy()
            for i in range(len(ks)): a,b=max(0,i-1),min(len(ks),i+2); Y[i]=X[a:b].mean(0)
            return {k:Y[i].reshape(3,3) for i,k in enumerate(ks)}
        A,B=smooth(A),smooth(B); np.savez(p,**{f'A{k}':v for k,v in A.items()},**{f'B{k}':v for k,v in B.items()})
    d=np.load(p); return {k[0]+k[1:]:d[k] for k in d.files}
def Hat(L,p):
    T=TR(); ks=sorted(int(k[1:]) for k in T if k[0]==L); p=clamp(p,ks[0],ks[-1]); a=int(p); b=min(a+1,ks[-1]); return lerp(T[f'{L}{a}'],T[f'{L}{b}'],p-a)
def paint(im,masks,quad,Hm,C,hold,sz,col=GOLD):
    """text painted on a tracked surface: keeps the surface's light and texture, player stays in front"""
    w,h=sz; Q=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),np.float32(quad)); X=np.vstack([C,[0,0,1]])@Hm@Q
    lum=f32(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)); base=cv2.GaussianBlur(lum,(0,0),60); tex=np.clip(lum/(base+20),.70,1.35)
    for m,a,cl in masks:
        l=f32(cv2.warpPerspective(m,X,(W,H),flags=cv2.INTER_AREA))/255*a*(1-f32(hold)/255)
        im=shadow(im,u8(l*255),0,5,14,.45) if hold is not None else im; im=u8(f32(im)*(1-l[...,None])+np.float32(cl)*(tex*.95)[...,None]*l[...,None])
    return im
def canvas(lines,w,h,font='Anton',gap=.05):
    out=[]; hh=h/len(lines)
    for i,t in enumerate(lines):
        c=np.zeros((h,w),'u1'); m=word(t,font,500); m=cv2.resize(m,(w,int(hh*(1-gap))),interpolation=cv2.INTER_AREA); c[int(i*hh):int(i*hh)+m.shape[0]]=m; out.append(c)
    return out
def wipeL(m,t):
    if t>=1: return m
    o=m.copy(); o[:,int(m.shape[1]*t):]=0; return o
def s2(g):
    if g<262:
        p=interp(g,[(225,15.5),(240,24),(262,33.5)]); im,m=src('trkB',p,True); q=lin(g,225,262); hit=lin(g,250,256)
        C=cam(1130,lerp(700,730,q),lerp(1.24,1.12,eo(q)),rot=lerp(2,-.5,eo(q))); o=grade(warp(im,C)); mm=warp(m,C,border=0)
        c=canvas(['TEXT'],1200,760); o=paint(o,[(wipeL(c[0],eo(lin(g,232,246))),1,WHITE)],[(845,225),(1425,225),(1425,630),(845,630)],Hat('A',max(p,16)),C,mm,(1200,760))
        o=bloom(o,200,.4); return finish(o,g)
    p=interp(g,[(262,46.5),(300,62),(325,71)]); im,m=src('trkB',p,True); q=lin(g,262,325)
    C=cam(lerp(1165,1125,eio(q)),lerp(640,708,q),lerp(1.30,1.12,eo(q)),rot=lerp(-3,1,eo(q))); o=grade(warp(im,C)); mm=warp(m,C,border=0)
    c=canvas(['INSIDE','THE','GAME'],1200,1650); L=[(wipeL(c[2],eo(lin(g,264,274))),1,GOLD),(wipeL(c[1],eo(lin(g,275,285))),1,WHITE),(wipeL(c[0],eo(lin(g,287,297))),1,GOLD)]
    # read order runs up the stairs: INSIDE at the bottom step
    c=canvas(['GAME','THE','INSIDE'],1200,1650); L=[(wipeL(c[2],eo(lin(g,264,272))),1,GOLD),(wipeL(c[1],eo(lin(g,275,283))),1,WHITE),(wipeL(c[0],eo(lin(g,287,295))),1,GOLD)]
    c=canvas(['INSIDE','THE','GAME'],1200,1650); L=[(wipeL(c[0],eo(lin(g,264,272))),1,GOLD),(wipeL(c[1],eo(lin(g,275,283))),1,PINK),(wipeL(c[2],eo(lin(g,287,295))),1,GOLD)]
    o=paint(o,L,[(965,190),(1415,190),(1540,720),(840,720)],Hat('B',p),C,mm,(1200,1650)); 
    if g<267: o=zoomblur(o,.12*(1-lin(g,262,267)))
    return finish(flash(bloom(o,200,.45),.35*(1-lin(g,262,266))),g)
# =============== S3 eight cuts, four transitions (325-424)
S3=[('m1',4,'WHIP'),('m2',5,'WHIP'),('m3',3,'SPIN'),('m4',4,'SPIN'),('m5',4,'ZOOM'),('m6',6,'ZOOM'),('m7',4,'SLICE'),('m8',5,'SLICE')]
CUT=[325,337,350,362,375,387,400,412,425]
def base3(i,g,z=1.12):
    n,f0,_=S3[i]; k=g-CUT[i]; im=raw(n,f0+max(0,k)*1.35 if k>0 else f0); return im
def s3(g):
    i=max(j for j in range(8) if CUT[j]<=g); k=g-CUT[i]; L=CUT[i+1]-CUT[i]; n,f0,t=S3[i]; im=raw(n,int(f0+k*1.4)); cx=1120
    into=1-eo(k/7.,3); out=ei(lin(k,L-4,L),2); kind=t; first=i%2==0; z=1.12+.10*into
    sgn=1 if first else -1
    def C(u):   # u = sub-frame time
        a=1-eo((k+u)/7.,3); b=ei(clamp((k+u-(L-4))/4),2)
        if kind=='WHIP': return cam(cx,722,1.12,dx=sgn*(a*1500-b*1300))
        if kind=='SPIN': return cam(cx,722,1.12*(1+.5*(a+b)),rot=sgn*(a*95-b*85))
        if kind=='ZOOM': return cam(cx,722,1.12*(1+(a*1.3 if not first else -a*.0)+b*2.4) if first else 1.12*(.45+.55*(1-a)+b*1.6))
        return cam(cx,722,1.12+.12*a)
    amt=abs(into)+out; o=mblur(im,[C(u) for u in np.linspace(-.5,.5,28)] if amt>.02 else [C(0)]); o=grade(o,1.28)
    w=fit(t,860); s=1+.06*into; lay=None
    if kind=='SLICE':
        off=np.zeros((H,),np.float32); r=np.random.default_rng(i); 
        bands=np.linspace(0,H,10).astype(int); oo=o.copy(); lay=place(w,W/2,900,sy=1.35); ll=lay.copy()
        for j in range(9):
            d=int((1 if j%2 else -1)*(into*1100-out*900)); y0,y1=bands[j],bands[j+1]; oo[y0:y1]=np.roll(o[y0:y1],d,1); ll[y0:y1]=np.roll(lay[y0:y1],-d,1) if first else np.roll(lay[y0:y1],d,1)
        o,lay=oo,ll
    else:
        acc=np.zeros((H,W),np.float32)
        for u in np.linspace(-.5,.5,16):
            a=1-eo((k+u)/7.,3) if first else 0; b=ei(clamp((k+u-(L-4))/4),2) if not first else 0
            if kind=='WHIP': l=place(w,W/2-a*1100+b*1200,900,sy=1.35)
            elif kind=='SPIN': l=place(w,W/2,900,s=1+a*.6+b*.8,rot=-(a*150)+b*150,sy=1.35)
            else: l=place(w,W/2,900,s=max(.05,1-a*.9)+b*4,sy=1.35)
            acc+=l
        lay=(acc/16).astype('u1')
    col=WHITE if first else GOLD
    o=shadow(o,lay,0,16,26,.45); o=ink(o,lay,col)
    o=chroma(o,10*into+8*out); o=bloom(o,200,.4); return finish(flash(o,.28*(1-lin(k,0,4)) if first else 0),g)
# =============== S4 echo (425-524)
_noise=None
def fbm():
    global _noise
    if _noise is None:
        r=np.random.default_rng(3); n=np.zeros((H,W),np.float32)
        for s,a in((5,1.),(11,.45),(26,.16),(70,.05)): n+=cv2.resize(r.random((s*16//9+2,s)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)*a
        n=(n-n.min())/(n.max()-n.min()); srt=np.argsort(np.argsort(n[::8,::8].ravel())); _noise=n
    return _noise
def burn(a,b,t):
    """film burn: b appears where the fire has eaten a"""
    n=fbm()*.75+.25*(_yy/H); lo,hi=n.min(),n.max(); th=lerp(lo-.12,hi+.02,t); m=np.clip((th-n)/.012,0,1)[...,None]; e=np.exp(-((n-th)/.030)**2)*(n>th-.01); c=np.exp(-((n-th-.03)/.05)**2)*(n>th)
    o=f32(a)*(1-.85*c[...,None])*(1-m)+f32(b)*m; o+=e[...,None]*np.float32((40,150,255))*1.5; return u8(o)
def s4(g):
    p=interp(g,[(425,19),(525,45)]); im,m=src('echo',p,True); q=lin(g,425,525); C=cam(lerp(1130,1090,q),lerp(790,770,q),lerp(1.16,1.34,q),rot=lerp(-2,2,q)); col=grade(warp(im,C),1.3); mm=warp(m,C,border=0)
    gr=cv2.cvtColor(col,cv2.COLOR_BGR2GRAY); g3=f32(gr)[...,None]/255; o=u8(np.float32((58,24,14))*(1-g3)*.8+np.float32((190,120,96))*g3**1.5)
    w=fit('ECHO',1000); hh=int(w.shape[0]*1.0); 
    for r in range(-1,6):
        y=r*430-((g-425)*2.2)%430+230; mid=abs(y-690)<215; a=eo(lin(g,428+abs(r-2)*4,440+abs(r-2)*4)); lay=place(w if mid else fit('ECHO',1000,stroke=0),W/2,y,sy=.86)
        if mid: o=ink(o,lay,(240,235,250),a*.95)
        else:
            ed=cv2.subtract(cv2.dilate(lay,np.ones((5,5))),lay); o=ink(o,ed,PINK,a*.8)
    # past and future copies of the player fan out left and right
    fan=back(lin(g,434,452),1.2)*(1-ei(lin(g,512,525),2)); hue=[(255,120,120),(255,90,190),(230,90,255),(150,120,255)]
    for j in range(4,0,-1):
        for sg in (-1,1):
            pj=clamp(p+sg*j*4.5,1,46); ij,mj=raw('echo',int(round(pj))),mraw('echo',int(round(pj))); Cj=C.copy(); Cj[0,2]+=sg*j*118*fan; Cj[1,2]+=-j*10*fan; s=1-.05*j*fan; Cj[:,:2]*=s; Cj[0,2]+=(1-s)*W/2; Cj[1,2]+=(1-s)*H/2
            fj=warp(ij,Cj); ml=warp(mj,Cj,border=0); lum=f32(cv2.cvtColor(fj,cv2.COLOR_BGR2GRAY))[...,None]/255; tint=u8(np.float32(hue[j-1])*(.35+lum*1.0)); o=over(o,tint,ml,(.72-.12*j)*min(1,fan))
    st=outline(mm,5); gl=cv2.GaussianBlur(cv2.resize(outline(mm,14),(W//4,H//4)),(0,0),9); o=u8(f32(o)+f32(cv2.resize(gl,(W,H)))[...,None]/255*np.float32((230,90,255))*.8); o=ink(o,st,(255,235,255)); o=over(o,col,mm)
    o=finish(bloom(o,200,.5),g,6)
    return burn(s3(424) if g<439 else o,o,eio(lin(g,424,439))) if g<439 else o
# =============== S5 glitch (525-599): datamosh -> pixel sort (runs in order, keeps state)
class Mosh: st=None
def psort(im,lo,axis_mask):
    o=im.copy(); L=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    for x in np.where(axis_mask)[0]:
        c=o[:,x]; l=L[:,x]; ok=l>lo; i=0; idx=np.flatnonzero(np.diff(np.r_[0,ok.astype('i1'),0])); 
        for a,b in zip(idx[::2],idx[1::2]):
            if b-a>24: c[a:b]=c[a:b][np.argsort(-l[a:b])]
    return o
def slices(im,g,n,amt):
    r=np.random.default_rng(g//2+50); o=im.copy()
    for _ in range(n): y=r.integers(0,H-20); h=r.integers(8,150); d=int(r.normal(0,amt)); o[y:y+h]=np.roll(o[y:y+h],d,1)
    return o
def s5(g):
    k=g-525; C=cam(1130,722,1.14)
    if k<16: im=grade(view(raw('gl1',8+k*2),z=1.14),1.35); Mosh.st=f32(im); base=im
    else:
        fa=int(4+(k-16)*1.1); A=grade(view(raw('gl2',fa),z=1.14),1.35); B=grade(view(raw('gl2',fa+1),z=1.14),1.35)
        ga=cv2.resize(cv2.cvtColor(A,cv2.COLOR_BGR2GRAY),(W//4,H//4)); gb=cv2.resize(cv2.cvtColor(B,cv2.COLOR_BGR2GRAY),(W//4,H//4)); F=cv2.DISOpticalFlow_create(1).calc(gb,ga,None); bl=cv2.resize(cv2.resize(F,(W//32,H//32),interpolation=cv2.INTER_AREA),(W,H),interpolation=cv2.INTER_NEAREST)*4*1.5
        st=cv2.remap(Mosh.st,_xx+bl[...,0],_yy+bl[...,1],1,borderMode=2)
        r=np.random.default_rng(k); pr=.004+.20*lin(k,34,52); mk=cv2.resize((r.random((H//32,W//32))<pr).astype('u1'),(W,H),interpolation=cv2.INTER_NEAREST)[...,None]; st=st*(1-mk)+f32(B)*mk; Mosh.st=st; base=u8(st)
        if k>=50: base=B; t=lin(k,50,75); base=psort(base,int(lerp(70,175,t)),(np.sin(np.arange(W)*.013+k*.3)>lerp(-.6,.7,t)))
    e=[1,.8,.5,.3,.15,.05]; pulse=max([e[k-b] if 0<=k-b<6 else 0 for b in(0,16,25,37,50,62)]); o=chroma(base,4+26*pulse,.2); o=slices(o,k,int(2+12*pulse),20+160*pulse)
    w=fit('GLITCH',960); lay=place(w,W/2,830,sy=1.5,shx=.0); l3=slices(np.dstack([lay]*3),k+9,int(3+14*pulse),14+130*pulse); dx=int(6+26*pulse)
    o=u8(f32(o)*(1-.35*cv2.GaussianBlur(cv2.resize(lay,(W//4,H//4)),(0,0),9).max()/255*0-.0)); a=f32(l3[...,0])/255; sh=shadow(o,l3[...,0],0,10,30,.45); o=f32(sh)
    for ch,d in((2,dx),(1,0),(0,-dx)): al=np.roll(a,d,1); o[...,ch]=o[...,ch]*(1-al)+250*al
    o=u8(o); o[::4]=u8(f32(o[::4])*.8); return finish(o,g,9)

# =============== S6 3D tower of screens (600-699)
F3=1130.
LIST=[('trkB',48),('m2',1),('gl1',20),('m8',1),('k3',1),('gl2',66),('m1',1),('hero',20),('m5',1),('m7',1),('k1',23),('echo',4),('trkB',14),('m4',1),('m6',1),('k2',1)]
RAD,SW,SH=3.1,2.9,2.9*9/16
def scr(i): return math.radians(i*62.),(i-7)*.80
def campos(u):
    """u 0..1: out of the first screen, one turn around the tower, into the last one"""
    a0,y0=scr(5); a1,y1=scr(10); n0=F3*SH/H/1.14; ln=math.log(n0); lf=math.log(6.0); d=math.exp(lerp(ln,lf,eio(lin(u,0,.36)))) if u<.62 else math.exp(lerp(lf,ln,eio(lin(u,.60,1))))
    v=lerp(u,eio(u),.75); a=lerp(a0,a1,v); y=lerp(y0,y1,v)+2.3*eio(lin(u,.08,.34))*(1-eio(lin(u,.62,.92))); side=-(150/2560*SW)*(1-lin(u,0,.35)+lin(u,.7,1)); return RAD+d,a,y,side
def proj(P,cp):
    r,a,y,side=cp; c,s=math.cos(a),math.sin(a); X=P[:,0]*c-P[:,2]*s-side; Z=P[:,0]*s+P[:,2]*c; d=r-Z; return np.stack([W/2+F3*X/np.maximum(d,.02),H/2+F3*(P[:,1]-y)/np.maximum(d,.02)],1).astype(np.float32),d
@functools.lru_cache(80)
def small(n,f): return cv2.resize(raw(n,f),(1280,720),interpolation=cv2.INTER_AREA)
@functools.lru_cache(1)
def g3():
    return word('3D','Anton',520)
def quadroi(o,img,sz,q,fade=1.,mask=None,col=None):
    x0,y0=np.floor(q.min(0)).astype(int)-2; x1,y1=np.ceil(q.max(0)).astype(int)+2; x0,y0=max(0,x0),max(0,y0); x1,y1=min(W,x1),min(H,y1)
    if x1-x0<2 or y1-y0<2: return
    w,h=sz; X=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),np.float32(q-[x0,y0])); r=o[y0:y1,x0:x1]
    if mask is None:
        lay=cv2.warpPerspective(img,X,(x1-x0,y1-y0),borderMode=cv2.BORDER_REPLICATE); mk=np.zeros((y1-y0,x1-x0),'u1'); cv2.fillConvexPoly(mk,np.int32((q-[x0,y0])*16),255,cv2.LINE_AA,4); al=(f32(mk)*(fade/255))[...,None]; r[:]=u8(f32(r)*(1-al)+f32(lay)*al)
    else:
        al=(f32(cv2.warpPerspective(mask,X,(x1-x0,y1-y0)))/255)[...,None]; r[:]=u8(f32(r)*(1-al)+np.float32(col)*al)
@functools.lru_cache(120)
def gsmall(n,f): return grade(small(n,f))
def tower(g,u):
    k=g-600; cp=campos(u); base=np.zeros((H,W,3),np.float32); base[:]=np.float32((34,18,10)); 
    # light column + horizontal light rings for depth
    base+=np.exp(-((_xx-W/2)/330)**2)[...,None]*np.float32((70,34,40))*(.7+.3*math.exp(-(k%25)/6.))
    o=u8(base); items=[]
    for i,(n,f0) in enumerate(LIST):
        a,y=scr(i); c,s=math.cos(a),math.sin(a); ctr=np.array([RAD*s,y,RAD*c]); t=np.array([c,0,-s])*SW/2; v=np.array([0,SH/2,0]); P=np.stack([ctr-t-v,ctr+t-v,ctr+t+v,ctr-t+v]); q,d=proj(P,cp)
        if d.min()<.12 : 
            if d.max()<.12: continue
            if d.min()<.05: continue
        items.append((d.mean(),i,q,d))
    Dax=cp[0]
    def text(o):
        m=g3(); h,w=m.shape; tw=4.0; th=tw*h/w; ta=cp[1]+math.radians(38)*math.sin(k*.075-1.9); c,s=math.cos(ta),math.sin(ta); al=lin(u,.10,.24)*(1-lin(u,.74,.84))
        if al<=0: return o
        for j in range(22):
            e=(j/21-.5)*.62; ctr=np.array([e*s,cp[2],e*c]); t=np.array([c,0,-s])*tw/2*al; v=np.array([0,th/2*al,0]); P=np.stack([ctr-t-v,ctr+t-v,ctr+t+v,ctr-t+v]); q,_=proj(P,cp); quadroi(o,None,(w,h),q,1.,m,GOLD if j==21 else tuple(np.float32((10,60,120))*(.5+.9*j/21)))
        return o
    done=False
    for dm,i,q,d in sorted(items,key=lambda x:-x[0]):
        if dm<Dax and not done: o=text(o); done=True
        n,f0=LIST[i]; N=len(os.listdir(f'src/{n}')); fr=gsmall(n,int(clamp(f0+(k*.5 if i!=5 else 0) if i!=10 else f0,1,N))); back_=dm>Dax
        if back_: fr=u8(f32(fr[:,::-1])*clamp(1.25-dm/14,.18,.6)*np.float32((1.15,.8,.75)))
        elif i not in(5,10) and dm<Dax-RAD*.80 and .2<u<.75: pass
        fade=1.
        if not back_ and i not in(5,10): fade=1-.0*lin(u,.1,.2)
        quadroi(o,fr,(1280,720),q,fade)
        if 0.05<u<.93: cv2.polylines(o,[np.int32(q*16)],True,(255,240,230) if not back_ else (120,70,60),max(1,int(9/dm)+1),cv2.LINE_AA,4)
    if not done: o=text(o)
    return o
def s6(g):
    u=lin(g,600,699); acc=np.zeros((H,W,3),np.float32); us=[u+e for e in np.linspace(-.0032,.0032,7)] if 0<u<1 else [u]
    for v in us: acc+=tower(g,clamp(v))
    o=u8(acc/len(us)); return finish(bloom(o,215,.5),g,5)
# =============== S7 four eliminations on four beats (700-799)
KL=[('k1',26,(1290,690),1130),('k2',25,(1240,830),1120),('k3',20,(1290,560),1080),('k4',15,(760,640),930)]
@functools.lru_cache(8)
def shards(j,ix,iy):
    r=np.random.default_rng(40+j); an=r.uniform(0,6.28,70); rr=60+1500*r.random(70)**1.6; pts=[(ix+a*math.cos(t),iy+a*math.sin(t)) for a,t in zip(rr,an)]; pts+=[(x,y) for x in range(0,W+1,216) for y in (0,H-1)]+[(x,y) for y in range(0,H,240) for x in(0,W-1)]
    sd=cv2.Subdiv2D((-10,-10,W+20,H+20)); [sd.insert((float(clamp(x,0,W-1)),float(clamp(y,0,H-1)))) for x,y in pts]; T=[t.reshape(3,2) for t in sd.getTriangleList() if (t>-5).all() and (t[::2]<W+5).all() and (t[1::2]<H+5).all()]
    return [(t,r.uniform(-1,1,6)) for t in T]
def shatter(img,b,t,j,ix,iy):
    """img breaks into triangles that tumble away over b"""
    o=b; 
    if t<=0: return img
    T=sorted(shards(j,ix,iy),key=lambda s:np.hypot(*(s[0].mean(0)-(ix,iy))))
    for tri,r in T[::-1]:
        c=tri.mean(0); d=np.hypot(*(c-(ix,iy))); tt=max(0,t-d/5200); 
        v=(c-(ix,iy))/(d+60); mv=v*(420+500*abs(r[0]))*tt*2.0+np.array([r[1]*120*tt,1500*tt*tt]); sc=1+(.9*abs(r[2]))*tt*1.6; ro=r[3]*4.2*tt; fx_,fy_=math.cos(r[4]*6.5*tt),math.cos(r[5]*5*tt); A=np.array([[math.cos(ro),-math.sin(ro)],[math.sin(ro),math.cos(ro)]])@np.diag([fx_*sc,fy_*sc]); D=(tri-c)@A.T+c+mv
        x0,y0=np.floor(D.min(0)).astype(int)-3; x1,y1=np.ceil(D.max(0)).astype(int)+3; x0,y0=max(0,x0),max(0,y0); x1,y1=min(W,x1),min(H,y1)
        if x1-x0<3 or y1-y0<3 or abs(np.linalg.det(A))<.02: continue
        M=np.float32(np.hstack([A,(c+mv-A@c-np.array([x0,y0]))[:,None]])); p=cv2.warpAffine(img,M,(x1-x0,y1-y0),borderMode=2); mk=np.zeros((y1-y0,x1-x0),'u1'); Q=np.int32((D-[x0,y0])*16); cv2.fillConvexPoly(mk,Q,255,cv2.LINE_AA,4); li=.72+.5*(fx_*.5+.5)*abs(fy_); a=(f32(mk)/255*(1-lin(tt,.36,.5)))[...,None]; reg=o[y0:y1,x0:x1]; reg[:]=u8(f32(reg)*(1-a)+f32(p)*li*a); 
        ln=np.zeros_like(mk); cv2.polylines(ln,[Q],True,255,2,cv2.LINE_AA,4); reg[:]=u8(f32(reg)+f32(ln)[...,None]*a*.38)
    return o
def kill(j,g):
    k=g-700-25*j; n,sh,(tx,ty),cx=KL[j]; p=interp(k,[(0,sh-3),(4,sh+1),(25,sh+(5 if j==1 else 10))] if j<3 else [(0,sh-3),(4,sh+1),(25,sh+26)]); im,m=src(n,p,True); d=shake(k,1,30,seed=j); q=k/25
    C=cam(cx,722,1.12+.16*(1-eo(lin(k,0,8)))+.07*q,rot=(-1)**j*(2.4-3*q)+d[2],dx=d[0],dy=d[1]); c=grade(warp(im,C),1.3); mm=warp(m,C,border=0); T=C@np.array([tx,ty,1.])
    o=u8(f32(c)*(1-.28*lin(k,0,4))); w=word(str(j+1),'Anton',900); lay=place(w,W*(.5),760,s=lerp(2.2,1,eo(lin(k,0,6)))*1.12,rot=(-1)**j*-4,sy=1.25)
    colr=[WHITE,GOLD,PINK,GOLD][j]; o=ink(o,lay,colr,.93); 
    al=np.maximum(mm,0); hot=f32(c); hh=((hot[...,2]>235)&(hot[...,1]>190)&(hot[...,0]<215)).astype('u1')*255; o=shadow(o,al,10,20,30,.5); o=over(o,c,al); o=over(o,c,cv2.GaussianBlur(hh,(0,0),3),.9)
    if 0<=k<18: o=shock(o,T[0],T[1],40+k*78,80,64*(1-k/18))
    # hit marker
    if k<14:
        s=back(lin(k,0,5),3); L=np.zeros((H,W),'u1')
        for a in(45,135,225,315): x,y=math.cos(math.radians(a)),math.sin(math.radians(a)); cv2.line(L,(int(T[0]+x*46*s),int(T[1]+y*46*s)),(int(T[0]+x*112*s),int(T[1]+y*112*s)),255,13,cv2.LINE_AA)
        o=shadow(o,L,0,5,10,.6); o=ink(o,L,WHITE,1-lin(k,8,14))
    # sparks
    r=np.random.default_rng(90+j); L=np.zeros((H,W),'u1')
    for _ in range(90):
        a=r.uniform(0,6.28); v=r.uniform(12,62); dist=v*(1-.90**k)/.10; l=v*.9*.90**k; x=T[0]+math.cos(a)*dist; y=T[1]+math.sin(a)*dist+.35*k*k; cv2.line(L,(int(x),int(y)),(int(x-math.cos(a)*l),int(y-math.sin(a)*l-.5*k)),255,int(r.integers(2,7)),cv2.LINE_AA)
    o=ink(o,L,(150,225,255),(1-lin(k,10,24)),add=True)
    o=radial_ca(o,.03*(1-lin(k,0,10))); o=zoomblur(o,.12*(1-lin(k,0,4)),(float(T[0]),float(T[1]))); o=flash(o,[.85,.5,.2][k] if k<3 else 0); return bloom(o,210,.6),T
def s7(g):
    j=(g-700)//25; k=(g-700)%25; o,T=kill(j,g)
    if k<15:
        if j==0: prev=finish(tower(699,1.),699); ix,iy=T
        else: prev,pt=kill(j-1,700+25*j-1); ix,iy=pt
        o=shatter(prev,o.copy(),(k+1)/32.,j,float(clamp(ix,200,880)),float(clamp(iy,400,1400)))
    return finish(o,g,5)
# =============== S8 everything collapses into the mark (800-849), tape rewind to frame 0 (850-899)
@functools.lru_cache(1)
def polar(): 
    dx=_xx-W/2; dy=_yy-820; return np.sqrt(dx*dx+dy*dy),(np.degrees(np.arctan2(dy,dx))+90)%360
def s8(g):
    k=g-800; p=interp(k,[(0,42),(24,58),(50,66)]); im=src('k4',p); C=cam(930,722,1.2-.05*k/50); v=grade(warp(im,C),1.3); v=radial_ca(v,.03*(1-lin(k,0,8)))
    if k==0: v=255-v
    v=shock(v,W/2,820,k*70,110,70*(1-lin(k,0,22))) if k<22 else v
    R,A=polar(); t=eio(lin(k,3,22)); t=ei(t,.75); ro=lerp(2300,236,t); th=lerp(2300,69.4,t); gap=lerp(0,7,lin(k,8,20)); spin=lerp(-150,0,eo(lin(k,3,26))); bg=np.zeros((H,W,3),np.float32); bg[:]=np.float32((36,20,12)); bg+=np.exp(-(R/520)**2)[...,None]*np.float32((46,30,30)); o=bg; gold=lin(k,18,28)
    ang=(A-spin)%360; pop=1+.10*math.exp(-max(0,k-25)/5.)*(k>=25)
    ro*=pop; th*=pop
    for i in range(5):
        a0=i*72+gap/2; a1=(i+1)*72-gap/2; px=np.maximum(R,1)*math.pi/180; m=np.clip((ang-a0)*px+.5,0,1)*np.clip((a1-ang)*px+.5,0,1)*np.clip(ro-R+.5,0,1)*np.clip(R-(ro-th)+.5,0,1); y=(_yy-(820-ro))/(2*max(ro,1)); full=np.float32((255-20*0,0,0))
        cg=np.stack([lerp(123,26,y),lerp(223,165,y),lerp(255,232,y)],-1) if i<3 else np.full((H,W,3),(92,76,70),np.float32); s=f32(v)*(1-gold)+cg*gold; o=o*(1-m[...,None])+s*m[...,None]
    dr=43*back(lin(k,20,27),2.5); m=np.clip(dr-R+.5,0,1)[...,None]; o=o*(1-m)+np.float32((64,196,255))*m; o=u8(o)
    if k>=23:
        w=word('Repline','Barlow',190); a=eo(lin(k,23,31)); l=place(w,W/2,1225+46*(1-a)); o=ink(o,l,WHITE,a); w=word('repline.pages.dev','Mono',44); a=eo(lin(k,28,36)); o=ink(o,place(w,W/2,1370+30*(1-a)),(181,169,168),a)
        # light sweep over the gold
        x=lerp(-500,1600,lin(k,26,42)); sw=np.exp(-((_xx+_yy*.35-x-300)/60)**2)[...,None]*110; msk=(np.abs(f32(o)-bg).max(2)>70)[...,None]; o=u8(f32(o)+sw*msk)
    return finish(bloom(o,215,.7),g,4)
def rewpos(g):
    u=(g-849)/50.; return int(round(849*(1-eio(u)**.92))) if g<899 else 1
def s9(g):
    f=rewpos(g); im=cv2.imread(f'fr/{f:04d}.png'); r=np.random.default_rng(g); u=lin(g,850,899); a=(1-ei(u,5))*min(1,(g-849)/3)
    v=max(0,rewpos(g-1)-f)
    if v>6: im=u8((f32(im)+f32(cv2.imread(f'fr/{min(849,f+v//3):04d}.png'))+f32(cv2.imread(f'fr/{min(849,f+2*v//3):04d}.png')))/3)
    x=f32(im); gr=x.mean(2,keepdims=True); x=gr+(x-gr)*(1-.35*a); x[...,2]=np.roll(x[...,2],int(12*a),1); x[...,0]=np.roll(x[...,0],-int(8*a),1)
    off=(np.sin(np.arange(H)*.021+g)*4+r.normal(0,1.5,H))*a
    for c in range(3):
        y=int((g*(97+0)+c*640)%(H+200)-100); 
        for q in range(max(0,y),min(H,y+90)): off[q]+=130*math.sin((q-y)/90*3.14)*a*(1 if c%2 else -1)
    x=cv2.remap(x,(_xx+off[:,None]).astype(np.float32),_yy,1,borderMode=2)
    for c in range(3):
        y=int((g*97+c*640)%(H+200)-100); y0,y1=max(0,y),min(H,y+90)
        if y1>y0: n=(r.random((y1-y0,W))>.80).astype(np.float32); n=cv2.blur(n,(17,1)); x[y0:y1]+=n[...,None]*230*a
    x*=1-.22*a*(np.arange(H)%4<2)[:,None,None]; o=u8(x)
    if a>.25:
        L=np.zeros((H,W),'u1')
        for sx in(0,74): cv2.fillPoly(L,[np.int32([[150+sx,165],[82+sx,210],[150+sx,255]])],255,cv2.LINE_AA)
        o=ink(o,L,WHITE,min(1,a)*(1 if (g//5)%4 else .35)); o=ink(o,place(word('REW','Mono',84),330,210),WHITE,min(1,a)); o=ink(o,place(word(f'00:{f//60:02d}:{f%60:02d}','Mono',84),W-270,210),WHITE,min(1,a))
    return finish(o,g,8*a,False)
MAP=[(0,100,s0),(100,225,s1),(225,325,s2),(325,425,s3),(425,525,s4),(525,600,s5),(600,700,s6),(700,800,s7),(800,850,s8),(850,900,s9)]
