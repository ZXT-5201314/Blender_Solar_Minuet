from tenth import *
def follow(names,pts,center,radius,j):
    tn,n,_=pts.shape
    # Choose a smooth path for each name around all the measured dots, not a greedy side per frame.
    th=2.*np.pi*np.arange(32)/32.
    directions=np.stack([np.cos(th),np.sin(th)],-1)
    vectors=np.concatenate((directions*[84.,55.],directions*[109.,77.]))
    diff=norm(vectors[:,None]-vectors[None,:])
    penalty=diff**2*.002 + np.maximum(0,diff-16.)**2*.019
    samples=np.unique(np.r_[np.arange(0,tn,4),tn-1])
    pos=pts+unit(pts-center)*[84.,55.]
    c=pts[samples]
    for step in range(4):
        order=range(n) if step%2==0 else range(n-1,-1,-1)
        for i in order:
            p=c[:,i,None,:]+vectors[None,:,:]
            # Distance from the label rectangle to the nearest dot or planet.
            def circle_clear(loc,rr):
                d=norm(np.maximum(0.,abs(p-loc)-[47.,16.]))
                return np.maximum(0.,rr+8.-d)**2
            cost=circle_clear(center[samples],radius)
            for m in range(n):
                if m==i:continue
                cost+=circle_clear(c[:,m:m+1],17.)
                edge=np.max(np.abs(p-pos[samples,m:m+1])-[115.,49.],axis=-1)
                cost+=np.maximum(0.,-edge)**2*(1. if step>0 else .21)
            cost+=np.maximum(0.,p[:,:,0]-W+85.)**2+np.maximum(0.,85.-p[:,:,0])**2
            cost+=np.maximum(0.,p[:,:,1]-H+72.)**2+np.maximum(0.,85.-p[:,:,1])**2
            cost+=np.minimum(np.maximum(0.,663.-p[:,:,0]),np.maximum(0.,452.-p[:,:,1]))**2
            # Prefer a small outward-facing leader, allowing gradual turns at conjunction.
            pref=unit(c[:,i]-center[samples,0])*[84.,55.]
            cost+=norm(vectors-pref[:,None,:])**2*0.000059
            cost[:,32:]+=.28
            result=cost[0];back=[]
            for t in range(1,len(samples)):
                tcost=result[:,None]+penalty
                back.append(np.argmin(tcost,axis=0))
                result=cost[t]+tcost.min(axis=0)
            path=[np.argmin(result)]
            for arr in back[::-1]:path.append(arr[path[-1]])
            off=vectors[path[::-1]]
            filt=np.hanning(23);filt/=filt.sum()
            for m in range(2):
                z=np.interp(np.arange(tn),samples,off[:,m])
                pos[:,i,m]=pts[:,i,m]+np.convolve(np.pad(z,(11,11),mode='edge'),filt,'valid')
    return pos
