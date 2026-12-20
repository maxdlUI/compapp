import numpy as np, wave
SR=44100; TT=14.4; n=int(SR*TT); rng=np.random.default_rng(7)
def rd(f):
    w=wave.open(f); return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768
S={k:rd(k+'.wav') for k in ['whoosh','impact','ding','tick','riser']}
voice=np.zeros(n); fx=np.zeros(n); mus=np.zeros(n)
def put(buf,x,at,g=1):
    i=int(at*SR); j=min(n,i+len(x))
    if i<0: x=x[-i:]; i=0
    if i<n: buf[i:j]+=x[:j-i]*g
put(voice,rd('vo.wav'),0.0)
# sfx
put(fx,S['impact'],0.0,.5)
for c in (1.55,7.95,12.2): put(fx,S['impact'],c,.55)
for c in (2.6,5.0,7.75,10.1): put(fx,S['whoosh'],c,.35)
r=S['riser']; put(fx,r[-int(1.2*SR):] if len(r)>1.2*SR else r,4.48-1.2,.22)
put(fx,S['impact'],4.48,.35)
for k in range(16): put(fx,S['tick'],5.38+k*0.058,.10)
put(fx,S['impact'],6.42,.3)
for c in (6.62,6.7,6.78,6.98,7.18,7.38): put(fx,S['tick'],c,.22)
put(fx,S['ding'],7.6,.15); put(fx,S['whoosh'],8.2,.25)
for c in (10.62,10.98,11.3,11.6): put(fx,S['tick'],c,.25)
put(fx,S['ding'],11.62,.2)
for c in (1.04,): put(fx,S['ding'],c,.12)
# music 128 bpm
t=lambda d: np.arange(int(SR*d))/SR
beat=60/128
def kick():
    tt=t(.4); f=45+130*np.exp(-tt*28); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*7)
def clap():
    tt=t(.22); x=np.convolve(rng.normal(0,1,len(tt)),np.ones(3)/3,'same'); return x*np.exp(-tt*18)*.35
def hat(o=False):
    tt=t(.12 if o else .04); x=np.diff(rng.normal(0,1,len(tt)),prepend=0); return x*np.exp(-tt*(25 if o else 90))*.07
def bass(f,d):
    tt=t(d); return (np.tanh(2.2*np.sin(2*np.pi*f*tt))+.4*np.sin(2*np.pi*f/2*tt))*np.minimum(1,tt*200)*np.exp(-tt*2.2)*.2
def pad(f,d):
    tt=t(d); x=sum(np.sin(2*np.pi*f*m*tt+rng.uniform(0,6))/(i+1) for i,m in enumerate([1,1.5,2,2.997])); return x*np.minimum(1,tt*3)*np.minimum(1,(d-tt)*3)*.05
prog=[110,87.31,130.81,98]
def seg(t0,t1,full=True):
    tm=t0;s=0
    while tm<t1-.01:
        bar=int((tm)/(beat*4))%4
        if s%2==0: put(mus,kick(),tm,.6)
        if full and s%4==2: put(mus,clap(),tm,.5)
        put(mus,hat(s%4==3),tm+beat/4)
        if full: put(mus,hat(),tm)
        if s%8 in (0,3,6): put(mus,bass(prog[bar],beat*.45),tm)
        tm+=beat/2; s+=1
for k in range(4): put(mus,pad(prog[k]*2,beat*4),k*beat*4,1)
seg(0,2.78); seg(2.78,4.48,False); seg(4.48,12.2); seg(12.2,TT)
for k in range(4): put(mus,pad(prog[k]*2,beat*4),4.48+k*beat*4,1)
# sidechain to voice
e=np.abs(voice); w=int(.08*SR); e=np.convolve(e,np.ones(w)/w,'same'); mus*=1-.45*np.clip(e*8,0,1)
mix=np.tanh((voice*1.1+fx+mus*.8)*1.05)*.92
f=int(.01*SR); mix[-f:]*=np.linspace(1,0,f)
w=wave.open('mix.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.int16(np.clip(mix,-1,1)*32767).tobytes()); w.close()
