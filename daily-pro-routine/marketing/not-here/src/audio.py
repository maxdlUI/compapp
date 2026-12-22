exec(open('../sr/audio.py').read().split("# ---- drums")[0].replace("N=900*FR","N=1025*FR"))
src_=open('../sr/audio.py').read()
exec(src_[src_.index("# ---- drums"):src_.index("root={1:0")])
exec(src_[src_.index("def sweep("):src_.index("# S0: the clip")])
import soundfile as sf
from scipy.signal import resample_poly
Fs=43.654  # F1
vo=Bus(); VT=[(4,0),(127,1),(253,2),(316,3),(379,4),(478,5),(553,6),(628,7),(703,8),(853,9),(930,10)]
def voice(i):
    x,sr=sf.read(f'tts/am_michael_{i}.wav'); x=resample_poly(x,2,1); x=flt(x,'high',85); lowm=flt(x,'band',[140,420]); air=flt(x,'high',3800); x=x-.22*lowm+.65*air
    e=np.sqrt(np.convolve(x**2,np.ones(480)/480,'same'))+1e-5; g=np.where(e>.06,(.06/e)**.55,1); g=np.convolve(g,np.ones(480)/480,'same'); x=x*g; x=x/np.abs(x).max()*.9; return np.tanh(x*1.5)/np.tanh(1.5)
for g,i in VT: x=voice(i); vo.add(x,g,1.); wet.add(x,g,.05)
# ---- A/B: held breath. clock, heartbeat, low drone
def drone(d,n,v): 
    t=T(d); x=sum(saw(semi(q),d) for q in n)/len(n); return flt(x,'low',420)*np.minimum(1,t/.2)*np.minimum(1,(d-t)/.05).clip(0,1)*v
