import numpy as np, wave, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'build'))
SR=44100; T=19.0; n=int(SR*T)
def rd(f):
    w=wave.open(f); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768; return x
vo=rd('vo.wav'); S={k:rd(k+'.wav') for k in ['tick','whoosh','impact','ding','riser']}
voice=np.zeros(n); fx=np.zeros(n); mus=np.zeros(n)
def put(buf,x,at,g=1):
    i=int(at*SR); j=min(n,i+len(x))
    if 0<=i<n: buf[i:j]+=x[:j-i]*g
# voice segments: (src start, src end, target)
for a,b,at in [(0.05,1.70,0.15),(2.38,5.25,1.75),(6.10,6.34,7.70),(7.15,8.75,9.25),(9.02,10.24,12.75),(10.70,11.9,15.4)]:
    seg=vo[int(a*SR):int(b*SR)].copy(); f=int(.01*SR); seg[:f]*=np.linspace(0,1,f); seg[-f:]*=np.linspace(1,0,f); put(voice,seg,at,1.0)
# sfx
rng=np.random.default_rng(1)
put(fx,S['whoosh'],0.5,.35)
put(fx,S['tick'],1.25,.25)
for k in range(39): put(fx,S['tick'],1.75+k*2.4/39+rng.uniform(0,.015),.12)
put(fx,S['riser'],3.5,.18)
put(fx,S['impact'],4.3,.45)
for i in range(3): put(fx,S['tick'],4.85+i*.14,.3)
for i in range(5): put(fx,S['whoosh'],5.75+i*.28,.22)
put(fx,S['ding'],7.7,.45)
put(fx,S['whoosh'],9.0,.3)
for i in range(3): put(fx,S['tick'],10.8+i*.55,.25)
for k in range(30): put(fx,S['tick'],12.9+k*1.1/30+rng.uniform(0,.012),.1)
put(fx,S['whoosh'],14.1,.25)
put(fx,S['ding'],15.4,.25)
# music 128 bpm
bpm=128; beat=60/bpm; t=lambda d: np.arange(int(SR*d))/SR
def kick():
    tt=t(.35); f=48+110*np.exp(-tt*30); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*8)
def clap():
    tt=t(.2); x=rng.normal(0,1,len(tt)); x=np.convolve(x,np.ones(4)/4,'same'); return x*np.exp(-tt*20)*.3
def hat():
    tt=t(.04); x=np.diff(rng.normal(0,1,len(tt)),prepend=0); return x*np.exp(-tt*90)*.06
def bass(f,d):
    tt=t(d); return np.tanh(2*np.sin(2*np.pi*f*tt))*np.exp(-tt*3)*.18
def pad(fs,d):
    tt=t(d); env=np.minimum(1,tt/.3)*np.minimum(1,(d-tt)/.4)
    return sum(np.sin(2*np.pi*f*tt)+.3*np.sin(2*np.pi*f*2.01*tt) for f in fs)*env*.035
roots=[55,43.65,49,41.2]; chords=[[220,261.6,329.6],[174.6,220,261.6],[196,246.9,293.7],[164.8,207.7,246.9]]
bar=beat*4; k=0; tm=0
while tm<T:
    put(mus,pad(chords[k%4],bar+.2),tm)
    for s in range(8):
        at=tm+s*beat/2
        if s%2==0 and tm>=0.4: put(mus,kick(),at,.55)
        if s in (2,6) and tm>=bar: put(mus,clap(),at,.5)
        put(mus,hat(),at+beat/4,1)
        if s in (0,3,6): put(mus,bass(roots[k%4]*2,beat*.45),at,1)
    tm+=bar; k+=1
# drop the beat for the build impact (breath), and duck under voice
env=np.abs(voice); win=int(.08*SR); env=np.convolve(env,np.ones(win)/win,'same'); duck=1-.55*np.clip(env*8,0,1)
gap=np.ones(n); i0,i1=int(3.9*SR),int(4.3*SR); gap[i0:i1]=np.linspace(1,.15,i1-i0)
mus*=duck*gap
fade=np.ones(n); i0=int(18.3*SR); fade[i0:]=np.linspace(1,0,n-i0)
mix=np.tanh((voice*1.0+fx+mus*.9)*fade*1.1)*.9
L=np.int16(np.clip(mix,-1,1)*32767)
w=wave.open('mix.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(L.tobytes()); w.close()
print('ok')
