import numpy as np, wave, json
P=json.load(open('plan.json'));T=P['T'];segs=P['segs']
SR=44100; TT=T['end']; n=int(SR*TT); rng=np.random.default_rng(5)
def rd(f):
    w=wave.open(f); return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768
V={'X':rd('vo.wav')}; S={k:rd(k+'.wav') for k in ['whoosh','impact','ding','tick']}
voice=np.zeros(n); fx=np.zeros(n); mus=np.zeros(n)
def put(buf,x,at,g=1):
    i=int(at*SR); j=min(n,i+len(x))
    if 0<=i<n: buf[i:j]+=x[:j-i]*g
for a,b,at in segs:
    vo=V['X']; seg=vo[int(a*SR):int(b*SR)].copy(); f=int(.01*SR); seg[:f]*=np.linspace(0,1,f); seg[-f:]*=np.linspace(1,0,f); put(voice,seg,at)
put(fx,S['impact'],0,.45)
put(fx,S['tick'],T['a2'],.25)
put(fx,S['whoosh'],T['b']-.15,.3)
for x in (T['b1'],T['b2']): put(fx,S['tick'],x,.22)
put(fx,S['impact'],T['c2'],.75)
put(fx,S['whoosh'],T['d']-.2,.3)
for x in (T['d1'],T['d2']): put(fx,S['ding'],x,.18)
put(fx,S['whoosh'],T['e']-.2,.3); put(fx,S['tick'],T['e2'],.25)
put(fx,S['whoosh'],T['f']-.2,.3)
t=lambda d: np.arange(int(SR*d))/SR
beat=60/128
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
    while tm<t1-.01:
        if s%2==0: put(mus,kick(),tm,.55)
        if s%4==2: put(mus,clap(),tm,.5)
        put(mus,hat(),tm+beat/4)
        if s%8 in (0,3,6): put(mus,bass(110 if (s//8)%2==0 else 87.3,beat*.45),tm)
        tm+=beat/2; s+=1
beatseg(0,T['c']); beatseg(T['d'],TT)
e=np.abs(voice); w=int(.08*SR); e=np.convolve(e,np.ones(w)/w,'same'); mus*=1-.5*np.clip(e*8,0,1)
mix=np.tanh((voice*1.05+fx+mus*.85)*1.1)*.9
w=wave.open('mix.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.int16(np.clip(mix,-1,1)*32767).tobytes()); w.close()
