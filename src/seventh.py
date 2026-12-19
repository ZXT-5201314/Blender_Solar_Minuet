"""Solar Minuet VII. Heliocentric travelling camera, orbital surveys and satellite motion."""
import sixth as prev
from sixth import *
V7=ROOT/'v7'
DEL=OUT/'V7'
DURATION=379.7
TOTAL=round(FPS*DURATION)
T=np.arange(TOTAL)/FPS
SOL=285.2
ESC=312.4
GALAXY=326.
ANDROMEDA=348.8
CREDITS=363.7
# Give the wide satellite surveys their own bars of music.
def shift(t):
    return round(t+(10.5 if t>=191.0 else 5.5 if t>=144.0 else 0.),5)
TRACKS=[(j,shift(a),shift(b)) for j,a,b in prev.TRACKS]
PAIRS=[(j,n,shift(a),shift(b)) for j,n,a,b in prev.PAIRS]
FAMILIES={j:(shift(a),shift(b)) for j,(a,b) in prev.FAMILIES.items()}
BOOK=[(shift(t),s) for t,s in prev.BOOK]+[(144.6,'木星与群卫'),(191.7,'土星与群卫'),(207.3,'刻在我心底的名字')]
CUTS=[(a,j) for j,a,b in TRACKS[1:]]+[(SOL,0)]
BOOK=[(t if t<352.39 else t+11.3,s) for t,s in BOOK]+[(350.,'本星系群'),(357.,'仙女座星系 · M31')]
ART_DELAY=1.28
clock=T-np.clip(T-144.,0.,5.5)-np.clip(T-196.5,0.,5.)-np.clip(T-352.4,0.,11.3)
src=np.rint(clock*FPS).astype(int)
assert src[-1]==prev.TOTAL-1
pair_idx=prev.pair_idx[src]
HAS_BOARD=pair_idx>=0
FOCUS=prev.FOCUS[src]
GUIDE=prev.GUIDE[src]
BOARD=prev.BOARD[src]
DAYS=prev.DAYS[src].copy()
# All visits from Earth to Neptune are on one continuous timeline.
q=np.searchsorted(T,73.)
v=np.full(len(T),1.45)
for j,a,b in TRACKS[1:]:
    def ramp(at):return ease(T,at-1.85,at+1.85)
    v+=( {1:.28,2:.29,4:.044,5:.187,6:.185,7:.54,8:.398}[j]-v)*ramp(a)
clips=(T>=73.)&(T<SOL+7)
DAYS[clips]=prev.DAYS[q]+np.cumsum(v[clips])/FPS-v[q]/FPS
# Let the clock catch up during the solar close-up, before returning to the original galaxy take.
t0=np.searchsorted(T,SOL+2.8);t1=np.searchsorted(T,SOL+9.)
ix=slice(t0,t1)
dt=T[ix]
DAYS[ix]=curve(dt,[(T[t0-1],DAYS[t0-1]),(T[t1],DAYS[t1])])
XYZ,EA=planets(DAYS)
SUN=(DAYS-DAYS[0])[:,None]*(1.77*AU/365.25)*DIR
# Reference passes feature only the current pair, the Sun and correct nearby orbital arcs.
PASS=np.zeros(TOTAL)
HOST=np.zeros((TOTAL,2),int)
SIGN=np.ones(TOTAL)
for (i,_,c),(_,j) in zip(TRACKS,CUTS):
    z=(T>=c-3.86)&(T<=c+2.78)
    PASS[z]=ease(T[z],c-3.86,c-2.05)*(1.-ease(T[z],c+.73,c+2.78))
    HOST[z]=[i,j];SIGN[z]=-DIRECTION[j]
