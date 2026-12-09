import math
from PIL import Image, ImageDraw, ImageFilter
S=1024; OUT=512; FPS=25; DUR=4.0; N=int(FPS*DUR)
C=S/2; R=360; W=54  # ring radius / width (logo proportions: ring ~ 0.6 of canvas)
GAP=5.5  # degrees gap between segments
# logo shades clockwise from 12 o'clock: white -> darker
SHADES=[(245,245,247),(214,214,218),(178,178,184),(140,140,146),(104,104,110)]
TRACK=(28,28,30)
def ease(t): t=max(0,min(1,t)); return 1-(1-t)**3
def easeio(t): t=max(0,min(1,t)); return t*t*(3-2*t)
def mix(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def arc(d,a0,a1,col,width=W,r=R):
    # angles in degrees, 0 = 12 o'clock, clockwise
    if a1<=a0: return
    box=[C-r,C-r,C+r,C+r]
    d.arc(box,a0-90,a1-90,fill=col,width=width)
def bg():
    im=Image.new("RGB",(S,S),(0,0,0))
    g=Image.new("L",(S,S),0); gd=ImageDraw.Draw(g)
    gd.ellipse([C-R+W,C-R+W,C+R-W,C+R-W],fill=34)
    g=g.filter(ImageFilter.GaussianBlur(90))
    im.paste((40,40,44),(0,0),g)
    return im
BASE=bg()
def ticks(d,bright):
    for k in range(12):
        a=math.radians(k*30-90); r0=R-W/2-50; r1=r0-30
        col=mix((70,70,74),(235,235,240),bright)
        d.line([(C+r0*math.cos(a),C+r0*math.sin(a)),(C+r1*math.cos(a),C+r1*math.sin(a))],fill=col,width=7)
seg=[(i*72+GAP/2,(i+1)*72-GAP/2) for i in range(5)]
frames=[]
for f in range(N):
    t=f/FPS
    im=BASE.copy(); d=ImageDraw.Draw(im)
    # timeline: 0-0.6 hold logo; 0.6-1.0 drain to track; 1.0-3.0 fill 5 sets; 3.0-3.4 done pulse; 3.4-4.0 settle to logo
    for i,(a0,a1) in enumerate(seg):
        arc(d,a0,a1,TRACK)
        if t<0.6: arc(d,a0,a1,SHADES[i])
        elif t<1.0:
            k=easeio((t-0.6)/0.4); arc(d,a0,a1,mix(SHADES[i],TRACK,k))
        elif t<3.0:
            st=1.0+i*0.4; p=ease((t-st)/0.36)
            if p>0:
                fresh=max(0,min(1,(t-st-0.36)/0.5))
                arc(d,a0,a0+(a1-a0)*p,mix((255,255,255),(232,232,236),fresh))
                if p<1: # bright tip
                    a=math.radians(a0+(a1-a0)*p-90)
                    x,y=C+R*math.cos(a)-0,C+R*math.sin(a)
                    d.ellipse([x-W*0.62,y-W*0.62,x+W*0.62,y+W*0.62],fill=(255,255,255))
        else:
            k=easeio((t-3.25)/0.6)
            arc(d,a0,a1,mix((240,240,243),SHADES[i],k))
    # tick marks: light up with the sets, flash on done
    if t<0.6: tb=0.85
    elif t<1.0: tb=0.85-0.6*easeio((t-0.6)/0.4)
    elif t<3.0: tb=0.25+0.2*((t-1.0)/2.0)
    else: tb=max(0.85,1-(t-3.0)/0.8)
    ticks(d,tb)
    # done pulse: ring wave expanding outward (the app's "Wave" finish)
    if 3.0<=t<3.9:
        p=(t-3.0)/0.9
        layer=Image.new("RGB",(S,S),(0,0,0)); ld=ImageDraw.Draw(layer)
        rr=R+30+p*110; col=int(255*(1-p)**1.6)
        ld.ellipse([C-rr,C-rr,C+rr,C+rr],outline=(col,col,col),width=int(10*(1-p))+2)
        layer=layer.filter(ImageFilter.GaussianBlur(2))
        im=Image.fromarray(__import__("numpy").maximum(__import__("numpy").asarray(im),__import__("numpy").asarray(layer)))
        # inner flash
        g=Image.new("L",(S,S),0); gd=ImageDraw.Draw(g)
        gd.ellipse([C-R+W,C-R+W,C+R-W,C+R-W],fill=int(70*(1-p)**2))
        g=g.filter(ImageFilter.GaussianBlur(60)); im.paste((255,255,255),(0,0),g)
    frames.append(im.resize((OUT,OUT),Image.LANCZOS))
frames[0].save("still.png")
pal=[fr.convert("P",palette=Image.ADAPTIVE,colors=64) for fr in frames]
pal[0].save("repline-icon.gif",save_all=True,append_images=pal[1:],duration=int(1000/FPS),loop=0,optimize=True,disposal=1)
for k,ts in enumerate([0.8,1.9,2.9,3.2]): frames[int(ts*FPS)].save(f"f{k}.png")
import os; print(os.path.getsize("repline-icon.gif"), len(frames))
