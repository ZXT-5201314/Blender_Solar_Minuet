"""Solar Minuet • Extended end titles. Preserve the camera rail and survey every outer family twice."""
from seventh import *
import seventh as cut
V8=ROOT/'v8'
DEL=OUT/'V8'
DURATION=523.
TOTAL=round(FPS*DURATION)
T=np.arange(TOTAL)/FPS
# Monotonic reparameterization. Keep each inner moon chart, short heliocentric link and music attack intact.
BARS=[(144.4,150.2,4.4),(182.4,184.32,8.8),
      (191.66,196.9,4.4),(224.2,226.11,8.8),
      (233.,234.1,10.6),(252.7,253.72,8.8),
      (260.6,261.7,10.6),(280.4,281.32,8.8),
      (291.,302.3,16.8)]
def outtime(x):
    y=x
    for a,b,s in BARS:
        u=np.clip((x-a)/(b-a),0.,1.)
        y=y+s*u*u*(3.-2*u)
    return y
def edit(t):return round(float(outtime(t)),6)
def shift(t):return edit(cut.shift(t))
SOL=edit(cut.SOL)
ESC=edit(cut.ESC)
GALAXY=edit(cut.GALAXY)
CREDITS=edit(352.4)
TRACKS=[(j,edit(a),edit(b)) for j,a,b in cut.TRACKS]
PAIRS=[(j,n,edit(a),edit(b)) for j,n,a,b in cut.PAIRS]
FAMILIES={j:(edit(a),edit(b)) for j,(a,b) in cut.FAMILIES.items()}
CUTS=[(a,j) for j,a,b in TRACKS[1:]]+[(SOL,0)]
HOLD={j:(round(a+3.48,3),edit({5:150.22,6:197.08,7:234.15,8:261.75}[j])) for j,a,b in TRACKS if j>=5}
ECHO={j:(round(FAMILIES[j][1]+3.38,3),round(b-3.89,3)) for j,a,b in TRACKS if j>=5}
BOOK=[(edit(t),s) for t,s in cut.BOOK if t<349 and t not in (144.6,191.7,207.3)]
BOOK+=[(207.3,'刻在我心底的名字'),(CREDITS,'片尾 · Milla'),(499.6,'制作与来源')]
for j in HOLD:
    BOOK.extend([(HOLD[j][0],NAMES[j]+'与群卫'),(ECHO[j][0],NAMES[j]+' · 群卫远眺')])
lo=np.zeros(len(T));hi=np.full(len(T),cut.T[-1])
for _ in range(43):
    mid=.5*(hi+lo)
    advance=outtime(mid)<T
    lo[advance]=mid[advance];hi[~advance]=mid[~advance]
CLOCK=np.minimum((lo+hi)/2,352.4)
sam=np.round(CLOCK*FPS,8)
ia=np.floor(sam).astype(int)
ib=ia+1
near=np.rint(sam).astype(int)
def sample(a):
    if a.dtype.kind!='f':return a[near]
    t=(sam-ia).reshape((-1,)+(1,)*(a.ndim-1))
    return a[ia]*(1.-t)+t*a[ib]
pair_idx=sample(cut.pair_idx)
HAS_BOARD=pair_idx>=0
FOCUS=sample(cut.FOCUS)
GUIDE=sample(cut.GUIDE)
BOARD=sample(cut.BOARD)
DAYS=sample(cut.DAYS)
XYZ,EA=planets(DAYS)
SUN=(DAYS-DAYS[0])[:,None]*(1.77*AU/365.25)*DIR
PASS=sample(cut.PASS);HOST=sample(cut.HOST);BRIDGE=PASS>0.
def axes_unit(m):
    n=unit(m[:,:,2]);r=unit(np.cross(m[:,:,1],n))
    return np.stack((r,np.cross(n,r),n),axis=2)
def safe_width(j,rot,fov,x,y):
    # Bound all eccentric orbits analytically, including perspective, for each orientation.
    curves=SAT[MNUM==j]
    f=.5/np.tan(np.deg2rad(.5*fov))
    limit=np.zeros(len(f))
    for axis,offset,lim in [(0,x,.414),(1,y,.447*9/16)]:
        for sign in (1,-1):
            direction=sign*rot[:,:,axis]+(lim/f)[:,None]*rot[:,:,2]
            support=direction@curves.reshape((-1,3)).T
            p=support.reshape((len(rot),-1,3))
            maximum=np.max(p[:,:,0]+np.hypot(p[:,:,1],p[:,:,2]),axis=1)
            limit=np.maximum(limit,maximum/(lim-sign*offset))
    # smooth minor changes when the outermost orbit changes
    win=np.hanning(85);win/=win.sum()
    return np.convolve(np.pad(limit,(42,42),mode='edge'),win,'valid')*1.017
