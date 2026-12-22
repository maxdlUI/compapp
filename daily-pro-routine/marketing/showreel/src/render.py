import sys,os,cv2,time
from multiprocessing import Pool
def job(r):
    import scenes as S
    for g in r:
        for a,b,f in S.MAP:
            if a<=g<b: im=f(g); break
        cv2.imwrite(f'fr/tmp{os.getpid()}.png',im); os.replace(f'fr/tmp{os.getpid()}.png',f'fr/{g:04d}.png')
    return r[0],r[-1]
if __name__=='__main__':
    os.makedirs('fr',exist_ok=True); rs=[]
    for a in sys.argv[1:]:
        x,y=map(int,a.split('-')); 
        if x==525 and y==600: rs.insert(0,list(range(525,600))); continue
        rs+=[list(range(i,min(i+12,y))) for i in range(x,y,12)]
    t=time.time()
    with Pool(4) as p:
        for r in p.imap_unordered(job,rs): print(r,round(time.time()-t),flush=True)
    print('DONE',flush=True)
