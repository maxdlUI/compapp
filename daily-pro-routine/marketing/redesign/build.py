import base64,re,os
d=os.path.dirname(os.path.abspath(__file__))
s=open(d+'/src.html').read()
s=re.sub(r'@@img:([\w-]+)@@',lambda m:'data:image/webp;base64,'+base64.b64encode(open(f'{d}/img/{m.group(1)}.webp','rb').read()).decode(),s)
open(d+'/redesign.html','w').write(s); print(len(s)//1024,'KB')
