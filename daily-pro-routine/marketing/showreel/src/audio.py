import numpy as np,wave,math
from scipy.signal import butter,sosfilt,fftconvolve,resample
SR=48000; FR=800; N=900*FR; r=np.random.default_rng(1)
T=lambda d: np.arange(int(d*SR))/SR
def flt(x,k,f,o=2): return sosfilt(butter(o,np.array(f)/(SR/2),k,output='sos'),x,axis=0)
def env(n,a,d): t=np.arange(n)/SR; return np.minimum(1,t/max(a,1e-4))*np.exp(-t/d)
def st(x,p=0.): return np.stack([x*math.cos((p+1)*math.pi/4),x*math.sin((p+1)*math.pi/4)],1)*1.414 if x.ndim==1 else x
class Bus:
    def __init__(s): s.b=np.zeros((N+SR*4,2))
    def add(s,x,g,v=1.,p=0.):
        x=st(x,p)*v; i=int(round(g*FR)); 
        if i<0: x=x[-i:]; i=0
        n=min(len(x),len(s.b)-i); s.b[i:i+n]+=x[:n]
music,drum,sub,sfx,wet=Bus(),Bus(),Bus(),Bus(),Bus()
def rev(d=1.6,lp=6000): n=int(d*SR); x=r.normal(0,1,(n,2))*np.exp(-np.arange(n)/SR/(d/5))[:,None]; return flt(flt(x,'low',lp),'high',250)/18
RV=rev()
# ---- drums
def kick(d=.42): t=T(d); f=47+190*np.exp(-t/.028); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.16); x+=flt(r.normal(0,1,len(t)),'high',2500)*np.exp(-t/.004)*.5; return np.tanh(x*2.4)*.8
def clap(): t=T(.4); e=sum(np.where(t>o,np.exp(-(t-o)/.011),0) for o in(0,.010,.021))*.6+np.where(t>.03,np.exp(-(t-.03)/.085),0); return flt(flt(r.normal(0,1,len(t)),'band',[900,7500]),'high',700)*e*1.0+np.sin(2*np.pi*195*t)*np.exp(-t/.05)*.45
def hat(d=.035): t=T(.12 if d<.06 else .4); return flt(r.normal(0,1,len(t)),'high',8000)*np.exp(-t/d)*.6
def b808(f,d,gl=None):
    t=T(d); ff=np.full(len(t),f); 
    if gl: ff=f*(gl/f)**np.clip((t-d*.55)/(d*.3),0,1)
    ff=ff*(1+.8*np.exp(-t/.02)); x=np.sin(2*np.pi*np.cumsum(ff)/SR); x=np.tanh(x*2.6)*.75+.25*np.tanh(8*x)*np.exp(-t/.3); return x*np.minimum(1,(d-t)/.02).clip(0,1)*np.exp(-t/(d*1.2))
def bell(f,d=.34):
    t=T(d); sq=lambda h:np.sign(np.sin(2*np.pi*f*h*t)); x=(sq(1)+sq(1.4815)*.8)*.5; x=flt(x,'band',[f*.9,min(9000,f*7)]); return np.tanh(x*2.2)*(np.exp(-t/.05)*.6+np.exp(-t/.16)*.5)
def saw(f,d): t=T(d); return sum(((f*k*t+r.random())%1*2-1) for k in(.994,1.,1.007,1.997))/4
Fs=46.249; semi=lambda n:Fs*2**(n/12)
root={1:0,2:0,3:-4,4:-2,5:0,6:3,7:0,8:0}
mel=[(0,0),(1.5,3),(2.5,7),(3,6),(4,3),(5.5,0),(6.5,-2),(7,3)]          # half-beat grid
def bar(b,full=True):
    g0=b*100; rt=root[b]
    for k in ((0,37.5,75) if full else (0,)): drum.add(kick(),g0+k,1.)
    drum.add(clap(),g0+50,.75); wet.add(clap(),g0+50,.25)
    sub.add(b808(semi(rt),.60),g0,.85); sub.add(b808(semi(rt),.38),g0+37.5,.75); sub.add(b808(semi(rt+(0 if b%2 else 5)),.6,semi(rt+7)),g0+62.5,.8)
    if full:
        for i in range(16):
            if i in(7,): [drum.add(hat(.018),g0+i*6.25+j*2.083,.24+.05*j,.3) for j in range(3)]; continue
            if i%2==0 or i in(11,13,14,15): drum.add(hat(.03 if i%4 else .05),g0+i*6.25,.36 if i%4==0 else .24,.25*(-1)**i)
        drum.add(hat(.16),g0+25,.22,-.3); drum.add(hat(.16),g0+75,.22,.3)
    for p,n in mel: x=bell(semi(rt+n+36)); music.add(x,g0+p*12.5,.26,-.15); wet.add(x,g0+p*12.5,.10)
    c=sum(saw(semi(rt+n+12),1.72) for n in(0,7,12,15))/4; c=flt(c,'low',1400); music.add(c*np.minimum(1,T(1.72)/.01),g0,.20)
