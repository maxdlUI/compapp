import cv2,numpy as np,sys
def track(n,ref,a,b,poly):
    """homography ref->f for plane inside poly (ref coords), chained via direct SIFT to ref + fallback chain"""
    sift=cv2.SIFT_create(6000,contrastThreshold=.01)
    def g(f): return cv2.imread(f'src/{n}/{f:04d}.jpg',0)
    def hudmask(m):
        m[:70]=0; m[1240:,:560]=0; m[660:780,1220:1340]=0; m[880:1160,1080:1480]=0; return m
    R=g(ref); M=np.zeros_like(R); cv2.fillPoly(M,[np.int32(poly)],255); M=hudmask(M)
    out={ref:np.eye(3)}; info={}
    for rng in (range(ref+1,b+1),range(ref-1,a-1,-1)):
        prev=ref; 
        for f in rng:
            P=g(prev); C=g(f); Hp=out[prev]
            mp=cv2.warpPerspective(M,Hp,(P.shape[1],P.shape[0])); mp=hudmask(mp.copy())
            # player zone excluded roughly by colour
            col=cv2.imread(f'src/{n}/{prev:04d}.jpg'); hsv=cv2.cvtColor(col,cv2.COLOR_BGR2HSV); pk=((hsv[...,0]>145)&(hsv[...,1]>60)).astype('u1'); pk=cv2.dilate(pk,np.ones((61,61))); mp[pk>0]=0
            p=cv2.goodFeaturesToTrack(P,1500,.004,7,mask=mp)
            if p is None or len(p)<8: info[f]=0; break
            q,st,_=cv2.calcOpticalFlowPyrLK(P,C,p,None,winSize=(41,41),maxLevel=5); r,s2,_=cv2.calcOpticalFlowPyrLK(C,P,q,None,winSize=(41,41),maxLevel=5)
            ok=(st[:,0]>0)&(s2[:,0]>0)&(np.linalg.norm((r-p)[:,0],axis=1)<1)
            if ok.sum()<8: info[f]=0; break
            H,inl=cv2.findHomography(p[ok],q[ok],cv2.RANSAC,2.5); 
            if H is None: info[f]=0;break
            out[f]=H@Hp; out[f]/=out[f][2,2]; info[f]=(int(inl.sum()),int(ok.sum())); prev=f
    return out,info
if __name__=='__main__':
    tests=[('trkC',10,1,38,[(700,480),(1650,480),(1900,1440),(400,1440)],[(700,250),(1650,250),(1650,480),(700,480)]),
           ('trkB',58,48,78,[(900,300),(1900,300),(2100,1440),(500,1440)],[(900,420),(1750,420),(1850,760),(820,760)]),
           ('trkB',24,14,36,[(560,170),(1750,170),(1750,900),(560,900)],[(620,220),(1700,220),(1700,560),(620,560)])]
    rows=[]
    for n,ref,a,b,poly,box in tests:
        o,i=track(n,ref,a,b,poly); print(n,ref,i)
        fs=sorted(o); fs=[fs[int(k)] for k in np.linspace(0,len(fs)-1,6)]; r=[]
        for f in fs:
            im=cv2.imread(f'src/{n}/{f:04d}.jpg'); q=cv2.perspectiveTransform(np.float32([box]),o[f])[0]
            cv2.polylines(im,[np.int32(q)],True,(0,0,255),8); cv2.putText(im,str(f),(500,150),0,3,(0,255,255),8); r.append(cv2.resize(im[:,450:1900],(362,360)))
        rows.append(np.hstack(r))
    cv2.imwrite('trk2.jpg',np.vstack(rows))
