import cv2,numpy as np,onnxruntime as ort,time,sys
so=ort.SessionOptions(); so.intra_op_num_threads=4
S=ort.InferenceSession('models/isnet.onnx',so); nm=S.get_inputs()[0].name
def run(img):
    h,w=img.shape[:2]; x=cv2.resize(img,(1024,1024),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(np.float32)/255-.5
    o=S.run(None,{nm:x.transpose(2,0,1)[None]})[0][0,0]; o=(o-o.min())/(o.max()-o.min()+1e-6)
    return cv2.resize(o,(w,h),interpolation=cv2.INTER_CUBIC).clip(0,1)
if __name__=='__main__':
    rows=[]
    for n,f in [('hero',25),('hero',53),('hero',80),('echo',30),('k1',26),('k4',30),('k2',25),('k3',40)]:
        im=cv2.imread(f'src/{n}/{f:04d}.jpg'); c=im[:,350:1790]; t=time.time(); a=run(c); print(n,f,round(time.time()-t,2))
        rows.append(np.hstack([cv2.resize(c,(480,480)),cv2.resize((a[...,None]*c+(1-a[...,None])*np.array([0,255,0])).astype('u1'),(480,480))]))
    cv2.imwrite('segtest.jpg',np.vstack([np.hstack(rows[i:i+2]) for i in range(0,8,2)]))
