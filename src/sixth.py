"""Solar Minuet VI. Short local tracking shots, continuous satellite-system clocks."""
import movement6 as prior
from movement6 import *
V6=ROOT/'v6'
DEL=OUT/'V6'
NUM={3:1,1:2,2:3,4:4,5:5,6:6,7:7,8:8,0:0,-1:1}
# widths and scale bars in km, using the same units as the vectors in SAT
SYSTEM={4:(66000.,10000.),5:(5.22e6,500000.),6:(3.55e6,500000.),7:(1.67e6,200000.),8:(1.087e6,100000.)}
FAMILIES={j:(min(a for q,n,a,b in PAIRS if j==q),max(b for q,n,a,b in PAIRS if j==q)) for j in SYSTEM}
LABELS={j:list(v) for j,v in ORDER.items()}
LABELS[7]=['Ariel','Umbriel','Titania','Oberon']
LABELS[8]=['Proteus','Triton']
ZH={**ZH,'Ariel':'天卫一','Umbriel':'天卫二','Oberon':'天卫四','Proteus':'海卫八'}
# Each shot has a single continuous dynamical clock. No independent re-phasing for a moon.
DAYS=prior.DAYS.copy()
for j,a,b in TRACKS:
 if j==3:
    ix=(T>=73.6)&(T<b)
    DAYS[ix]=prior.DAYS[round(73.6*FPS)]+1.45*(T[ix]-73.6)
 else:
    ix=(T>=a)&(T<b)
    anchor=a+10.
    vday={1:.26,2:.27,4:.047,5:.244,6:.244,7:.55,8:.426}[j]
    DAYS[ix]=prior.DAYS[round(anchor*FPS)]+(T[ix]-anchor)*vday
ix=(T>=SOL)&(T<SOL+7.)
DAYS[ix]=prior.DAYS[round((SOL+7)*FPS)]+.065*(T[ix]-SOL-7.)
XYZ,EA=planets(DAYS)
SUN=(DAYS-DAYS[0])[:,None]*(1.77*AU/365.25)*DIR
HAS_BOARD=pair_idx>=0
FOCUS=np.zeros(TOTAL)
for j,n,a,b in PAIRS:
 # allow for non-frame-aligned in and out times
 FOCUS+=gate(T,a,b,.38)
# Keep the paper steady throughout each family, including between accents.
BOARD=np.zeros(TOTAL)
GUIDE=np.zeros(TOTAL)
for j,(a,b) in FAMILIES.items():
 BOARD+=gate(T,a-.02,b+.02,.45)
 GUIDE+=gate(T,a-1.12,b+1.20,1.10)
# The planet's location shifts once through each edit. Same sky exposure on both sides.
# sign = apparent screen direction. Black nameplate is on the opposite side to incoming planet.
DIRECTION={1:1,2:-1,4:1,5:-1,6:1,7:-1,8:1,0:-1}
CUTS=[(a,j) for j,a,b in TRACKS[1:]]+[(SOL,0)]
# Widths keyed in km at the target. Each end stays in its own planetary neighbourhood.
FIELDS={
 1:[(0,174000),(1.2,160000),(3.12,81400),(5.96,11200),(9.52,9750),(11.2,13500),(14.58,151000),(16,177000)],
 2:[(0,332000),(1.5,280000),(2.9,166000),(5.95,27700),(9.45,24100),(10.99,34900),(14.68,311000),(16,367000)],
 4:[(0,193000),(2.1,140000),(5.1,69000),(7.1,33400),(9.6,15600),(10.5,17700),(12.75,66000),(22.35,66000),(24.9,99000),(28.8,422000)],
 5:[(0,78800000),(2.84,76900000),(4.22,66500000),(6.67,4110000),(7.3,3360000),(9.64,354000),(11.66,342000),(13.4,491000),(16,5220000),(35.2,5220000),(36.7,6570000),(39.93,65500000),(41.6,76500000)],
 6:[(0,75500000),(2.96,73600000),(4.28,64100000),(6.55,3630000),(7.26,2880000),(9.74,463000),(11.54,415000),(13.2,565000),(16,3550000),(30.4,3550000),(32.01,5020000),(35.23,64100000),(36.8,75300000)],
 7:[(0,61100000),(2.47,55100000),(3.49,45900000),(5.91,1650000),(6.58,1240000),(8.77,217000),(10.44,202000),(11.46,246000),(13.73,1670000),(22.13,1670000),(23.6,2550000),(26.7,46600000),(27.6,56600000)],
 8:[(0,147000000),(2.61,135000000),(3.48,120000000),(5.76,1440000),(6.21,1070000),(8.85,122000),(10.1,119000),(11.53,165000),(13.73,1087000),(22.13,1087000),(24.17,2400000),(26.81,44200000),(27.6,53200000)]
}
def ro_interp(a,b,x):
    """Shortest-arc rigid turn, never interpolate camera components separately."""
    r=a.T@b
    angle=np.arccos(np.clip((np.trace(r)-1.)/2.,-1.,1.))
    if angle<1.e-7:return np.broadcast_to(a,(len(x),3,3))
    k=(r-r.T)/(2.*np.sin(angle))
    phi=angle*x[:,None,None]
    return a@(np.eye(3)+np.sin(phi)*k+(1.-np.cos(phi))*(k@k))