BRIDGE=PASS>0.
HOLD={5:(144.5,150.7),6:(191.65,197.60)}
# Parent / selected moon / group framing, in km. Far irregular satellites are retained.
SYSTEM={4:(74600.,10000.),5:(5.74e6,500000.),6:(3.89e6,500000.),7:(1.86e6,200000.),8:(1.27e6,100000.)}
WIDE={j:float(np.max(MA[MNUM==j]*(1+ME[MNUM==j]))) for j in SYSTEM}
# Allow large frames at the start of a survey, then settle on the regular satellites.
FIELDS={
 1:[(0,293000),(2.15,256000),(3.3,140000),(5.2,33300),(6.9,18700),(9.1,18400),(10.5,26700),(12.55,151000),(14.7,277000),(16,300000)],
 2:[(0,550000),(2.13,500000),(3.4,293000),(5.27,65500),(6.77,36100),(9.3,35600),(10.6,54700),(12.6,319000),(14.7,572000),(16,610000)],
 4:[(0,286000),(2.,267000),(4.8,121000),(6.6,63200),(8.98,26700),(9.86,25100),(10.56,31000),(12.75,74600),(22.35,74600),(24.51,157000),(26.86,390000),(28.8,446000)],
 5:[(0,1.51e8),(3.3,1.40e8),(9.32,1.29e8),(10.57,38400000),(12.48,5520000),(13.34,3720000),(15.81,525000),(17.55,497000),(18.9,782000),(21.5,5740000),(40.7,5740000),(42.26,9430000),(45.68,91500000),(47.1,118000000)],
 6:[(0,1.50e8),(3.3,1.38e8),(9.00,1.27e8),(10.36,34800000),(12.13,4550000),(13.16,2890000),(15.50,657000),(16.96,628000),(18.45,803000),(21.,3890000),(35.4,3890000),(37.0,8370000),(40.4,104000000),(41.8,126000000)],
 7:[(0,103000000),(3.,94000000),(4.1,69000000),(6.58,2730000),(7.26,1370000),(9.45,285000),(10.83,277000),(11.58,385000),(13.73,1860000),(22.13,1860000),(23.89,4300000),(26.66,67300000),(27.60,84900000)],
 8:[(0,240000000),(2.5,205000000),(3.77,142000000),(6.28,2070000),(7.06,1090000),(9.07,201000),(10.47,194000),(11.55,269000),(13.73,1270000),(22.13,1270000),(23.85,2920000),(26.56,70500000),(27.6,99800000)]}
def board(j,basis,p):
    # The viewing pole swings in three dimensions. Orbital elements are never sheared or amplified.
    z=UZ[INDEX[ORDER[j][0]]] if j==4 else orientation(j)[:,2]
    if z@basis[:,2]<0:z=-z
    rad=unit(basis[:,2]-z*(basis[:,2]@z))
    cross=np.cross(z,rad)
    e0,e1={4:(32.,25.),5:(17.,32.),6:(32.,21.),7:(20.,31.),8:(31.,22.)}[j]
    el=np.deg2rad(e0+(e1-e0)*p)[:,None]
    theta=np.deg2rad((1 if j in (4,5,7) else -1)*p*(19 if j in (5,6) else 12))[:,None]
    sight=(np.cos(theta)*rad+np.sin(theta)*cross)*np.cos(el)+z*np.sin(el)
    x=unit(np.cross(z,sight))
    if x[0]@basis[:,0]<0:x=-x
    y=np.cross(sight,x)
    roll0=-8. if j in (4,5,6,8) else 5.
    return np.stack([x,y,sight],axis=-1)@rz(np.deg2rad(roll0+6*p))
def prepare_view(i,j,c):
    # Search for a gentle viewing angle that separates the two bodies from the Sun.
    # Orient the local ecliptic obliquely, using unmodified heliocentric vectors.
    k=round((c-.52)*FPS)
    points=XYZ[k,[i,j,0]]/AU
    choices=np.array([(a,h,r) for a in range(-180,180,4) for h in (21,26,31,35) for r in (-10,-5,2,8)],float)
    R=rays(*choices.T)
    s=points@R
    far=np.max(norm(points))
    w0=far*(1.38 if j!=0 else 1.43)
    dx=s[:,1,0]-s[:,0,0]
    w=np.maximum(w0,np.abs(dx)*1.75)
    diff=(s[:,1]-s[:,0])/w[:,None]
    sun=(s[:,2]-.5*(s[:,0]+s[:,1]))/w[:,None]
    sign=-DIRECTION[j]
    pen=2.*(diff[:,0]-sign*.53)**2+2.7*diff[:,1]**2+1.2*sun[:,0]**2+.45*sun[:,1]**2+.35*(w/w0-1)**2
    for n in range(2 if j!=0 else 1):
        r=norm((s[:,n,:2]-s[:,2,:2])/w[:,None])
        pen+=35.*np.maximum(0.,.155-r)**2
    pen+=np.maximum(0.,abs(sun[:,1])-.145)**2*39
    pen+=np.maximum(0.,abs(sun[:,0])-.31)**2*11
    z=np.argmin(pen)
    return choices[z],w[z]*AU
