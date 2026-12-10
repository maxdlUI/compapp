import base64,json,os,glob
os.chdir(os.path.dirname(os.path.abspath(__file__)))
V='../../'
b64=lambda f:base64.b64encode(open(f,'rb').read()).decode()
s=open('src.html').read()
for w in (500,700,800): s=s.replace(f'@@F{w}@@',b64(V+f'vendor/barlow-{w}.woff2'))
A={}
for f in glob.glob('assets/*.webp'): A[os.path.basename(f)[:-5]]='data:image/webp;base64,'+b64(f)
for f in glob.glob('assets/w/*.webp'): A[os.path.basename(f)[:-5]]='data:image/webp;base64,'+b64(f)
s=s.replace('@@ASSETS@@',json.dumps(A)).replace('@@GAME@@','data:image/webp;base64,'+b64(V+'img/map-buildfights.webp'))
open('flow.html','w').write(s); print(len(s)//1024,'KB')
