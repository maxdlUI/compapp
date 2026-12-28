import os
os.chdir('../sr'); s=open('audio.py').read(); exec(s[:s.index("root={1:0")]); exec(s[s.index("def sweep("):s.index("# S0: the clip")]); os.chdir('../nv')
def load(c,a,d,fi=.002,fo=.05):
    w=wave.open(f'../sr/aud/{c}_a.wav'); w.setpos(int(a*SR)); x=np.frombuffer(w.readframes(int(d*SR)),np.int16).reshape(-1,2)/32768.; n=len(x); e=np.minimum(1,np.arange(n)/(fi*SR))*np.minimum(1,(n-np.arange(n))/(fo*SR)); return x*e[:,None]
import soundfile as sf
amb,vo=Bus(),Bus(); Fs=43.654
x,sr=sf.read('vo_fin.wav'); x=flt(x,'high',80); x=x+.18*flt(x,'high',3500); e=np.sqrt(np.convolve(x**2,np.ones(480)/480,'same'))+1e-5; x=x*np.where(e>.09,(.09/e)**.45,1); x=np.tanh(x/np.abs(x).max()*1.35)/np.tanh(1.35); vo.add(x,0,1.); wet.add(x,0,.03)
# game sound under its own picture
def game(c,a,g,d,v): sfx_=load(c,a,d,.004,.05); amb.add(sfx_/max(.15,np.sqrt((sfx_**2).mean())*4),g,v)
game('c5',11.98,220,76/60,.5); game('c1',16.97,296,.55,.5)
game('c7',10.0,455,63/60,.6); game('c6',9.0,518,55/60,.6); game('c6',12.0,573,67/60,.6); game('c6',16.0,640,100/60,.45); game('c7',12.07,744,85/60,.4); game('c6',7.0,829,.65,.5); game('c5',24.3,127,1.5,.4)
def shotfx(c,a,g,v=1.):
    x=norm(load(c,a,.55,.001,.25),.95); sfx.add(x,g,.95*v); sfx.add(boom(.7,46),g,.7*v); wet.add(x,g,.18)
import scenes as S
shotfx('c7',36.92,S.SH1); shotfx('c6',33.85,S.SH2,1.05); shotfx('c5',8.48,S.SH3)
def bar(g0,rt,mel,full=True,arp=.24):
    for k in ((0,37.5,62.5) if full else (0,)): drum.add(kick(),g0+k,1.); sub.add(b808(semi(rt),.5),g0+k,.8)
    drum.add(clap(),g0+25,.6); drum.add(clap(),g0+75,.7); wet.add(clap(),g0+75,.2)
    if full:
        for i in range(16):
            if i==14: [drum.add(hat(.018),g0+i*6.25+j*2.083,.2+.05*j,.3) for j in range(3)]; continue
            drum.add(hat(.03 if i%4 else .05),g0+i*6.25,.30 if i%2==0 else .16,.25*(-1)**i)
    for p,n in mel: x=bell(semi(rt*0+n+36),.3); music.add(x,g0+p*12.5,arp,-.2+.1*p*.5); wet.add(x,g0+p*12.5,.12)
    c=sum(saw(semi(rt+n+12),1.68) for n in(0,7,12,15 if rt==0 else 16))/4; c=flt(c,'low',1000); music.add(c*np.minimum(1,T(1.68)/.02)*np.minimum(1,(1.68-T(1.68))/.05),g0,.2)
