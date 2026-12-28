import sys,os,cv2
from multiprocessing import Pool
def job(r):
    import scenes as S
    for g in r: cv2.imwrite(f'fr/t{os.getpid()}.png',S.render(g),[cv2.IMWRITE_PNG_COMPRESSION,1]); os.replace(f'fr/t{os.getpid()}.png',f'fr/{g:04d}.png')
    return r[0]
if __name__=='__main__':
    os.makedirs('fr',exist_ok=True); rs=[]
    for a in sys.argv[1:]:
        if '-' in a: x,y=map(int,a.split('-')); rs+=[list(range(i,min(i+10,y))) for i in range(x,y,10)]
        else: rs.append([int(a)])
    with Pool(4) as p:
        for r in p.imap_unordered(job,rs): pass
    print('DONE')
