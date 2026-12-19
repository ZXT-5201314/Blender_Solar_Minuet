"""Solar Minuet, Milla cut. All world positions, orbit vectors and solid radii are in kilometres."""
from flight import *
from choreo3 import skycatalog, LOOK, BODIES, LATIN
from functools import lru_cache
import datetime,csv
V4=DATA_DIR
DURATION=214.9
CREDITS=202.5
TOTAL=round(DURATION*FPS)
TRACKS=[(3,40.3,59.5),(1,59.5,75.5),(2,75.5,91.5),(4,91.5,110.7),(5,110.7,133.1),(6,133.1,155.5),(7,155.5,174.7),(8,174.7,193.9)]
T=np.arange(TOTAL)/FPS
TILT=np.deg2rad(23.4392911)
EQ=np.array([[1.,0.,0.],[0.,np.cos(TILT),-np.sin(TILT)],[0.,np.sin(TILT),np.cos(TILT)]])
# Ecliptic longitude 0 is the ascending node on the ICRF equator.
def pole(ra,dc):
    u,v=np.deg2rad((ra,dc))
    z=np.array([np.cos(u)*np.cos(v),np.sin(u)*np.cos(v),np.sin(v)])
    x=np.array([-np.sin(u),np.cos(u),0.])
    return EQ.T@np.stack([x,np.cross(z,x),z],axis=1)
# IAU J2000 north directions from PCK00011. For the five classical Uranian satellites use the orbital pole.
POLES=[(286.13,63.87),(281.0103,61.4155),(272.76,67.16),(0.,90.),(317.68143,52.8865),(268.056595,64.495303),(40.589,83.537),(257.311,-15.175),(299.36,43.46)]
ROT=np.stack([pole(*x) for x in POLES])
def orientation(j):
    return pole(77.311,15.175) if j==7 else ROT[j]
ROWS=list(csv.DictReader((V4/'moons.csv').open(encoding='utf8')))
ROWS.sort(key=lambda q:(int(q['planet']),float(q['a_km'])))
MNUM=np.array([int(r['planet']) for r in ROWS])
assert len(set(r['code'] for r in ROWS))==456 and tuple(np.bincount(MNUM))==BODIES
def fields(*keys):
    return np.array([[float(r[k] or '0') for r in ROWS] for k in keys])
MA,ME,MO,MM,MI,MN,MP,MR=fields('a_km','e','peri_deg','M_deg','i_deg','node_deg','P_days','mean_radius_km')
def epoch(s):
    y,m,day=s.split('-')
    return (datetime.datetime(int(y),int(m),1)-datetime.datetime(2000,1,1,12)).days+.5+float(day)-1.
M0=np.array([epoch(r['epoch']) for r in ROWS])
ORIENT=np.stack([np.eye(3) if r['plane']=='ecliptic' else orientation(j) if r['plane']=='equatorial' else pole(float(r['ref_ra']),float(r['ref_dec'])) for r,j in zip(ROWS,MNUM)])
def axes_ell(a,e,inc,node,peri):
    w,i,n=np.deg2rad([peri,inc,node])
    def vec(g):
        return np.stack((np.cos(g)*np.cos(n)-np.sin(g)*np.sin(n)*np.cos(i),np.cos(g)*np.sin(n)+np.sin(g)*np.cos(n)*np.cos(i),np.sin(g)*np.sin(i)),axis=-1)
    major=vec(w)*a[:,None]
    return np.stack((-e[:,None]*major,major,vec(w+pi/2)*(a*np.sqrt(1-e*e))[:,None]),axis=1)
SAT=np.einsum('mij,mkj->mki',ORIENT,axes_ell(MA,ME,MI,MN,MO))
PA,PE,PI,PL,PP,PN=TABLE[:,0,:].T
PLANES=axes_ell(PA*AU,PE,PI,PN,PP-PN)
UY=SAT[:,2]/np.linalg.norm(SAT[:,2],axis=1)[:,None]
UX=SAT[:,1]/MA[:,None]
UZ=np.cross(UX,UY)
assert np.max(abs(np.sum(UZ*ORIENT[:,:,2],axis=1)-np.cos(np.deg2rad(MI))))<2.e-12
def solve(mean,e):
    m=(mean+pi)%(2*pi)-pi
    E=m+e*np.sin(m)
    for _ in range(7):E-=(E-e*np.sin(E)-m)/(1-e*np.cos(E))
    return E
def pos(E,abc):
    return abc[:,0]+abc[:,1]*np.cos(E)[...,None]+abc[:,2]*np.sin(E)[...,None]
