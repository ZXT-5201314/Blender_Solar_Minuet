"""Solar Minuet / movements, lunar portraits, galactic leg. Ecliptic J2000, km."""
import voyage as v
from voyage import *
import json
oldTRACKS=v.TRACKS
V5=ROOT/'v5'
P5=DATA_DIR/'sky'
DEL=OUT/'V5'
FPS=60
DURATION=357.9
TOTAL=round(DURATION*FPS)
SOL=274.7
ESC=301.9
GALAXY=315.5
CREDITS=341.9
T=np.arange(TOTAL)/FPS
FILES=list(FILES)
FILES[8]='neptune.jpg'
SHEETS={'Phobos':'phobos.jpg','Deimos':'deimos.jpg','Io':'io.png','Europa':'europa.jpg','Ganymede':'ganymede.jpg','Callisto':'callisto.jpg','Titan':'titan-clouds.jpg','Rhea':'rhea.jpg','Enceladus':'enceladus.jpg','Titania':'titania.jpg','Triton':'triton.jpg'}
ZH=dict(zip(SHEETS,'火卫一 火卫二 木卫一 木卫二 木卫三 木卫四 土卫六 土卫五 土卫二 天卫三 海卫一'.split()))
ORDER={4:['Phobos','Deimos'],5:['Io','Europa','Ganymede','Callisto'],6:['Enceladus','Rhea','Titan'],7:['Titania'],8:['Triton']}
INDEX={r['name']:i for i,r in enumerate(ROWS)}
TRACKS=[]
PAIRS=[]
a=61.1
progress=[(0,0),(5.5,1.45),(11.5,4.25),(14.4,7.8),(16.4,9.),(19.,12.45),(24.,13.8),(29.,14.64),(34.5,15.9),(37.9,18.86),(40.5,21.5),(42.95,23.2),(45.6,23.4),(48.3,24.22),(51.5,27.45),(54.7,31.8),(58.5,35.9),(61.1,40.3)]
for j,old,end in v.TRACKS:
 n=len(ORDER.get(j,[]))
 beat=8.4 if j in (7,8) else 4.8
 b=round(a+end-old+beat*n,4)
 TRACKS.append((j,a,b))
 if n:
    x={4:12.75,5:16.0,6:16.,7:13.73,8:13.73}[j]
    progress+=[(round(a+x-.8,3),old+x-.8),(round(a+x,3),old+x),(round(a+x+beat*n,3),old+x),(round(a+x+beat*n+.8,3),old+x+.8)]
    for ix,name in enumerate(ORDER[j]):
        PAIRS.append((j,name,round(a+x+ix*beat,3),round(a+x+ix*beat+beat,3)))
 progress.append((b,end))
 a=b
assert abs(a-SOL)<.01
progress.extend([(ESC,193.905),(GALAXY,202.46),(DURATION,202.48)])
V=curve(T,progress)
# Retain motion across the opening, and retain the full-scale Kepler geometry in each cutaway.
DAYS=np.interp(V,v.T,v.DAYS)
mark=np.searchsorted(T,SOL)
rate=curve(T[mark:],[(SOL,66),(SOL+3.8,2),(SOL+7,.065),(SOL+21,.12),(ESC-2,75),(ESC,200),(ESC+2,420),(ESC+8,810),(ESC+13,960),(GALAXY+2,110),(GALAXY+4,0.)])
DAYS[mark:]=DAYS[mark-1]+np.cumsum(rate)/FPS
pair_idx=np.full(T.shape,-1,int)
# Each insert starts at a favourable real orbital phase. A cut may advance the clock.
for j,n,a,b in PAIRS:
 i=INDEX[n]
 idx=(T>=a)&(T<b)
 pair_idx[idx]=i
 d0=DAYS[idx][0]
 test=d0+MP[i]*np.arange(150)/149.
 spin0=2*pi*(test-M0[i])/MP[i]+np.deg2rad(MM[i])
 ph=solve(spin0,ME[i])
 u=unit(SAT[i,0]+np.cos(ph)[:,None]*SAT[i,1]+np.sin(ph)[:,None]*SAT[i,2])
 light=-unit(planets(test)[0][:,j])
 co=np.sum(light*u,axis=1)
 score=np.abs(co-(.60 if j!=6 else .62))+.02*(test-d0)/MP[i]
 pos0=test[np.argmin(score)]
 elapsed=(.064 if n not in ('Io','Titan') else .082)*MP[i]
 DAYS[T>=b]+=pos0-d0+elapsed
 DAYS[idx]=pos0+elapsed*(T[idx]-a)/(b-a)
