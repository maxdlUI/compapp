import numpy as np, wave
SR=44100; TT=26.9; n=int(SR*TT); rng=np.random.default_rng(11); K=1.07
def rd(f):
    w=wave.open(f); return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768
S={k:rd(k+'.wav') for k in ['whoosh','impact','ding','tick']}
voice=np.zeros(n); fx=np.zeros(n); mus=np.zeros(n)
def put(buf,x,at,g=1):
    i=int(at*SR); j=min(n,i+len(x))
    if i<0: x=x[-i:]; i=0
    if i<n: buf[i:j]+=x[:j-i]*g
put(voice,rd('vo.wav'),0.0)
t=lambda d: np.arange(int(SR*d))/SR
def pop(f=900):
    tt=t(.09); return np.sin(2*np.pi*(f+800*np.exp(-tt*60))*tt)*np.exp(-tt*45)*.5
# cuts
for c in (2.62,6.43,9.16,12.34,15.51,19.1,23.55): put(fx,S['whoosh'],c-.18,.22)
put(fx,pop(700),0.0,.5); put(fx,pop(820),.05,.4)
for i in range(5): put(fx,pop(600+i*120),4.64+i*.1,.45)
for st in (6.88,9.8,13.2,16.6,20.56): put(fx,pop(1000),st/K,.5)
for c in (8.0,10.84): put(fx,S['tick'],c,.25)
put(fx,S['impact'],14.0,.3)
for c in (22.48,23.32,24.12): put(fx,S['ding'],c/K,.14)
put(fx,pop(900),23.6,.4); put(fx,pop(1000),23.7,.4)
for c in (24.15,24.35): put(fx,S['ding'],c,.16)
put(fx,S['impact'],25.79,.28)
# music: 92 bpm lo-fi trap bed
bpm=92; beat=60/bpm
def kick():
    tt=t(.5); f=42+90*np.exp(-tt*25); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*5)
def snare():
    tt=t(.25); return (rng.normal(0,1,len(tt))*.5+np.sin(2*np.pi*190*tt))*np.exp(-tt*16)*.25
def hat():
    tt=t(.035); x=np.diff(rng.normal(0,1,len(tt)),prepend=0); return x*np.exp(-tt*110)*.05
chords=[[57,60,64,67],[53,57,60,64],[48,52,55,59],[55,59,62,66]]
def note(m,d,g=.03):
    f=440*2**((m-69)/12); tt=t(d); x=sum(np.sin(2*np.pi*f*h*tt)/h**1.6 for h in (1,2,3,4)); return x*np.minimum(1,tt*8)*np.exp(-tt*.9)*g
bar=beat*4; tm=0; b=0
while tm<TT:
    ch=chords[b%4]
    for m in ch: put(mus,note(m,bar*1.05),tm)
    put(mus,note(ch[0]-24,bar,0.09),tm)
    for s in range(8):
        x=tm+s*beat/2
        if s in (0,3,5) : put(mus,kick(),x,.5)
        if s in (2,6): put(mus,snare(),x,.4)
        put(mus,hat(),x,1); put(mus,hat(),x+beat/4,.6)
    tm+=bar; b+=1
e=np.abs(voice); w=int(.1*SR); e=np.convolve(e,np.ones(w)/w,'same'); mus*=1-.55*np.clip(e*8,0,1)
mix=np.tanh((voice*1.15+fx+mus*.7)*1.0)*.92
f=int(.3*SR); mix[-f:]*=np.linspace(1,0,f)**.5
w=wave.open('mix.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.int16(np.clip(mix,-1,1)*32767).tobytes()); w.close()