def board_axes(j,pose):
    # Choose the side of the actual equatorial plane nearest the portrait camera.
    polar=UZ[INDEX[ORDER[j][0]]] if j in (4,5) else orientation(j)[:,2]
    if polar@pose[:,2]<0:polar=-polar
    side=unit(pose[:,2]-polar*(pose[:,2]@polar))
    a=np.deg2rad({4:26,5:26,6:28,7:29,8:26}[j])
    z=polar*np.sin(a)+side*np.cos(a)
    x=unit(np.cross(polar,z))
    if x@pose[:,0]<0:x=-x
    y=np.cross(z,x)
    return np.stack([x,y,z],axis=1)@rz(np.deg2rad({4:-7,5:-7,6:-6,7:-8,8:-5}[j]))
def shot_pose(j,t,old,anchor):
    # Copy the limb lighting from the previous cut, with a gently coasting camera.
    s=np.asarray(t)
    p=old[round(anchor*FPS)]
    y=np.degrees(np.arctan2(p[0,2],-p[1,2]))
    h=np.degrees(np.arcsin(np.clip(p[2,2],-1,1)))
    r=np.degrees(np.arctan2(p[2,0],p[2,1]))
    # Carry most of the roll into the establishing angle, so the sky never spins to square a map.
    r+= {5:-7.,6:-27.,7:72.,8:-20.}.get(j,0.)
    direction=1 if j in (2,7) else -1
    u=np.minimum(t,anchor+.42)-anchor
    u=np.maximum(u,-6.)
    basis=rays(y+direction*u*3.0,h+1.36*u,r+.9*u)
    if j in FAMILIES:
        a,b=FAMILIES[j]
        edge=anchor+.42
        x=t>=edge
        base=rays(np.array([y+direction*.42*3]),np.array([h+1.36*.42]),np.array([r+.9*.42]))[0]
        dest=board_axes(j,base)
        basis[x]=ro_interp(base,dest,smooth(t[x],edge,a-.06))
    else:
        v=np.maximum(t-anchor-.42,0.)
        basis=basis@rz(np.deg2rad(direction*.54*v))
    return basis