XYZ,EA=planets(DAYS)
SUN=(DAYS-DAYS[0])[:,None]*(1.77*AU/365.25)*DIR
def portraits(D):
 for j,n,a,b in PAIRS:
    i=INDEX[n]
    ix=pair_idx==i
    ts=(T[ix]-a)/(b-a)
    t=ts*.5+.5*ease(ts,0,1)
    rel=localmoons(DAYS[ix],j)[0][:,np.flatnonzero(MNUM==j).tolist().index(i)]
    u=unit(rel);r=norm(rel)
    light=-unit(XYZ[ix,j])
    side=unit(light-u*(u*light).sum(1)[:,None])
    # The eye moves round the moon's outer hemisphere. Solve for both projected centres.
    spin=np.deg2rad((48 if j==6 else -43 if n in ('Europa','Deimos','Titania','Triton') else 37)+t*32)
    if n in ('Titania','Triton'):
        spin=np.deg2rad(12.-24.*t)
        side=np.broadcast_to(UZ[i],u.shape)
    p=np.cos(spin)[:,None]*side+np.sin(spin)[:,None]*np.cross(u,side)
    f=np.maximum(.78,((.084 if j==6 else .107 if j!=7 else .092)+.010*t)*r/RADII[j])
    mfrac=(.124+.045*t) if n not in ('Ganymede','Titan','Phobos','Titania') else (.169-.040*t)
    east=.246-.038*t
    west=.231+.009*t
    l=np.sqrt(f*f+east*east)*MR[i]/mfrac
    beta=np.arctan(east/f)
    angle=np.arctan(west/f)+np.arcsin((west*np.cos(beta)+f*np.sin(beta))*(l/r)/np.sqrt(f*f+west**2))
    z=np.cos(angle)[:,None]*u+np.sin(angle)[:,None]*p
    x=np.sin(angle)[:,None]*u-np.cos(angle)[:,None]*p
    y=np.cross(z,x)
    tilt=np.deg2rad(16.-9.*t)
    xs=x*np.cos(tilt)[:,None]-y*np.sin(tilt)[:,None]
    ys=x*np.sin(tilt)[:,None]+y*np.cos(tilt)[:,None]
    # Incline the pair baseline so the lower left stays free for typography.
    D['axes'][ix]=np.stack([xs,ys,z],axis=2)
    D['target'][ix]=XYZ[ix,j]+rel
    D['eye'][ix]=l[:,None]*(np.cos(beta)[:,None]*z-np.sin(beta)[:,None]*x)
    D['width'][ix]=l/f;D['dist'][ix]=l
    D['fov'][ix]=np.rad2deg(2*np.arctan(.5/f))
    D['xyz'][ix]=XYZ[ix]-D['target'][ix,None,:]
    D['phase'][ix]=j
 return D
def skycatalog():
 from choreo3 import skycatalog as old
 _,lines,signs=old()
 a=json.loads((P5/'stars.json').read_bytes())['features']
 raw=np.array([[*r['geometry']['coordinates'],r['properties']['mag'],float(r['properties']['bv'] or .55)] for r in a],float)
 ra,de,mg,col=raw.T
 ra=np.deg2rad(ra);de=np.deg2rad(de)
 return np.column_stack((np.cos(de)*np.cos(ra),np.cos(de)*np.sin(ra),np.sin(de),np.minimum(2.9,10.**(-.167*(mg-3.5))),np.clip(.32+col*.46,0.,1.))).astype('f4'),lines,signs
