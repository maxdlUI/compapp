import numpy as np,soundfile as sf,subprocess,json
subprocess.run('ffmpeg -v error -y -i vo.mp3 -ar 48000 -ac 1 vo48.wav',shell=True); x,sr=sf.read('vo48.wav')
# pauses: (start,end,keep)
P=[(0,.10,.0),(1.259,1.433,.09),(2.316,2.526,.10),(3.945,4.415,.17),(4.713,5.079,.09),(7.291,7.635,.17),(8.833,9.199,.14),(10.19,10.312,.10),(11.173,11.308,.10),(12.315,12.718,.15),(14.384,14.743,.15)]
END=17.42; TEMPO=1.045
seg=[];t=0;M=[]
for a,b,k in P:
    if a>t: seg.append((t,a+k/2))
    t=b-k/2 if k else b
seg.append((t,END)); out=np.zeros(0)
o=0
for a,b in seg:
    s=x[int(a*sr):int(b*sr)].copy(); f=int(.006*sr); s[:f]*=np.linspace(0,1,f); s[-f:]*=np.linspace(1,0,f); M.append((a,b,o)); o+=len(s)/sr; out=np.r_[out,s]
sf.write('vo_cut.wav',out,sr); subprocess.run(f'ffmpeg -v error -y -i vo_cut.wav -af atempo={TEMPO} vo_fin.wav',shell=True)
def mp(t):
    for a,b,o in M:
        if t<b: return (o+max(0,t-a))/TEMPO
    return o+ (t-a)
W=[('How',.1),('is',.3),('your',.46),('duo',.66),('winning',1.02),('every',1.5),('fight',1.92),('when',2.5),('you',2.64),('play',2.8),('the',3.02),('same',3.14),('hours',3.44),('See',4.43),('you',5.09),('load',5.28),('Creative',5.5),('and',6.02),('freebuild',6.18),('till',6.66),("you're",6.82),('bored',7.0),('He',7.63),('opens',7.95),('Repline',8.32),('Five',9.2),('minutes',9.46),('edits',9.8),('five',10.32),('freebuild',10.66),('five',11.31),('piece',11.62),('control',11.94),('The',12.72),('timer',12.82),('runs',13.2),('right',13.52),('in',13.84),('his',13.96),('game',14.1),("It's",14.74),('free',14.94),('so',15.4),('try',15.72),('it',16.0),('before',16.22),('he',16.48),('carries',16.6),('you',16.96),('again',17.16),('END',17.42)]
T=[(w,round(mp(t)*60)) for w,t in W]; json.dump(T,open('t.json','w')); print(T,len(out)/sr/TEMPO)