for b in(1,2,3): bar(b)
# breakdown bar 4: space, choir, heartbeat kick
t=T(1.72)
for n,p in((0,-.6),(7,.6),(12,-.3),(15,.3),(19,0)):
    x=flt(saw(semi(n+24),1.72),'low',1100+500*0)*np.minimum(1,t/.12); music.add(x,425,.085,p); wet.add(x,425,.12,p)
drum.add(kick(),425,1); sub.add(b808(semi(0),1.5),425,.95); drum.add(clap(),475,.6); wet.add(clap(),475,.6)
for i,(p,n) in enumerate([(0,0),(3,7),(4,6),(6,3)]):
    for e in range(4): x=bell(semi(n+36),.4); music.add(x,425+p*12.5+e*9.4,.22*.5**e,(-1)**e*.7); wet.add(x,425+p*12.5+e*9.4,.12*.5**e)
bar(5); bar(6); bar(7)
# ---- mask the grid of bars to the scene plan (drop at 100, freeze 150-200)
def gate(bus,a,b,v,f=3):
    i,j=int(a*FR),int(b*FR); bus.b[i:j]*=v
for B in(drum,sub): gate(B,112,150,.0); gate(B,152,199,.0)
gate(music,112,199,.0)
for B in(drum,sub,music): gate(B,400,425,.0) if False else None
# ---- effects
def sweep(d,f0,f1,q=.5,curve=1.):
    n=int(d*SR); x=r.normal(0,1,n); o=np.zeros(n); B=512; z=None; ph=0
    X=np.zeros(n)
    fr=f0*(f1/f0)**((np.arange(n)/n)**curve); lo=0;ba=0;hi=0; g=2*np.sin(np.pi*np.minimum(fr,9000)/SR); out=np.empty(n)
    for i in range(n): lo+=g[i]*ba; hi=x[i]-lo-q*ba; ba+=g[i]*hi; out[i]=ba
    return out
def whoosh(d=.36,f0=300,f1=5200,v=1.): x=sweep(d,f0,f1,.45); n=len(x); e=np.sin(np.pi*np.linspace(0,1,n)**1.5)**2; return x*e*v*.9
def panned(x,a,b): p=np.linspace(a,b,len(x)); return np.stack([x*np.cos((p+1)*np.pi/4),x*np.sin((p+1)*np.pi/4)],1)*1.41
def boom(d=1.3,f=38,v=1.): t=T(d); x=np.sin(2*np.pi*np.cumsum(f+120*np.exp(-t/.05))/SR)*np.exp(-t/(d/3)); return np.tanh(x*2.5)*v
def crash(d=1.1): t=T(d); return flt(r.normal(0,1,len(t)),'high',1800)*np.exp(-t/(d/4.5))*.55
def hit(g,v=1.): sfx.add(boom(),g,.75*v); x=crash(); sfx.add(x,g,.42*v); wet.add(x,g,.4*v)
def riser(d,v=1.): t=T(d); x=sweep(d,200,7000,.35,1.4)*(t/d)**2.2*.9; s=np.sin(2*np.pi*np.cumsum(110*2**(3*(t/d)**1.5))/SR)*(t/d)**2*.35; tr=.6+.4*np.sign(np.sin(2*np.pi*np.cumsum(6+26*(t/d)**2)/SR)); return (x+s*tr)*v
def rvs(x): return x[::-1]
def click(f=2200,d=.03): t=T(d); return np.sin(2*np.pi*f*t)*np.exp(-t/.006)+flt(r.normal(0,1,len(t)),'high',3000)*np.exp(-t/.003)*.5
def glass(d=.8,n=46):
    o=np.zeros(int(d*SR)); 
    for _ in range(n): s=int(r.exponential(.10)*SR); f=r.uniform(2200,9500); L=int(r.uniform(.03,.22)*SR); 
    for _ in range(n):
        s=int(min(r.exponential(.11),d*.8)*SR); f=r.uniform(2200,9500); L=min(int(r.uniform(.04,.25)*SR),len(o)-s); t=np.arange(L)/SR; o[s:s+L]+=np.sin(2*np.pi*f*t+r.random()*6)*np.exp(-t/(L/SR/5))*r.uniform(.2,1)
    t=T(d); return o*.22+flt(r.normal(0,1,len(o)),'high',3500)*np.exp(-t/.05)*.6