def localmoons(days,j):
    z=MNUM==j
    mean=np.deg2rad(MM[z])+(np.asarray(days)[...,None]-M0[z])*(2*pi/MP[z])
    E=solve(mean,ME[z])
    return pos(E,SAT[z]),E
def planets(days):
    mean=np.deg2rad(PL-PP+np.asarray(days)[...,None]*(TABLE[:,1,3]-TABLE[:,1,4])/36525.)
    E=solve(mean,PE)
    P=pos(E,PLANES)
    return np.concatenate([P[...,0:1,:]*0.,P],axis=-2),E
def norm(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/norm(x)[...,None]
def look(z,roll=0.,up=np.array([0.,0.,1.])):
    z=unit(z)
    r=unit(np.cross(up,z))
    y=np.cross(z,r)
    c=np.cos(np.deg2rad(roll))[...,None]
    s=np.sin(np.deg2rad(roll))[...,None]
    return np.stack([c*r+s*y,c*y-s*r,z],axis=-1)
def rz(x):
    x=np.asarray(x)
    c=np.cos(x);s=np.sin(x);o=c*0
    return np.stack((c,-s,o,s,c,o,o,o,o+1.),axis=-1).reshape((*c.shape,3,3))
def curve(t,knots,geometric=False):
    xs=np.array([p[0] for p in knots])
    ys=np.array([p[1] for p in knots],float)
    if geometric:ys=np.log(ys)
    h=np.diff(xs);q=np.diff(ys)/h
    m=np.zeros_like(ys)
    i=np.flatnonzero(q[:-1]*q[1:]>0.)+1
    m[i]=2*q[i-1]*q[i]/(q[i-1]+q[i])
    a=np.clip(np.searchsorted(xs,t)-1,0,len(xs)-2)
    u=np.clip((t-xs[a])/h[a],0.,1.)
    v=ys[a]+(ys[a+1]-ys[a])*(3.-2.*u)*u*u+h[a]*u*(1-u)*((1-u)*m[a]-u*m[a+1])
    return np.exp(v) if geometric else v
def gate(t,a,b,d=.65):
    return ease(t,a,a+d)*(1.-ease(t,b-d,b))

def timeline():
    speed=curve(T,[(0,.014),(5,.03),(8,1.53),(10,.86),(13,.032),(16,.05),(19,.76),(22.,23.),(25.,37.),(28.,26.),(31.,87.),(35.,89.),(39.7,73.),(40.3,66.)])
    for j,ta,tb in TRACKS:
        idx=(T>=ta)&(T<tb)
        s=(T[idx]-ta)/(tb-ta)
        sp=[0,.26,.27,1.6,.070,.56,.57,.64,.43][j]
        speed[idx]=sp+(66.-sp)*(1.-ease(s,.0,.165)+ease(s,.851,1.))
    idx=T>=193.9
    speed[idx]=curve(T[idx],[(193.9,66.),(196.,395.),(201.,480.),(202.5,0.)])
    return -4.9+np.r_[0.,np.cumsum((speed[1:]+speed[:-1])*.5/FPS)]
DAYS=timeline()
XYZ,EA=planets(DAYS)
DIR=unit(np.array([.494109,-.11099,.86232]))
DIR=DIR
SUN=(DAYS-DAYS[0])[:,None]*(1.77*AU/365.25)*DIR
def solar(t):
    y=curve(t,[(0.,82.),(8.,61.),(16.,45.),(23.,18.),(26.,-27.),(30.,-52.),(36.,-3.),(41.,22.),(180.,62.),(193.9,72.),(202.5,24.)])
    h=curve(t,[(0.,2.),(8.,24.),(16.,19.),(23.,27.),(27.,0.),(29.,-14.),(34.5,17.),(40.3,32.),(64.,19.),(83.,32.),(109.,17.),(130.,31.),(162.,22.),(193.9,33.),(202.5,12.)])
    b=curve(t,[(0.,16.),(8.,-8.),(16.,-12.),(23.,-4.),(27.,0.),(31.,50.),(34.,61.),(40.3,5.),(95.,-4.),(139.,6.),(189.,-3.),(193.9,2.),(202.5,48.)])
    return y,h,b
def shoot():
    WIDE=84.*AU
    t=T
    width=curve(t,[(0.,19200.),(4.,29200.),(5.7,94000.),(8.3,1230000.),(9.5,1220000.),(11.,364000.),(13.4,11390.),(14.9,8480.),(16.15,11200.),(18.8,1160000.),(19.35,1610000.),(21.9,AU*2.2),(23.85,AU*4.44),(27.,AU*2.85),(29.,AU*3.64),(34.8,AU*5.63),(36.6,AU*9.98),(39.9,WIDE)],True)
    yaw,h,bank=solar(t)
    fov=curve(t,[(0.,2.40),(3.8,2.82),(7.7,29.),(10.,31.),(14.,25.),(17.,31.),(20.,34.),(23.,45.),(29.,40.),(34.,35.),(40.,39.)])
    phase=np.zeros(len(t),int)
    phase[t<21.95]=3
    sx=curve(t,[(0,.241),(4.,.178),(7.35,.091),(8.7,.05),(9.81,.01),(12.,.132),(14.2,.172),(17.,.15),(19.,-.082),(22.7,.0),(28.,-.04),(34.9,.202),(39.86,.0)])
    sy=curve(t,[(0,-.036),(4.88,.01),(8.9,.013),(14.,.019),(19.,0.),(22.6,.044),(26.,0.),(34.75,.061),(39.9,.0)])
    target=np.zeros((len(t),3))
    intro=t<23.
    moon=localmoons(DAYS[intro],3)[0][:,0]
    turn=ease(t[intro],18.60,19.46)*np.minimum(1.,width[intro]/(AU*4.37))**2
    turn=np.maximum(turn,smooth(t[intro],22.34,23.0))
    target[intro]=XYZ[intro,3]*(1.-turn)[:,None]
    target[intro]+=moon*curve(t[intro],[(0,0.),(6.,0.),(8.3,.23),(9.65,.57),(11.95,1.),(17.,1.),(18.97,.29),(19.89,0.)])[:,None]
    # Begin with the Moon close to the Earth limb in projection. Camera is on the near side.
    m=unit(moon)
    pointing=look(-m,bank[intro])
    dx=curve(t[intro],[(0.,-.425),(4.,-.297),(7.4,-.32)])
    dy=curve(t[intro],[(0.,.133),(4.,.141),(6.3,.09),(7.4,.11)])
    ratio=width[intro]/norm(moon)+2.*np.tan(np.deg2rad(fov[intro]/2))
    v=unit(-m+(dx[:,None]*pointing[:,:,0]+dy[:,None]*pointing[:,:,1])*ratio[:,None])
    oldyaw=np.rad2deg(np.unwrap(np.arctan2(v[:,0],-v[:,1])))
    oldh=np.rad2deg(np.arcsin(v[:,2]))
    mix=ease(t[intro],5.46,8.29)
    yaw[intro]=oldyaw*(1.-mix)+yaw[intro]*mix
    h[intro]=oldh*(1.-mix)+h[intro]*mix
    # Moon portrait light is held on the illuminated hemisphere.
    who=np.zeros(len(t),int)
    for j,ta,tb in TRACKS:
        sel=(t>=ta)&(t<tb)
        s=(t[sel]-ta)/(tb-ta)
        who[sel]=j
        phase[sel]=j
        R=RADII[j]
        delta=tb-ta
        times=s*delta
        if j<=2:
            keys=[(0,WIDE),(.56,WIDE),(2.76,3.7*AU),(3.18,1.95*AU),(5.0,19.*R),(5.93,4.58*R),(9.56,3.95*R),(10.76,9.3*R),(12.85,1.78*AU),(13.53,4.13*AU),(15.65,WIDE),(16,WIDE)]
        elif j==3:
            keys=[(0,WIDE),(.65,WIDE),(2.46,3.84*AU),(5.05,1.55e6),(6.,1.06e6),(7.86,31900.),(9.,28200.),(12.,36200.),(13.88,1116000.),(14.75,1.51e6),(16.86,4.31*AU),(18.85,WIDE)]
        elif j==4:
            keys=[(0,WIDE),(.6,WIDE),(2.76,4.68*AU),(5.7,74000.),(6.91,34600.),(9.78,4.59*R),(11.,5.23*R),(12.89,68000.),(13.48,84500.),(16.3,4.9*AU),(18.8,WIDE)]
        elif j in (5,6):
            outer=75.e6 if j==5 else 71.e6
            inner=4.55e6 if j==5 else 3.81e6
            keys=[(0,WIDE),(.55,WIDE),(3.5,outer),(4.45,outer*.87),(6.23,inner),(7.13,.75*inner),(9.40,(5.16 if j==5 else 7.93)*R),(11.4,(4.87 if j==5 else 7.1)*R),(13.43,(6.81 if j==5 else 9.65)*R),(15.96,inner),(17.22,inner*1.22),(18.95,outer),(19.56,outer*1.32),(22.1,WIDE)]
        else:
            outer=54e6 if j==7 else 137e6
            inner=1.86e6 if j==7 else 1.42e6
            keys=[(0,WIDE),(.48,WIDE),(2.5,outer),(3.6,.86*outer),(5.42,inner),(6.3,inner*.73),(8.62,(8.7 if j==7 else 5.0)*R),(10.,(8.1 if j==7 else 4.85)*R),(11.76,(9.3 if j==7 else 6.22)*R),(13.9,inner),(14.83,inner*1.21),(16.85,outer),(18.89,WIDE)]
        w=curve(times,keys,True)
        width[sel]=w
        m=.32*s+.68*ease(s,.16,.84)
        # Track the moving body continuously across several orders of magnitude.
        blend=ease(s,.017,.365)*(1.-ease(s,.65,.984))
        to=np.clip(w/WIDE,0.,1.)
        target[sel]=XYZ[sel,j]*(1.-to**2)[:,None]
        sx[sel]=(.183-.064*m)*blend
        sy[sel]=(.015+(.52-m)*.042)*blend
        y0=yaw[sel].copy()
        az=np.rad2deg(np.unwrap(np.arctan2(XYZ[sel,j,1],XYZ[sel,j,0])))
        ab=[(),(10,65),(65,15),(15,69),(10,53),(15,49),(26,59),(61,9),(5,62)][j]
        alt=[(),(-14,6),(9,-12),(-15,21),(-21,8),(27,10),(-41,-26),(11,-17),(-14,20)][j]
        roll=[(),(10,24),(26,12),(21,-8),(33,4),(-6,15),(-11,16),(26,5),(14,-6)][j]
        yr=az-ab[0]-(ab[1]-ab[0])*m
        mid=len(yr)//2
        yr-=360*round((yr[mid]-y0[mid])/360.)
        # Turn while the field of view is broad, keep the portrait framing steady.
        mix=ease(s,.007,.388)*(1.-ease(s,.62,.991))
        yaw[sel]+=mix*(yr-yaw[sel])
        h[sel]+=mix*(alt[0]+(alt[1]-alt[0])*m-h[sel])
        bank[sel]+=mix*(roll[0]+(roll[1]-roll[0])*m-bank[sel])
        fov[sel]+=blend*(24.5-fov[sel])
    out=t>=193.9
    width[out]=curve(t[out],[(193.9,WIDE),(202.5,92*AU)],True)
    sx[out]=ease(t[out],194.4,202.4)*.168
    sy[out]=ease(t[out],194.4,202.4)*.048
    basis=rays(yaw,h,bank)
    dist=width/(2.*np.tan(np.deg2rad(fov)*.5))
    eye=basis[:,:,2]*dist[:,None]-width[:,None]*(sx[:,None]*basis[:,:,0]+sy[:,None]*basis[:,:,1])
    # Floating origin at the target makes lunar and planetary scale coexist in Blender.
    local=XYZ-target[:,None,:]
    spin=np.deg2rad(np.array([15.,-91.,180.,107.,-15.,267.,46.,92.,12.])+t[:,None]*[1.9,1.17,-1.6,4.8,5.4,7.8,4.1,-3.7,4.2])
    return dict(t=t,eye=eye,axes=basis,fov=fov,width=width,dist=dist,who=who,phase=phase,xyz=local,spin=spin,target=target,days=DAYS)
if __name__=='__main__':
    d=shoot()
    print('timeline',DAYS[0],DAYS[-1])
    print('max rotation',np.max(np.degrees(np.arccos(np.clip(((d['axes'][1:]*d['axes'][:-1]).sum((1,2))-1.)*.5,-1.,1.)))))
    for j in range(9):
        dist=norm(d['xyz'][:,j]-d['eye'])/RADII[j]
        k=np.argmin(dist)
        print(j,'min R',round(dist[k],2),T[k],'tgt width',round(d['width'][k]),'sun direction', np.round(-unit(XYZ[k,j])@d['axes'][k],3) if j else '')
    for at in [0,1,3,5,8,12,14,15.5,49,65,83,101,121,144,165,184]:
        k=round(at*FPS)
        j=d['phase'][k]
        q=(d['eye'][k]-d['xyz'][k,j])@ROT[j]
        print(at,round((.5+(np.arctan2(q[1],q[0])-d['spin'][k,j])/(2*pi))%1.,4),'ring',round(unit(q)[2],2))
