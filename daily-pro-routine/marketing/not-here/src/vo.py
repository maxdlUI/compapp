import numpy as np,soundfile as sf,sys,glob
from kokoro_onnx import Kokoro
import sherpa_onnx
k=Kokoro('tts/kokoro-v1.0.onnx','tts/voices-v1.0.bin')
L=["You didn't lose this fight here.","Not here either.","You lost it here!","No warm-up.","One map. Fifteen minutes.","Edit wall.","Freebuild.","Piece control.","Repline runs the timer. It's free.","Now, run it back.","What killed you, last game?"]
a=glob.glob('asr/*')[0]; R=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=f'{a}/base.en-encoder.int8.onnx',decoder=f'{a}/base.en-decoder.int8.onnx',tokens=f'{a}/base.en-tokens.txt',num_threads=2)
def asr(x,sr):
    s=R.create_stream(); s.accept_waveform(sr,np.concatenate([np.zeros(sr//4),x,np.zeros(sr//2)]).astype(np.float32)); R.decode_stream(s); return s.result.text.strip()
def f0(x,sr):
    o=[]
    for i in range(0,len(x)-1024,512):
        w=x[i:i+1024]; 
        if np.sqrt((w**2).mean())<.03: continue
        c=np.correlate(w,w,'full')[1023:]; lo,hi=int(sr/350),int(sr/70); j=lo+c[lo:hi].argmax()
        if c[j]>.5*c[0]: o.append(sr/j)
    return np.array(o)
for v in sys.argv[1:]:
    st=k.get_voice_style(v); D=[]; T=[]; F=[]
    for i,t in enumerate(L):
        x,sr=k.create(t,voice=st,speed=1.12,lang='en-us'); e=np.where(np.abs(x)>.01)[0]; x=x[max(0,e[0]-200):e[-1]+600]; sf.write(f'tts/{v}_{i}.wav',x,sr); D.append(round(len(x)/sr,2)); T.append(asr(x,sr)); F.append(f0(x,sr))
    F=np.concatenate(F); print(v,'sum',round(sum(D),1),D,'f0',int(np.median(F)),'st-spread',round(float(np.std(12*np.log2(F/np.median(F)))),1),'|',' / '.join(T),flush=True)