def load(c,a,d,fi=.002,fo=.05):
    w=wave.open(f'aud/{c}_a.wav'); w.setpos(int(a*SR)); x=np.frombuffer(w.readframes(int(d*SR)),np.int16).reshape(-1,2)/32768.; n=len(x); e=np.minimum(1,np.arange(n)/(fi*SR))*np.minimum(1,(n-np.arange(n))/(fo*SR)); return x*e[:,None]
def norm(x,p=.8): return x*p/max(1e-6,np.abs(x).max())
def stretch(x,k): return resample(x,int(len(x)*k),axis=0)
# S0: the clip as recorded, nothing else, then the riser
raw=load('c6',33.0,100/60,.001,.004); sfx.add(norm(raw,.55),0,1.)
for i in range(0,76,25): sfx.add(click(1500,.02),i,.10)
sfx.add(riser(24/60),76,.75); sfx.add(rvs(crash(.5)),70,.5)
# S1
hit(100,.8); sfx.add(panned(whoosh(.3,6000,300),-.6,.6),100,.8)
# time slows: everything drags down in pitch
t=T(38/60); f=220*2**(-2.6*(t/t[-1])); x=(((np.cumsum(f)/SR)%1)*2-1)+(((np.cumsum(f*1.503)/SR)%1)*2-1); x=flt(x,'low',900)*np.exp(-t/.9); sfx.add(x,112,.28); wet.add(x,112,.22)
for i,g in enumerate((114,121,129,138,148)): sfx.add(boom(.35,44),g,.5); 
sfx.add(rvs(crash(.45)),123,.75)
shot=load('c6',33.85,.75,.001,.3); S=norm(shot,.95)
hit(150,1.15); sfx.add(S,149.5,1.05); sfx.add(norm(stretch(shot,2.2),.6),150,.55); sfx.add(click(3200,.05),150,.7); sfx.add(click(1800,.05),153,.6)
t=T(48/60); ring=(np.sin(2*np.pi*3729*t)*.5+np.sin(2*np.pi*3751*t)*.5)*np.exp(-t/.5); sfx.add(ring,152,.05); 
pad=flt(sum(saw(semi(n+12),.82) for n in(0,1,7))/3,'low',500); sfx.add(pad*np.minimum(1,T(.82)/.05),151,.13); hit(175,.55); sfx.add(click(2600,.05),175,.7)
sfx.add(riser(16/60),184,.7); drum.add(clap(),187.5,.5); drum.add(clap(),193.75,.6)
hit(200,.8); sfx.add(panned(whoosh(.3,400,6000),.5,-.5),197,.7)
# edit grid: grid opens, nine tiles
sfx.add(click(900,.06),209,.6)
for j in range(9): sfx.add(click(1300*2**(j/12*1.5),.05),212+j*.75,.42,(-1)**j*.4); sfx.add(whoosh(.10,900,3500),214+j*.75,.22,(-1)**j*.5)
# S2 paint on
def spray(d): t=T(d); return flt(r.normal(0,1,len(t)),'band',[3500,11000])*np.minimum(1,t/.02)*np.minimum(1,(d-t)/.04).clip(0,1)*(.8+.2*np.sin(2*np.pi*38*t))*.42
for g,d,p in((232,14,-.4),(264,8,-.3),(275,8,0),(287,8,.3)): sfx.add(panned(spray(d/60),p-.4,p+.4),g,.8); sfx.add(boom(.3,60),g+d,.45)
sfx.add(panned(whoosh(.28),-.5,.5),256,.7)
# S3 each cut has its own move
C=[325,337,350,362,375,387,400,412]
sfx.add(panned(whoosh(.30,300,6500),-1,1),320,1.); sfx.add(panned(whoosh(.26,6500,400),1,-1),333,1.)
for g,a in((345,1),(358,-1)):
    x=whoosh(.34,350,4200); lfo=np.sin(2*np.pi*(np.arange(len(x))/SR)*9)*a; sfx.add(np.stack([x*(1+lfo)/2,x*(1-lfo)/2],1)*1.7,g,.95)