def shoot():
    ref=cut.shoot()
    d={q:sample(v) for q,v in ref.items()}
    d['days']=DAYS;d['t']=T
    for s in ['axes','sky','refAxes']:d[s]=axes_unit(d[s])
    d['xyz']=XYZ-d['target'][:,None,:]
    for j,a,b in TRACKS:
        if j not in HOLD:continue
        for back,(left,right) in enumerate((HOLD[j],ECHO[j])):
            start=FAMILIES[j][1]+.05 if back else a+1.99
            stop=b-2.04 if back else right+(1.76 if j in (5,6) else 1.31)
            K=np.flatnonzero((T>=start)&(T<=stop))
            t=T[K]
            p=ease(t,start,stop)
            z=ease(t,start,left)*(1.-ease(t,right,stop))
            base=d['axes'][K]
            w=d['width'][K]
            fov=d['fov'][K]
            pos=-np.einsum('ki,kij->kj',d['eye'][K],base)/w[:,None]
            ix=pos[:,0];iy=pos[:,1]
            # Inbound and departing shots reveal opposite edges of the same three-dimensional family.
            az=({5:-1,6:1,7:1,8:-1}[j])*(-1 if back else 1)
            zturn=az*(12.+15.*p if back else -23.+25.*p)
            if back:
                # Stay on the outgoing orientation until completely dissolved.
                zturn*=ease(t,start,left+.48)
            else:zturn*=z
            B=rz(np.deg2rad(zturn))@base@rz(np.deg2rad(az*(1 if not back else -1)*(p-.5)*9.*z))
            u=ease(t,left-1.,right+.7)
            x=.003+.012*u if back else .052+.01*u
            y=.011*(u-.53)
            target=safe_width(j,B,fov,x,y)
            target*=1.03+.026*np.cos(u*np.pi)
            # Maintain a smooth log-scale ramp while the regular moons recede.
            if back:
                q=ease(t,start,left)
                w_board=SYSTEM[j][0]
                w=np.exp((1.-q)*np.log(w_board)+q*np.log(target))
                ix=.071*(1.-q)+x*q;iy=-.011*(1.-q)+y*q
            else:
                w=np.exp((1.-z)*np.log(w)+z*np.log(target))
                ix=ix*(1.-z)+x*z;iy=iy*(1.-z)+y*z
            dist=w/(2.*np.tan(np.deg2rad(fov*.5)))
            d['eye'][K]=B[:,:,2]*dist[:,None]-w[:,None]*(ix[:,None]*B[:,:,0]+iy[:,None]*B[:,:,1])
            d['dist'][K]=dist;d['axes'][K]=B;d['width'][K]=w
            d['target'][K]=XYZ[K,j];d['xyz'][K]=XYZ[K]-XYZ[K,j,None,:]
        if j in (7,8):
            # Spend the whole approach on the scale change. Cosine acceleration and braking,
            # near-constant optical flow in between. No last-second push into the limb.
            left=HOLD[j][1]; right=left+5.18
            K=np.flatnonzero((T>=left)&(T<=right))
            w0=d['width'][K].copy()
            u=np.linspace(0.,1.,len(K))
            rise=.161; fall=.207
            speed=(.5-.5*np.cos(pi*np.clip(u/rise,0.,1.)))*(.5-.5*np.cos(pi*np.clip((1.-u)/fall,0.,1.)))
            walk=np.cumsum(speed); walk/=walk[-1]
            w=np.exp(np.log(w0[0])*(1.-walk)+np.log(w0[-1])*walk)
            d['eye'][K]*=(w/w0)[:,None];d['dist'][K]*=w/w0;d['width'][K]=w
    # A little extra surface travel during the solar portrait, and no temporal repeats on the photosphere.
    d['spin'][:,0]+=.022*np.clip(T-CLOCK-(SOL-cut.SOL),0.,16.8)
    return d
if __name__=='__main__':
 d=shoot()
 print('track',TRACKS,'sun',SOL,'escape',ESC,'gal',GALAXY,'end',CREDITS,'frames',TOTAL)
 print('in',HOLD,'out',ECHO)
 print(PAIRS)
 for j in HOLD:
    for l,r in [HOLD[j],ECHO[j]]:
        m=(T>l-.4)&(T<r+.4)
        print(j,l,r,round(r-l,2),'sec',np.round(d['width'][m][::120]/1e6,1))
 assert np.isfinite(d['eye']).all() and np.max(abs(d['axes'].transpose(0,2,1)@d['axes']-np.eye(3)))<1.e-6
