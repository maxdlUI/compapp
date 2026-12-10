import numpy as np, wave, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'build'))
SR=44100; T=15.0; n=int(SR*T); rng=np.random.default_rng(3)
def rd(f):
    w=wave.open(f); return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768
S={k:rd(k+'.wav') for k in ['tick','whoosh','impact','ding','riser']}
fx=np.zeros(n); mus=np.zeros(n)
def put(buf,x,at,g=1):
    i=int(at*SR); j=min(n,i+len(x))
    if 0<=i<n: buf[i:j]+=x[:j-i]*g
# sfx: cuts get a whoosh, big moments an impact
put(fx,S['riser'],0.0,.15); put(fx,S['whoosh'],0.2,.35); put(fx,S['impact'],1.0,.3)
for c in [1.9,3.5,5.7,7.7,9.9,11.5]: put(fx,S['whoosh'],c-.12,.32)
for i in range(8): put(fx,S['tick'],5.9+i*.55,.18)          # timer steps
put(fx,S['ding'],8.6,.25)                                    # routine appears
put(fx,S['impact'],10.3,.3)                                  # #1 on podium
for s in [11.65,11.98,12.32]: put(fx,S['tick'],s,.35)        # overlay countdown
put(fx,S['ding'],12.65,.5)                                   # green check
put(fx,S['riser'],12.9,.18)
put(fx,S['tick'],13.62,.45); put(fx,S['impact'],13.75,.55)  # press -> logo
put(fx,S['ding'],14.0,.2)
# music 128 bpm
beat=60/128; t=lambda d: np.arange(int(SR*d))/SR
def kick():
    tt=t(.35); f=48+110*np.exp(-tt*30); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*8)
def clap():
    tt=t(.2); x=np.convolve(rng.normal(0,1,len(tt)),np.ones(4)/4,'same'); return x*np.exp(-tt*20)*.3
def hat():
    tt=t(.04); return np.diff(rng.normal(0,1,len(tt)),prepend=0)*np.exp(-tt*90)*.06
def bass(f,d):
    tt=t(d); return np.tanh(2*np.sin(2*np.pi*f*tt))*np.exp(-tt*3)*.18
def pad(fs,d):
    tt=t(d); env=np.minimum(1,tt/.3)*np.minimum(1,(d-tt)/.4)
    return sum(np.sin(2*np.pi*f*tt)+.3*np.sin(2*np.pi*f*2.01*tt) for f in fs)*env*.04
roots=[55,43.65,49,41.2]; chords=[[220,261.6,329.6],[174.6,220,261.6],[196,246.9,293.7],[164.8,207.7,246.9]]
bar=beat*4; k=0; tm=0
while tm<T:
    put(mus,pad(chords[k%4],bar+.2),tm)
    for s in range(8):
        at=tm+s*beat/2
        if s%2==0 and tm>=bar*0.5: put(mus,kick(),at,.55)
        if s in (2,6) and tm>=bar: put(mus,clap(),at,.5)
        put(mus,hat(),at+beat/4,1)
        if s in (0,3,6): put(mus,bass(roots[k%4]*2,beat*.45),at,1)
    tm+=bar; k+=1
gap=np.ones(n); i0,i1=int(13.2*SR),int(13.75*SR); gap[i0:i1]=np.linspace(1,.1,i1-i0)  # breath before the logo
mus*=gap
fade=np.ones(n); i0=int(14.2*SR); fade[i0:]=np.linspace(1,0,n-i0)
mix=np.tanh((fx+mus*.9)*fade*1.1)*.9
w=wave.open('mix.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.int16(np.clip(mix,-1,1)*32767).tobytes()); w.close()
print('ok')