for g in(371,383): x=whoosh(.32,120,2600); sfx.add(x,g,1.); sfx.add(boom(.4,52),g+5,.6)
for g in(396,409):
    for j in range(5): sfx.add(whoosh(.07,2500,8000),g+j*1.6,.65,(-1)**j*.8); sfx.add(click(3800,.03),g+j*1.6+1,.35,(-1)**j*.8)
for g in C: sfx.add(boom(.28,58),g,.40)
# S4 burn + space
d=.45; x=np.zeros(int(d*SR)); idx=r.integers(0,len(x)-400,240); x[idx]=r.uniform(-1,1,240); x=flt(x,'band',[900,6000])*5+flt(r.normal(0,1,len(x)),'low',500)*.35; sfx.add(x*np.sin(np.pi*np.linspace(0,1,len(x)))**.6,422,.8); hit(425,.8)
sfx.add(rvs(crash(.6)),489,.6); sfx.add(riser(24/60),501,.55)
# S5 glitches
hit(525,.7)
for g in(525,541,550,562,575,587):
    n=int(r.integers(5,9)); 
    for j in range(n): t=T(.012+.01*r.random()); sfx.add(np.sign(np.sin(2*np.pi*r.uniform(180,3800)*t))*.35,g+j*1.1,.55,r.uniform(-.9,.9))
    t=T(.10); sfx.add(np.round(r.normal(0,1,len(t)//12)*3).repeat(12)[:len(t)]/4*np.exp(-t[:len(np.round(r.normal(0,1,len(t)//12)).repeat(12))]/.04) if False else np.repeat(np.round(r.normal(0,1,400)*3)/4,12)*np.exp(-np.arange(4800)/SR/.035),g,.40)
# S6
x=whoosh(.7,3500,130); sfx.add(panned(x,.7,-.7),598,1.); hit(612,.6)
for g,p in((630,-.8),(645,.8),(660,-.7),(674,.6)): sfx.add(panned(whoosh(.42,250,1700),p,-p),g-10,.55)
sfx.add(riser(26/60),674,.8); sfx.add(whoosh(.4,200,6000),678,.9)
# S7 four hits: real shots from the clips, glass on top
rev7=[('c6',33.85,.34),('c6',33.85,.34),('c4',38.03,.34),('c7',4.50,.40)]
for j,(c,a,d) in enumerate(rev7):
    g=700+25*j; hit(g,.85); sfx.add(norm(load(c,a,d,.001,.12),.9),g,.95); x=glass(); sfx.add(x,g,.55,(-1)**j*.2); wet.add(x,g,.25); sfx.add(click(2400+400*j,.05),g+1.5,.75)
    if j: sfx.add(rvs(crash(.22)),g-13,.5)
# S8 stop, collapse, mark
hit(800,1.2); sfx.add(norm(load('c7',5.10,.5,.001,.25),.7),800,.7); x=glass(1.,80); sfx.add(x,800,.6); wet.add(x,800,.4)
sfx.add(rvs(whoosh(.40,150,6000)),801,.9)
for j in range(5): sfx.add(click(1600*2**(j/6),.04),815+j*1.6,.4,(j-2)/3)
t=T(1.0)
for n,v in((0,.5),(7,.4),(12,.5),(16,.35),(19,.3)): x=np.sin(2*np.pi*semi(n+36)*t+1.6*np.sin(2*np.pi*semi(n+48)*t)*np.exp(-t/.12))*np.exp(-t/.35); sfx.add(x,825,.16*v*2,(n-9)/14); wet.add(x,825,.16*v*2,(n-9)/14)
sfx.add(boom(.9,46),825,.7)
# ---- mix
cut=int(800*FR)
for B in(music,drum,sub): B.b[cut:]=0; B.b[cut-40:cut]*=np.linspace(1,0,40)[:,None]
k=np.zeros(N+SR*4)      # sidechain from every kick/hit
kp=[b*100+q for b in(1,2,3,5,6,7) for q in(0,37.5,75)]+[425]
for g in kp:
    if 112<g<199: continue
    i=int(g*FR); n=int(.22*SR); k[i:i+n]=np.maximum(k[i:i+n],np.exp(-np.arange(n)/SR/.075))
duck=(1-.75*k)[:,None]; W=np.stack([fftconvolve(wet.b[:,c],RV[:,c])[:len(wet.b)] for c in(0,1)],1)
sb=sub.b.copy(); m=(music.b*1.9+W*.55)*duck+sb*(1-.45*k)[:,None]*.50+drum.b*1.25+sfx.b*.62
# glitch bar: the whole mix stutters and crushes
for g,rep,ln in((537.5,4,3.125),(550,2,6.25),(562.5,8,1.5625),(587.5,6,2.083)):
    i=int(g*FR); n=int(ln*FR); s=m[i:i+n].copy(); 
    for q in range(rep): m[i+q*n:i+(q+1)*n]=s*(1 if q%2==0 else .8)
i,j=int(575*FR),int(587.5*FR); h=m[i:j]; m[i:j]=np.round(h[(np.arange(len(h))//14*14)]*10)/10
# film-style duck of the raw part is none; rewind = the finished mix itself, backwards
import sys
sys.path.insert(0,'.')
def rewpos(g): 
    u=np.clip((g-849)/50.,0,1); u=u*u*(3-2*u); return 849*(1-u**.92)
ng=np.arange(50*FR)/FR+850; pos=np.clip(rewpos(ng)*FR,0,N-1); src=flt(m[:850*FR],'low',7000); y=np.stack([np.interp(pos,np.arange(len(src)),src[:,c]) for c in(0,1)],1)
sp=np.abs(np.gradient(pos)); wh=np.sin(2*np.pi*np.cumsum(90+sp*42)/SR)*.10+flt(r.normal(0,1,len(sp)),'band',[1500,6000])*.07*np.clip(sp/20,0,1); e=np.clip(sp/6,0,1); y=y*.8+(wh*e)[:,None]
m[850*FR:900*FR]=m[850*FR:900*FR]*np.exp(-np.arange(50*FR)/FR/4)[:,None]+y; m[850*FR:850*FR+400]+=0
sf=click(700,.05); m[850*FR:850*FR+len(sf)]+=st(sf)*.4; m[897*FR:897*FR+len(sf)]+=st(sf)*.4
m=m[:N]; m=flt(m,'high',28); lead=m[:100*FR].copy()
m[:76*FR]*=4.6; m[76*FR:100*FR]*=1.5; m*=.37; o=np.where(np.abs(m)<.45,m,np.sign(m)*(.45+.45*np.tanh((np.abs(m)-.45)/.45)))
# look-ahead limiter
pk=np.abs(o).max(1); w=240; from_=np.lib.stride_tricks.sliding_window_view(np.pad(pk,(w,w)),2*w+1).max(1); gn=np.minimum(1,.80/np.maximum(from_,1e-6)); gn=np.convolve(gn,np.hanning(301)/np.hanning(301).sum(),'same'); o=o*gn[:,None]
o[:48]*=np.linspace(0,1,48)[:,None]; o[-48:]*=np.linspace(1,0,48)[:,None]
w=wave.open('mix.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(o,-.99,.99)*32767).astype('<i2').tobytes()); w.close()
for n,B in dict(music=music,drum=drum,sub=sub,sfx=sfx).items(): print(n,np.sqrt((B.b[:N]**2).mean()).round(3))

for a,b,nm in((0,76,'raw'),(100,112,'drop'),(112,150,'slow'),(150,200,'freeze'),(225,325,'text'),(325,425,'cuts'),(425,525,'echo'),(525,600,'glitch'),(600,700,'3d'),(700,800,'kills'),(800,850,'logo'),(850,900,'rew')): print(nm,round(20*np.log10(np.sqrt((o[a*FR:b*FR]**2).mean())),1),end='  ')
