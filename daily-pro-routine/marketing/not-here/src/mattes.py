import cv2,numpy as np,onnxruntime as ort,sys,os
so=ort.SessionOptions(); so.intra_op_num_threads=2
S=ort.InferenceSession('models/isnet.onnx',so); nm=S.get_inputs()[0].name
def net(img):
    h,w=img.shape[:2]; x=cv2.resize(img,(1024,1024),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(np.float32)/255-.5
    o=S.run(None,{nm:x.transpose(2,0,1)[None]})[0][0,0]; o=(o-o.min())/(o.max()-o.min()+1e-6)
    return cv2.resize(o,(w,h),interpolation=cv2.INTER_CUBIC).clip(0,1)
for spec in sys.argv[1:]:
    n,a,b,*st_=spec.split(':'); stp=int(st_[0]) if st_ else 1; os.makedirs(f'mat/{n}',exist_ok=True)
    for f in range(int(a),int(b)+1,stp):
        im=cv2.imread(f'src/{n}/{f:04d}.jpg'); c=im[:,350:1790]; m=net(c)
        hsv=cv2.cvtColor(cv2.GaussianBlur(c,(5,5),0),cv2.COLOR_BGR2HSV); H,Sa,V=cv2.split(hsv)
        pk=((H>=150)&(H<=176)&(Sa>45)&(V>120))|((H>=136)&(H<150)&(Sa>70)&(V>140))
        pk=cv2.morphologyEx(pk.astype('u1'),cv2.MORPH_OPEN,np.ones((7,7),'u1'))
        hard=((m>.5)|(pk>0)).astype('u1'); hard=cv2.morphologyEx(hard,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(17,17)))
        N,L,st,_=cv2.connectedComponentsWithStats(hard)
        keep=np.zeros_like(hard); best=0
        for i in range(1,N):
            x,y,w,h,ar=st[i]
            if ar<4000: continue
            cx=x+w/2
            if 180<cx<980 and y+h>650 and ar>best: best=ar; bi=i
        if best: keep=(L==bi).astype('u1')
        # fill holes under 9000 px
        inv=1-keep; N2,L2,s2,_=cv2.connectedComponentsWithStats(inv)
        for i in range(1,N2):
            if s2[i][4]<3500: keep[L2==i]=1
        soft=cv2.GaussianBlur(keep.astype(np.float32),(0,0),1.6)
        near=cv2.dilate(keep,np.ones((9,9),'u1')).astype(np.float32)
        al=np.maximum(soft,m*near*(m>.15)); al=((al-.25)/.6).clip(0,1)
        full=np.zeros(im.shape[:2],'u1'); full[:,350:1790]=(al*255).astype('u1'); cv2.imwrite(f'mat/{n}/{f:04d}.png',full)
