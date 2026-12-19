"""Milla / companion marks. Only the short numbered name rides on the measured position."""
from tenth import *
from drift10 import follow
def layout(d,log=False):
    frames={}
    for j,(a,b) in FAMILIES.items():
        K=np.flatnonzero((T>=a)&(T<b))
        names=LABELS[j];ids=[INDEX[n] for n in names]
        nr=len(names);sx=W/d['width'][K,None,None]
        p=localmoons(DAYS[K],j)[0][:,np.searchsorted(np.flatnonzero(MNUM==j),ids)]
        eye=d['eye'][K,None,:]
        q=(p-eye)@d['axes'][K]
        pts=q[:,:,:2]*[1.,-1.]*sx+[W*.5,H*.5]
        center=(-eye@d['axes'][K])[:,:,:2]*[1.,-1.]*sx+[W*.5,H*.5]
        pos=follow(names,pts,center,RADII[j]*sx.max(),j)
        if log:
            d1=norm((pos[:,:,None]-pos[:,None,:])/[104.,39.])
            d2=norm((pos[:,:,None]-pts[:,None,:])/[56.,32.])
            print(j,'label clearance',round((d1+np.eye(nr)*100).min(),2),round(d2.min(),2),'travel per frame',round(norm(np.diff(pos,axis=0)).max(),2))
        for l,k in enumerate(K):
            frames[k]=[(n,ids[m],pts[l,m],pos[l,m]) for m,n in enumerate(names)]
    return frames
if __name__=='__main__':layout(shoot(),True)