def shoot():
    d=prior.shoot()
    d['days']=DAYS
    old=d['axes'].copy()
    k0=round(61.1*FPS);k1=round((SOL+7)*FPS)
    for j,a,b in TRACKS+[(0,SOL,SOL+7)]:
        sel=(T>=a)&(T<b)
        t=T[sel];u=t-a
        K=np.where(sel)[0]
        n=len(K)
        if j==3:
            # Only the first arrival after the solar prologue travels from a system-wide view.
            sel=(T>=73.)&(T<b)
            t=T[sel];K=np.flatnonzero(sel);u=t-a;n=len(t)
            w=curve(t,[(72.3,34000),(73.,d['width'][K[0]]),(74.2,563000),(75.2,1240000),(77.,1400000),(80.3,1860000)],True)
            basis=old[K[0]]@rz(np.deg2rad((t-73.)*.68))
            fov=curve(t,[(73.,d['fov'][K[0]]),(75.8,19.),(80.3,18.)])
            before=-d['eye'][K[0]]@old[K[0]]/d['width'][K[0]]
            sx=curve(t,[(73.,before[0]),(75.,.098),(77.4,.055)])
            sy=curve(t,[(73.,before[1]),(76.,-.013)])
        elif j==0:
            w=curve(u,[(0.,28700000),(2.,23100000),(4.,10800000),(6.,3930000),(7.,d['width'][k1]),(7.4,d['width'][k1+24])],True)
            basis=old[sel]
            fov=d['fov'][sel]
            post=-d['eye'][k1]@old[k1]/d['width'][k1]
            sx=curve(u,[(0,.31),(2.4,.156),(5.,.137),(7.,post[0])])
            sy=curve(u,[(0,-.013),(4.,.007),(7.,post[1])])
        else:
            w=curve(u,FIELDS[j],True)
            anchor=a+{1:8.5,2:8.2,4:9.53,5:11.1,6:11.1,7:9.56,8:9.39}[j]
            basis=shot_pose(j,t,old,anchor)
            out=1. if j in (1,2) else 0.
            # Long lens into a locked orthographic projection during the satellite survey.
            fov=np.full(n,24.5)
            if j in FAMILIES:
                aa,bb=FAMILIES[j]
                fov-=22.9*gate(t,aa-1.88,bb+2.15,1.86)
            incoming=.31*(-DIRECTION[j])
            landing=-.114 if DIRECTION[j]==1 else .137
            arrive=4.95 if j in (1,2,4) else 3.89 if j in (5,6) else 3.77
            # Normalized horizontal and vertical positions on the optical image.
            sx=curve(u,[(0,incoming),(1.64,landing),(arrive,.154),(9.3,.159),(10.75,.141),(12.73 if j==4 else 13.7 if j in (7,8) else 15.88,.085)])
            sy=curve(u,[(0.,.004),(2.,.012),(6.5,.024),(9.89,.011),(12.73 if j==4 else 13.71 if j in (7,8) else 15.88,-.018)])
            if j in (1,2):
                sx=curve(u,[(0,incoming),(1.79,landing),(5.4,.159),(8.1,.15),(11.2,.134),(13.63,.084)])
                sy=curve(u,[(0,-.017),(3,.02),(7,.012),(11.,-.008),(13.,-.02)])
        if j:
            side=DIRECTION[dict((k,v) for k,v in CUTS)[b]]
            m=smooth(t,b-3.24,b+.85)
            sx=sx+(side*.39-sx)*m
            sy=sy+(.012-sy)*m
        if j in SYSTEM:
            pa,pb=FAMILIES[j]
            inside=(t>=pa)&(t<pb)
            w[inside]=SYSTEM[j][0]
            sx[inside]=.085;sy[inside]=-.018
        dist=w/(2.*np.tan(np.deg2rad(fov)*.5))
        eye=basis[:,:,2]*dist[:,None]-w[:,None]*(sx[:,None]*basis[:,:,0]+sy[:,None]*basis[:,:,1])
        d['axes'][sel]=basis;d['eye'][sel]=eye;d['dist'][sel]=dist
        d['width'][sel]=w;d['fov'][sel]=fov
        d['target'][sel]=XYZ[sel,j];d['xyz'][sel]=XYZ[sel]-XYZ[sel,j,None,:]
        d['phase'][sel]=j;d['who'][sel]=j
        if j in SYSTEM:
            # Preserve spin across the old editorial stops.
            st=d['spin'][:,j]
            pa,pb=FAMILIES[j]
            st[sel]+=np.deg2rad({4:3.6,5:5.7,6:4.5,7:-3.,8:3.4}[j])*np.clip(t-pa,0.,pb-pa)
    # Separate star exposure: maintain orientation continuity between matching edits.
    sky=d['axes'].copy()
    skyF=np.minimum(W*.5/np.tan(.5*np.deg2rad(d['fov'])),W*1.58)
    a=61.1;b=SOL+7.
    q=np.arange(k0,k1)
    shift=np.zeros(len(q))
    for c,j in CUTS:shift+=DIRECTION[j]*3.8*gate(T[q],c-3.,c+9.,3.3)
    r=ro_interp(old[k0],old[k1],ease(T[q],a,b))
    dx=np.deg2rad(shift)
    ones=np.ones(len(dx));z=dx*0;cx=np.cos(dx);ss=np.sin(dx)
    rot=np.stack((cx,z,ss,z,ones,z,-ss,z,cx),axis=-1).reshape((-1,3,3))
    sky[q]=r@rot
    skyF[q]=curve(T[q],[(a,skyF[k0]),(68,2910.),(154,2730.),(246,2890.),(b,skyF[k1])])
    d['sky']=sky;d['skyF']=skyF
    return d
if __name__=='__main__':
    d=shoot()
    for j,(aa,bb) in FAMILIES.items():
        idx=np.flatnonzero((T>=aa)&(T<bb))
        print(j,aa,bb,len(idx),np.ptp(d['width'][idx]),np.max(abs(d['axes'][idx]-d['axes'][idx[0]])),np.ptp(np.diff(DAYS[idx])))
    print('continuity',np.max(abs(np.linalg.det(d['axes'])-1)))
    print('max frame field in AU between planets',np.max(d['width'][(T>73)&(T<274)])/AU)
    print('rotations')
    for j,a,b in TRACKS:
        xx=d['axes'][(T>=max(73,a))&(T<b)]
        print(j,np.max(np.degrees(np.arccos(np.clip(((xx[1:]*xx[:-1]).sum((1,2))-1)*.5,-1.,1.))))*60)