music.add(drone(250/60,(12,13,19),1.),0,.30)
for g in range(0,250,25): sfx.add(click(3400 if g%50 else 2500,.03),g,.16,.4*(-1)**(g//25))
for g in(0,25,50,75,125,150,175): sfx.add(boom(.32,46),g,.42); sfx.add(boom(.28,42),g+8,.26)
shot=lambda c,a,d:norm(load(c,a,d,.001,.12),.9)
def load(c,a,d,fi=.002,fo=.05):
    w=wave.open(f'../sr/aud/{c}_a.wav'); w.setpos(int(a*SR)); x=np.frombuffer(w.readframes(int(d*SR)),np.int16).reshape(-1,2)/32768.; n=len(x); e=np.minimum(1,np.arange(n)/(fi*SR))*np.minimum(1,(n-np.arange(n))/(fo*SR)); return x*e[:,None]
sfx.add(shot('c6',20.66,.5),0,.55)
hit(22,.9); sfx.add(glass(.9,60),22,.55); sfx.add(click(3000,.05),22,.7)
sfx.add(panned(whoosh(.5,200,1800),-.8,.8),40,.7)
def stamp(g,v=1.): sfx.add(boom(.5,60),g,.8*v); sfx.add(clap(),g,.6*v); sfx.add(np.sign(np.sin(2*np.pi*98*T(.16)))*np.exp(-T(.16)/.05),g,.22*v)
stamp(76); stamp(160)
def rewind(a,b,v=1.):
    d=(b-a)/60; t=T(d); u=t/d; sp=np.sin(np.pi*u)**.7; f=300+2300*sp; x=np.sin(2*np.pi*np.cumsum(f)/SR)*.22+np.sin(2*np.pi*np.cumsum(f*1.51)/SR)*.12; x*=(.6+.4*np.sign(np.sin(2*np.pi*np.cumsum(14+26*sp)/SR))); x+=flt(r.normal(0,1,len(t)),'band',[1200,6500])*.22*sp; sfx.add(x*np.minimum(1,t/.01)*np.minimum(1,(d-t)/.02).clip(0,1),a,.75*v); sfx.add(click(700,.05),a,.7); sfx.add(click(520,.06),b-1,.7)
rewind(100,125); rewind(200,249); sfx.add(riser(40/60),209,.45); sfx.add(rvs(crash(.6)),213,.6)
hit(125,.55)
# ---- C thunder, rain, bell toll
def thunder(d=2.2): t=T(d); n=np.cumsum(r.normal(0,1,len(t))); n=flt(n,'band',[35,900]); n/=np.abs(n).max(); e=np.exp(-t/.55)*(1+.8*np.sin(2*np.pi*5.3*t+1)*np.exp(-t/.8)); c=flt(r.normal(0,1,len(t)),'band',[600,6000])*np.exp(-t/.05)*.7; return n*e*1.4+c
hit(250,1.15); sfx.add(thunder(),250,.85); sfx.add(thunder(1.6),321,.55); 
t=T(118/60); rain=flt(r.normal(0,1,(len(t),2)),'high',2500)*.05*np.minimum(1,t/.05)[:,None]*np.minimum(1,(t[-1]-t)/.3)[:,None]; sfx.add(rain,250,1.)
music.add(drone(2.0,(0,7,12,15),1.),250,.42)
for g,n in((327,24),(341,19)): sfx.add(boom(.7,50),g,.75); x=bell(semi(n+12),.8); music.add(x,g,.35); wet.add(x,g,.4)
sfx.add(click(900,.06),359,.6)
for j in range(9): sfx.add(click(1300*2**(j/12*1.5),.05),362+j*.75,.42,(-1)**j*.4); sfx.add(whoosh(.10,900,3500),364+j*.75,.22,(-1)**j*.5)
# ---- D build
mel=[(0,0),(1.5,3),(2.5,7),(3,6),(4,3),(5.5,0),(6.5,-2),(7,3)]
sfx.add(panned(whoosh(.45,250,3000),.6,-.2),371,.8); hit(379,.4)
for i in range(8): x=bell(semi(mel[i][1]+36)); music.add(x,375+mel[i][0]*12.5,.24); wet.add(x,375+mel[i][0]*12.5,.12)
for g in(375,400,425,450): drum.add(kick(),g,.75)
for i in range(16): drum.add(hat(.03),375+i*6.25,.10+.012*i,.3*(-1)**i)
for g in(450,456.25,462.5,465.6,468.75,470.3): drum.add(clap(),g,.32)
sfx.add(click(1900,.06),449,.9); sfx.add(riser(24/60),451,.8); sfx.add(whoosh(.35,200,7000),457,.9)
# ---- E, F full beat from 475
def bar(g0,rt,b,full=True,br=False):
    for k in (0,37.5,75): drum.add(kick(),g0+k,1.)
    drum.add(clap(),g0+50,.75); wet.add(clap(),g0+50,.25)
    sub.add(b808(semi(rt),.6),g0,.85); sub.add(b808(semi(rt),.38),g0+37.5,.75); sub.add(b808(semi(rt+(0 if b%2 else 5)),.6,semi(rt+7)),g0+62.5,.8)
    for i in range(16):
        if i==7: [drum.add(hat(.018),g0+i*6.25+j*2.083,.24+.05*j,.3) for j in range(3)]; continue
        if i%2==0 or i in(11,13,14,15): drum.add(hat(.03 if i%4 else .05),g0+i*6.25,.36 if i%4==0 else .24,.25*(-1)**i)
    drum.add(hat(.16),g0+25,.22,-.3); drum.add(hat(.16),g0+75,.22,.3)
    for p,n in mel: x=bell(semi(rt+n+36)); music.add(x,g0+p*12.5,.26,-.15); wet.add(x,g0+p*12.5,.10)
    c=flt(sum(saw(semi(rt+n+12),1.72) for n in(0,7,12,15))/4,'low',1400); music.add(c*np.minimum(1,T(1.72)/.01),g0,.18)
hit(475,1.)
for b,(g0,rt) in enumerate(((475,0),(575,-4),(675,-2),(775,3))): bar(g0,rt,b)
for i in range(3):
    g=475+75*i; sfx.add(whoosh(.28,300,6000),g-6,.7); sfx.add(boom(.4,55),g+2,.4); sfx.add(boom(.35,62),g+11,.35)
    for k in range(3,62,4): sfx.add(click(2600+k*22,.018),g+k,.11,.5)          # timer racing
    for n,o in((88,0),(95,5)): t=T(.5); sfx.add(np.sin(2*np.pi*440*2**((n-69-12)/12)*t)*np.exp(-t/.13),g+65+o,.26)   # the app's own chime idea: two notes up
sfx.add(panned(whoosh(.35,200,2600),.9,-.9),537,.8); sfx.add(whoosh(.5,120,7000),607,1.); sfx.add(panned(whoosh(.4,3000,200),0,.3),688,.7)
hit(793,1.); sfx.add(whoosh(.2,5000,300),786,.8)
t=T(1.); 
for n,v in((0,.5),(7,.4),(12,.5),(16,.35)): x=np.sin(2*np.pi*semi(n+36)*t+1.4*np.sin(2*np.pi*semi(n+48)*t)*np.exp(-t/.12))*np.exp(-t/.35); sfx.add(x,793,.13*v*2,(n-8)/14)
sfx.add(click(1500,.04),797,.4); sfx.add(click(1900,.04),803,.4)
# ---- G beat drops out, H the shot
cutA=int(850*FR)
for B in(music,drum,sub): B.b[cutA:]=0
hit(850,.8); sfx.add(panned(whoosh(.35,400,6500),-.6,.6),846,.9)
for i,g in enumerate((850,875,900)): drum.add(kick(),g,.9); sub.add(b808(semi(0),.35),g,.7)
for i in range(12): drum.add(hat(.03),850+i*6.25,.18+.02*i,.3*(-1)**i)
for i in range(8): drum.add(clap(),900+i*3.125,.12+.05*i)
for g in(853,870,888): sfx.add(boom(.3,66),g,.4)
sfx.add(riser(50/60),874,.75)
hit(925,1.25); S=norm(load('c6',33.85,.75,.001,.3),.95); sfx.add(S,924.5,1.05); sfx.add(glass(1.1,70),925,.45); sfx.add(click(3200,.05),925,.8)
bar(925,0,1); 
for j in range(24): sfx.add(click(1800+r.uniform(-300,300),.015),977+j*2,.12,.2)
# ---- mix
k=np.zeros(N+SR*4); kp=[g0+q for g0 in(475,575,675,775,925) for q in(0,37.5,75)]+[375,400,425,450,850,875,900]
for g in kp:
    if 850<=g<925 and g not in(850,875,900): continue
    i=int(g*FR); n=int(.22*SR); k[i:i+n]=np.maximum(k[i:i+n],np.exp(-np.arange(n)/SR/.075))
duck=(1-.75*k)[:,None]; W=np.stack([fftconvolve(wet.b[:,c],RV[:,c])[:len(wet.b)] for c in(0,1)],1)
ve=np.sqrt(np.convolve(vo.b.mean(1)**2,np.ones(2400)/2400,'same')); ve=np.clip(ve/.12,0,1); ve=np.convolve(ve,np.hanning(4801)/np.hanning(4801).sum(),'same')
vd=(1-.66*ve)[:,None]; vm=(1-.74*ve)[:,None]
m=(music.b*1.9*vm+W*.55*vm)*duck+sub.b*(1-.45*k)[:,None]*.42*(1-.42*ve)[:,None]+drum.b*1.12*(1-.45*ve)[:,None]+sfx.b*.60*vd
m*=.33; m=m[:N]; v_=vo.b[:N]*.70; m=m+v_
m=flt(m,'high',30); o=np.where(np.abs(m)<.5,m,np.sign(m)*(.5+.42*np.tanh((np.abs(m)-.5)/.42)))
pk=np.abs(o).max(1); w=240; f_=np.lib.stride_tricks.sliding_window_view(np.pad(pk,(w,w)),2*w+1).max(1); gn=np.minimum(1,.80/np.maximum(f_,1e-6)); gn=np.convolve(gn,np.hanning(301)/np.hanning(301).sum(),'same'); o=o*gn[:,None]; o[:48]*=np.linspace(0,1,48)[:,None]; o[-240:]*=np.linspace(1,0,240)[:,None]
w=wave.open('mix.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(o,-.99,.99)*32767).astype('<i2').tobytes()); w.close()
db=lambda x:round(20*np.log10(np.sqrt((x**2).mean())+1e-9),1)
for g,i in VT:
    n=int(len(voice(i))/FR); a,b=int(g*FR),int((g+n)*FR); print(i,g,'-',g+n,'voice',db(v_[a:b]),'rest',db((m-v_)[a:b]))
