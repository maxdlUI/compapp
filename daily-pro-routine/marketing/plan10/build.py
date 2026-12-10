import base64,json,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
V='../../'
b=lambda f:base64.b64encode(open(V+f,'rb').read()).decode()
s=open('src.html').read()
for w in (500,700,800): s=s.replace(f'@@F{w}@@',b(f'vendor/barlow-{w}.woff2'))
imgs={'k':'img/thumb-kovaaks-s.webp','v':'img/map-v5-s.webp','a':'img/art-build-s.webp','p':'img/thumb-prep-s.webp'}
d={k:'data:image/webp;base64,'+b(f) for k,f in imgs.items()}
s=s.replace('@@IMGS@@',json.dumps(d)).replace('@@BG@@',d['v'])
open('plan10.html','w').write(s)