def shoot():
    d0=prev.shoot()
    d={k:ar[src].copy() for k,ar in d0.items()}
    d['days']=DAYS;d['t']=T;d['xyz']=XYZ-d['target'][:,None,:]
    for j,a,b in TRACKS+[(0,SOL,SOL+7)]:
        K=np.flatnonzero((T>=max(a,73))&(T<b))
        t=T[K];u=t-a
        if j==3:
            w=curve(t,[(72.3,34000),(73.,d0['width'][K[0]]),(74.2,521000),(75.4,1240000),(78.,1570000),(80.3,1800000)],True)
            basis=d['axes'][K];fov=d['fov'][K]
            before=-d['eye'][K[0]]@basis[0]/d['width'][K[0]]
            sx=curve(t,[(73.,before[0]),(75.1,.096),(77.45,.052)])
            sy=curve(t,[(73.,before[1]),(75.7,-.015)])
        elif j==0:
            k1=round((SOL+7)*FPS)
            w=curve(u,[(0.,36800000),(2.3,26400000),(4.,11300000),(6.,4480000),(7.,d['width'][k1]),(7.3,d['width'][k1+18])],True)
            basis=d['axes'][K];fov=d['fov'][K]
            post=-d['eye'][k1]@d['axes'][k1]/d['width'][k1]
            sx=curve(u,[(0,.14),(2.6,.16),(4.,.142),(7.,post[0])])
            sy=curve(u,[(0,-.02),(3,.016),(7.,post[1])])
        else:
            w=curve(u,FIELDS[j],True)
            origA=next(aa for q,aa,bb in prev.TRACKS if q==j)
            at={1:8.5,2:8.2,4:9.3,5:11.1,6:11.1,7:9.56,8:9.39}[j]
            ka=round((origA+at)*FPS)
            kb=round((a+at+{5:5.5,6:5.0}.get(j,0))*FPS)
            yawdelta=np.arctan2(XYZ[kb,j,1],XYZ[kb,j,0])-np.arctan2(prev.XYZ[ka,j,1],prev.XYZ[ka,j,0])
            m=rz(yawdelta)
            # Match the sunlit side without turning the background star sphere.
            source=clock[K]+np.interp(t,[a,b],[-.001,.001])
            pre=rz(np.deg2rad({4:-37.,7:-45.,6:9.}.get(j,0.)))
            basis=m@prev.shot_pose(j,source,d0['axes'],origA+at)@pre
            fov=np.full(len(K),24.5)
            enter=-.093 if DIRECTION[j]==1 else .132
            land=5.88 if j in (1,2,4) else 4.65
            sx=curve(u,[(0,enter),(2.45,enter),(land,.146),(8.4,.149),(10.65,.128),(12.75,.075)])
            sy=curve(u,[(0,.008),(2.6,.009),(7.1,.02),(10.2,.012),(12.74,-.011)])
            if j in SYSTEM:
                aa,bb=FAMILIES[j]
                # Wide system shot -> planet -> moving satellite group -> local chart.
                if j in (5,6):
                    sx=curve(u,[(0,enter),(2.35,enter),(3.66,.063),(9.,.065),(12.26,.13),(16.,.155),(18.3,.14),(aa-a,.071)])
                    sy=curve(u,[(0,.006),(3.4,.0),(9.,.001),(16.,.02),(aa-a,-.011)])
                if j in (7,8):
                    sx=curve(u,[(0,enter),(2.2,enter),(3.8,.08),(8.83,.147),(11.08,.136),(aa-a,.071)])
                if j==4:
                    sx=curve(u,[(0,enter),(2.35,enter),(5.5,.141),(9.61,.151),(aa-a,.071)])
                # Keep the original orbital pole fixed and change only the line of sight.
                ref0=kb+round(.4*FPS)
                ref=basis[np.searchsorted(K,ref0-6)]
                p=smooth(t,aa,bb)
                B=board(j,ref,p)
                e=kb/FPS+.30
                use=(t>=e)&(t<aa)
                basis[use]=ro_interp(ref,B[0],smooth(t[use],e,aa))
                basis[t>=aa]=B[t>=aa]
                if j in (5,6):
                    # Slow yaw during the long outer survey. Keep the field centred on the barycentric host.
                    z=1-ease(u,.25,12.5)
                    basis=rz(np.deg2rad(z*(22 if j==5 else -22)))@basis
                fov-=22.9*gate(t,aa-1.86,bb+1.86,1.86)
                inside=(t>=aa)&(t<bb)
                w[inside]=SYSTEM[j][0];sx[inside]=.071;sy[inside]=-.011
                for m0,n,sa,sb in PAIRS:
                    if m0!=j:continue
                    select=(t>=sa)&(t<sb)
                    e=gate(t[select],sa,sb,min((sb-sa)*.455,3.5))
                    im=INDEX[n]
                    phase=solve(np.deg2rad(MM[im])+(DAYS[K[select]]-M0[im])*2*pi/MP[im],ME[im])
                    posn=SAT[im,0]+SAT[im,1]*np.cos(phase[:,None])+SAT[im,2]*np.sin(phase[:,None])
                    rel=np.einsum('ij,ijk->ik',posn,basis[select])
                    # A controlled approach along the projected planet-moon line.
                    amount={'Io':.36,'Europa':.31,'Ganymede':.255,'Callisto':.16,'Enceladus':.34,'Rhea':.285,'Titan':.175,'Titania':.205,'Triton':.19,'Phobos':.28,'Deimos':.15}[n]
                    w[select]*=1.-e*amount
                    sx[select]-=e*.255*rel[:,0]/w[select]
                    sy[select]-=e*.20*rel[:,1]/w[select]
                if j in (5,6):
                    d['spin'][K,j]=d['spin'][K,j]+np.deg2rad(np.clip(u-2.9,0,{5:5.5,6:5.}[j])*2.9)
                    if j==5:w*=1.-.23*gate(u,-1.,12.3,2.7)
        if j:
            dl=ease(t,b-5.4,b-2.05)
            sx=(1-dl)*sx+dl*.046
            sy=(1-dl)*sy
        dist=w/(2.*np.tan(np.deg2rad(fov)*.5))
        eye=basis[:,:,2]*dist[:,None]-w[:,None]*(sx[:,None]*basis[:,:,0]+sy[:,None]*basis[:,:,1])
        d['axes'][K]=basis;d['eye'][K]=eye;d['dist'][K]=dist
        d['width'][K]=w;d['fov'][K]=fov;d['target'][K]=XYZ[K,j];d['xyz'][K]=XYZ[K]-XYZ[K,j,None,:]
        d['phase'][K]=j;d['who'][K]=j
    # Continuous far background across all matching camera changes.
    ia=round(61.1*FPS);ib=round((SOL+7)*FPS)
    mid=np.arange(ia,ib)
    z=T[mid];turn=0.*z
    for t,j in CUTS:turn+=-DIRECTION[j]*4.65*gate(z,t-4.8,t+9.4,5.)
    base=ro_interp(d['axes'][ia],d['axes'][ib],ease(z,61.1,SOL+7))
    xx=np.deg2rad(turn);co=np.cos(xx);si=np.sin(xx);o=xx*0
    d['sky'][mid]=base@np.stack((co,o,si,o,o+1.,o,-si,o,co),-1).reshape((-1,3,3))
    d['skyF'][mid]=curve(z,[(61.1,d['skyF'][ia]),(70.,2910.),(154,2730.),(253,2890.),(SOL+7.,d['skyF'][ib])])
    # The second lens tracks the common position during entry and exit, so the selected dot does not jump.
    ax=d['axes'].copy();eye=d['eye'].copy();fw=d['width'].copy();fo=d['fov'].copy()
    for (i,_,c),(_,j) in zip(TRACKS,CUTS):
        K=np.flatnonzero((T>=c-3.86)&(T<=c+2.78))
        s=T[K]-c
        (yaw,h,roll),w=prepare_view(i,j,c)
        turn=ease(s,-3.86,2.78)-.5
        r=rays(yaw+8*turn,h+6*turn,roll-3.*turn)
        p=smooth(s,-2.56,1.41)
        w=w*(.89+.14*gate(s,-3.68,2.56,2.1))
        fov=20.+0.*s
        dest=XYZ[K,i]*(1.-p[:,None])+XYZ[K,j]*p[:,None]
        x=.046*(1.-p)+p*(-.093 if DIRECTION[j]==1 else .132)
        if j==5:x-=.13*gate(s,-2.54,1.47,1.12)
        y=p*.007
        # Aim a little more towards the Sun while both orbital arcs are in view.
        cover=gate(s,-2.05,1.14,1.39)
        dest=dest*(1.-cover[:,None]*.30)
        dist=w/(2.*np.tan(np.deg2rad(fov*.5)))
        eye[K]=dest-d['target'][K]+r[:,:,2]*dist[:,None]-w[:,None]*(x[:,None]*r[:,:,0]+y[:,None]*r[:,:,1])
        ax[K]=r;fw[K]=w;fo[K]=fov
    d.update(refEye=eye,refAxes=ax,refFov=fo,refWidth=fw)
    return d
if __name__=='__main__':
 d=shoot()
 print(TOTAL,TRACKS,FAMILIES)
 for i,_,c in TRACKS:
    k=round((c-.68)*FPS);j=HOST[k,1]
    m=(d['xyz'][k]-d['refEye'][k])@d['refAxes'][k]
    pts=.5+np.array([1,-16/9])*(m[:,:2]/(-m[:,2,None]))/(2*np.tan(np.deg2rad(10)))
    print(i,j,round(d['refWidth'][k]/AU,2),np.round(pts[[i,0,j]],2).ravel())
 print('wide',WIDE)
 print('max rotation in deg/s')
 for j,a,b in TRACKS:
    xx=d['axes'][(T>=max(73,a))&(T<b)]
    q=np.degrees(np.arccos(np.clip(((xx[1:]*xx[:-1]).sum((1,2))-1)*.5,-1.,1.)))*FPS
    print(j,round(q.max(),2),round(max(73,a)+q.argmax()/FPS,2))