M1=[(0,12),(1,7),(2,3),(3,12),(4.5,10),(6,7),(7,3)]; M2=[(0,12),(1,8),(2,3),(3,12),(4.5,15),(6,12),(7,8)]; M3=[(0,10),(1,7),(2,2),(3,10),(4.5,14),(6,10),(7,7)]
# hook: tension only, the shots are the rhythm
t=T(127/60); d_=flt(sum(saw(semi(n+12),127/60) for n in(0,7,15))/3,'low',520)*(.5+.5*t/t[-1]); music.add(d_*np.minimum(1,t/.02),0,.32)
for g in(0,25,50,75,100): drum.add(hat(.05),g,.25); drum.add(kick(),g,.55)
sfx.add(rvs(crash(.35)),106,.4)
bar(128,0,M1,True,.17); bar(228,-4,M2,True,.17); 
for B in(drum,sub,music): B.b[int(330*FR):]=0
bar(328,-2,M3[:2],False,.15)
for B in(drum,sub,music): i=int(357*FR); B.b[i:]=0
# "bored": tape stop, then nothing
t=T(20/60); f=200*2**(-3*(t/t[-1])); x=flt((((np.cumsum(f)/SR)%1)*2-1)+(((np.cumsum(f*1.5)/SR)%1)*2-1),'low',1100)*np.linspace(1,.2,len(t)); sfx.add(x,356,.30)
sfx.add(click(2600,.05),359,.7); sfx.add(rvs(crash(.3)),361,.5)
hit(378,.6)
for i,(rt,m) in enumerate([(0,M1),(-4,M2),(-2,M3),(0,M1),(-4,M2)]): bar(378+i*100,rt,m)
for B in(drum,sub): B.b[int(746*FR):int(778*FR)]*=.0       # air for "It's free"
for B in(drum,sub,music): i=int(869*FR); B.b[i:]=0
# precise effects
for g,a,b in((124,-.7,.7),(215,.6,-.6),(398,-.5,.5),(740,.5,-.5)): sfx.add(panned(whoosh(.26,350,5200),a,b),g,.6)
for g in(296,332): sfx.add(whoosh(.18,600,4500),g-5,.4)
sfx.add(boom(.3,60),140,.5); sfx.add(boom(.3,60),410,.5)
sfx.add(click(1500,.04),441,.9); sfx.add(click(2300,.04),445,.7)
def ping(g,n): 
    for k,q in((0,0),(4,7)): t=T(.5); f=semi(n+q+48); sfx.add((np.sin(2*np.pi*f*t)+.3*np.sin(4*np.pi*f*t))*np.exp(-t/.12),g+k,.22)
ping(458,0); ping(518,2); ping(573,3)
g=648.
while g<726: sfx.add(click(2100,.02),g,.22); g+=5.2-3.2*np.sin(np.pi*(g-648)/78)
ping(726,7); sfx.add(whoosh(.12,1200,5000),754,.35); sfx.add(click(1800,.05),758,.6)
sfx.add(riser(34/60),836,.45)
S1=norm(load('c5',6.0+.74,.6,.001,.3),.9); sfx.add(S1,869,.9); hit(871,.85); sfx.add(glass(.5,40),871,.3)
# mix
k=np.zeros(N+SR*4)
for g in [g0+q for g0 in(128,228,378,478,578,678,778) for q in(0,37.5,62.5)]:
    i=int(g*FR); n=int(.2*SR); k[i:i+n]=np.maximum(k[i:i+n],np.exp(-np.arange(n)/SR/.07))
duck=(1-.6*k)[:,None]; Wt=np.stack([fftconvolve(wet.b[:,c],RV[:,c])[:len(wet.b)] for c in(0,1)],1)
ve=np.sqrt(np.convolve(vo.b.mean(1)**2,np.ones(2400)/2400,'same')); ve=np.clip(ve/.12,0,1); h_=np.hanning(4801); ve=np.convolve(ve,h_/h_.sum(),'same'); V=lambda a:(1-a*ve)[:,None]
bed=((music.b*1.7+Wt*.5)*duck*V(.5)+sub.b*.36*V(.3)+drum.b*.80*V(.35)+sfx.b*.62*V(.4)+amb.b*.55*V(.35))*.36
m=(bed+vo.b*.62)[:N]; m=flt(m,'high',30); o=np.where(np.abs(m)<.5,m,np.sign(m)*(.5+.42*np.tanh((np.abs(m)-.5)/.42)))
o[-300:]*=np.linspace(1,0,300)[:,None]; sf.write('mix.wav',o,SR)
db=lambda x:round(20*np.log10(np.sqrt((x**2).mean())+1e-9),1); print('voice',db(vo.b[:N]*.62),'bed',db(bed[:N]),[db(bed[int(a*FR):int(b*FR)]) for a,b in((0,127),(127,220),(220,352),(360,378),(378,455),(455,640),(640,744),(744,829),(829,900))])
