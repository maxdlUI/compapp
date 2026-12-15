import numpy as np, wave
SR=44100; T=13.73; n=int(SR*T); rng=np.random.default_rng(3)
def rd(f):
    w=wave.open(f); return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768
vo=rd('vo.wav'); S={k:rd(k+'.wav') for k in ['whoosh','impact','ding','tick']}
voice=np.zeros(n); fx=np.zeros(n); mus=np.zeros(n)
def put(buf,x,at,g=1):
    i=int(at*SR); j=min(n,i+len(x))
    if 0<=i<n: buf[i:j]+=x[:j-i]*g
for a,b,at in [(0.06,2.15,0.03),(2.78,3.84,2.18),(4.44,4.94,4.15),(5.82,9.2,5.2),(9.74,12.2,11.15)]:
    seg=vo[int(a*SR):int(b*SR)].copy(); f=int(.012*SR); seg[:f]*=np.linspace(0,1,f); seg[-f:]*=np.linspace(1,0,f); put(voice,seg,at)
put(fx,S['impact'],0.0,.5); put(fx,S['whoosh'],1.95,.35); put(fx,S['whoosh'],10.95,.35); put(fx,S['impact'],11.1,.4); put(fx,S['ding'],12.6,.2)
for k in range(9): put(fx,S['tick'],2.1+k,.08)
t=lambda d: np.arange(int(SR*d))/SR
bpm=128; beat=60/bpm
def kick():
    tt=t(.35); f=48+110*np.exp(-tt*30); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*8)
def clap():
    tt=t(.2); x=np.convolve(rng.normal(0,1,len(tt)),np.ones(4)/4,'same'); return x*np.exp(-tt*20)*.3
def hat():
    tt=t(.04); x=np.diff(rng.normal(0,1,len(tt)),prepend=0); return x*np.exp(-tt*90)*.06
def bass(f,d):
    tt=t(d); return np.tanh(2*np.sin(2*np.pi*f*tt))*np.exp(-tt*3)*.18
def beatseg(t0,t1):
    tm=t0;s=0
    while tm<t1:
        if s%2==0: put(mus,kick(),tm,.55)
        if s%4==2: put(mus,clap(),tm,.5)
        put(mus,hat(),tm+beat/4); 
        if s%8 in (0,3,6): put(mus,bass(110 if (s//8)%2==0 else 87.3,beat*.45),tm)
        tm+=beat/2; s+=1
beatseg(0,2.1); beatseg(11.1,T)
# calm pad during breath, swelling with inhale, falling with exhale
tt=np.arange(int(SR*9.0))/SR
fs=[220,261.6,329.6,392]
pad=sum(np.sin(2*np.pi*f*tt)+.25*np.sin(2*np.pi*f*2.003*tt) for f in fs)
env=np.where(tt<3,.4+.6*tt/3,1-.6*np.clip((tt-3)/6,0,1))*np.minimum(1,tt/.3)*np.minimum(1,(9-tt)/.3)
put(mus,pad*env*.03,2.1)
# breath-noise: soft filtered noise inhale/exhale
nz=np.convolve(rng.normal(0,1,len(tt)),np.ones(60)/60,'same')
benv=np.where(tt<3,np.minimum(1,tt/.4)*.5,np.clip(1-(tt-3)/6,0,1)*.6)*np.minimum(1,(9-tt)/.2)
put(fx,nz*benv*.25,2.1)
e=np.abs(voice); w=int(.08*SR); e=np.convolve(e,np.ones(w)/w,'same'); mus*=1-.5*np.clip(e*8,0,1)
mix=np.tanh((voice*1.05+fx+mus*.9)*1.1)*.9
w=wave.open('mix.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.int16(np.clip(mix,-1,1)*32767).tobytes()); w.close(); print('ok')