BOOK=[(0,'我们的母星'),(14.2,'地月系'),(19.2,'月球'),(30.5,'八月十五'),(43.5,'Session 01 · 太阳系小步舞曲'),(52.0,'黄道面'),(55.,'随太阳前行'),(SOL,'太阳'),(ESC,'太阳系的航迹'),(GALAXY,'猎户支臂'),(325.9,'银河系'),(CREDITS,'制作者 Milla')]
for j,a,b in TRACKS:BOOK.append((a,NAMES[j]+' · '+LATIN[j]))
for j,n,a,b in PAIRS:BOOK.append((a,ZH[n]+' · '+n))
BOOK=[(p,txt) for p,txt in BOOK]
def solar(t):
    y=curve(t,[(0.,82.),(8.,61.),(16.,45.),(23.,18.),(26.,-27.),(30.,-52.),(36.,-3.),(41.,22.),(180.,62.),(193.9,72.),(202.5,24.)])
    h=curve(t,[(0.,2.),(8.,24.),(16.,19.),(23.,27.),(27.,0.),(29.,-14.),(34.5,17.),(40.3,32.),(64.,19.),(83.,32.),(109.,17.),(130.,31.),(162.,22.),(193.9,33.),(202.5,12.)])
    b=curve(t,[(0.,16.),(8.,-8.),(16.,-12.),(23.,-4.),(27.,0.),(31.,50.),(34.,61.),(40.3,5.),(95.,-4.),(139.,6.),(189.,-3.),(193.9,2.),(202.5,48.)])
    return y,h,b
def shoot():
    WIDE=84.*AU
    t=V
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
    for j,ta,tb in oldTRACKS:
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
    out=T>=SOL
    q=T[out]-SOL
    wide=84*AU
    width[out]=curve(q,[(0,wide),(1.,wide),(3.87,3.61*AU),(5.75,12.7e6),(7.3,3.32e6),(12.,2.92e6),(15.4,2.64e6),(18.6,2.85e6),(20.27,3.91e6),(22.1,24.e6),(23.47,2.74*AU),(25.3,25*AU),(26.8,wide),(34.,103*AU),(38.9,128*AU),(40.8,218*AU),(43.,1290*AU),(46.,9000*AU)],True)
    sx[out]=curve(q,[(0,0),(4.2,.023),(7.6,.171),(15.8,.19),(20.,.140),(25.99,0.),(35.6,.162),(39.3,.132),(43.,0.)])
    sy[out]=curve(q,[(0,0),(8.,.025),(19.,-.028),(25.99,0.),(33.6,.048),(43.,0.)])
    yaw[out]=curve(q,[(0,72.),(6.,87.),(19.,142.),(26.,181.),(32.,214.),(38.6,257.),(42.8,283.),(46.,291.)])
    h[out]=curve(q,[(0,33.),(6.,13.),(18.,-17.),(28.,5.),(37.,33.),(43.,19.),(46.,14.)])
    bank[out]=curve(q,[(0,2.),(11.,-12.),(24.,-4.),(28.,9.),(36.,49.),(42.,72.),(46.,74.)])
    fov[out]=curve(q,[(0.,39.),(7.,22.),(19.,23.),(27.,37.),(40.,50.),(46.,53.)])
    wide_open=gate(T,40.5,51.35,2.6)
    width=np.exp(np.log(width)*(1.-wide_open)+np.log(wide)*wide_open)
    h+=wide_open*(29.-h)
    sx*=1.-wide_open
    sy*=1.-wide_open
    # Ease the Earth and Moon over longer reading holds.
    sx+=gate(T,0.,12.,4.)*.015
    # Slow film plates leave the orbit motion unquantized.
    basis=rays(yaw,h,bank)
    dist=width/(2.*np.tan(np.deg2rad(fov)*.5))
    eye=basis[:,:,2]*dist[:,None]-width[:,None]*(sx[:,None]*basis[:,:,0]+sy[:,None]*basis[:,:,1])
    # Floating origin at the target makes lunar and planetary scale coexist in Blender.
    local=XYZ-target[:,None,:]
    spin=np.deg2rad(np.array([15.,-91.,180.,107.,-15.,267.,46.,92.,12.])+(V+np.minimum(50.,np.maximum(T-SOL,0.))*.49)[:,None]*[1.9,1.17,-1.6,4.8,5.4,7.8,4.1,-3.7,4.2])
    return portraits(dict(t=T,eye=eye,axes=basis,fov=fov,width=width,dist=dist,who=who,phase=phase,xyz=local,spin=spin,target=target,days=DAYS))
