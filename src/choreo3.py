"""Solar Minuet. Times in seconds, ecliptic lengths in AU. JPL period ratios for the planets."""
import flight as previous
from flight import *
import csv
from functools import lru_cache
DURATION=121.9
COMPARE=110.7
COUNT=round(COMPARE*FPS)
TOTAL=round(DURATION*FPS)
DRIFT=28.3
PORTRAIT=40.3
WIDE=91.5
TIMES=[DRIFT,PORTRAIT,45.1,49.9,56.3,62.7,70.7,78.7,85.1,WIDE]
LATIN='Sun Mercury Venus Earth Mars Jupiter Saturn Uranus Neptune'.split()
BODIES=(0,0,0,1,2,115,293,29,16)
BOOK=[(0,'序曲 · 地球晨昏线'),(13.9,'内行星'),(21.4,'穿过黄道面'),(DRIFT,'随太阳前行'),*[(TIMES[i],NAMES[i]+'  '+LATIN[i]) for i in range(1,9)],(WIDE,'八大行星'),(100.6,'外行星尾迹'),(COMPARE,'尾声 · 片尾与等比半径')]
# Approximate direction of Galactic rotation in J2000 ecliptic coordinates.
FLOW=np.array([.494109,-.11099,.86232])
FLOW/=np.linalg.norm(FLOW)
def shot(t):
    if t<DRIFT:return -1
    if t>=WIDE:return 9 if t<COMPARE else 10
    return int(np.searchsorted(TIMES,t,side='right'))-1
def clock(t):
    # Continuous ephemeris clock across cuts with a local slow-motion portrait section.
    t=np.asarray(t,float)
    u=pieces(t,[(0.,0.),(1.,0.)])
    u=t+4.2*ease(t,18.3,28.3)
    inner=previous.when(np.minimum(u,32.5))
    inner+=95.*np.clip(t-DRIFT,0.,PORTRAIT-DRIFT)
    inner+=.038*np.clip(t-PORTRAIT,0.,WIDE-PORTRAIT)
    outer=np.maximum(t-WIDE,0.)
    return inner+outer*378.+smooth_integral(outer,2.,7.)*187.
def flow(t):
    t=np.asarray(t,float)
    x=1.85*95./365.25
    # Common offset for every planet. A reduced pitch preserves visible orbital loops.
    inner=(smooth_integral(t,DRIFT,DRIFT+2.4)-smooth_integral(t,PORTRAIT-1.4,PORTRAIT))*x
    outer=smooth_integral(t,97.5,101.3)*3.65
    return (inner+outer)[...,None]*FLOW
def shoot(real=False):
    v=previous.shoot(real)
    t=np.arange(COUNT,dtype=float)/FPS
    days=clock(t)
    p,c,a,b,E=ephemeris(days)
    xyz=np.concatenate([np.zeros((len(t),1,3)),p],axis=1)
    offset=flow(t) if not real else np.zeros_like(p[:,0])
    mult=pieces(t,[(0,780),(18.5,780),(22.7,238),(25.3,238),(30.,825),(40.3,825),(45.,625),(57.,590),(62.7,300),(91.,300),(91.5,1030),(97.,1030),(101.8,2320),(107.,2630)])
    size=mult[:,None]*RADII[None,:]/AU
    size[:,0]=pieces(t,[(0,.071),(18.1,.071),(22.,.017),(25.,.017),(30.,.094),(90.,.094),(92.,.154),(102.,.333)])
    if real:size[:]=RADII/AU
    old=t+4.2*ease(t,18.3,28.3)
    get=lambda name:np.interp(old,v['t'],v[name])
    fov,width=get('fov'),get('width')
    yaw=pieces(old,[(0,147),(9.,72),(18.,22),(22.,-9),(27.,-36),(33.1,-66)])
    elev=get('height')
    bank=pieces(old,[(0,-15.),(8.,-7.),(14.,-2.),(21.,3.),(24.,0.),(29.,0.),(33.1,7.)])
    focus=xyz[:,3,:]*(1.-smooth(old,10.07,13.62))[:,None]
    sx=pieces(old,[(0,.263),(6.9,.189),(11.55,0.)])
    sy=pieces(old,[(0,-.092),(7.,-.018),(10.3,0.),(13.5,.055),(17.6,.055),(24.2,.0),(29.,.0),(33.1,-.045)])
    # Opening shot and dolly have an exact linear common scale for all heliocentric distances.
    k=t<DRIFT
    size[k]=np.stack([np.interp(old[k],v['t'],col) for col in v['size'].T],axis=1)
    k=(t>=DRIFT)&(t<PORTRAIT)
    x=(t[k]-DRIFT)/(PORTRAIT-DRIFT)
    drift=ease(x,0.,.72)
    yaw[k]=-66.+82.*ease(x,-.01,1.19)
    elev[k]=-19.+54.*ease(x,0.,1.3)
    bank[k]=7.+54.*drift-13.*ease(x,.72,1.28)
    sx[k]=-.086*ease(x,.0,.24)+.326*ease(x,.19,1.06)
    sy[k]=-.045+.082*drift
    width[k]=3.97+1.79*ease(x,-.01,1.)-.70*ease(x,.0,.27)
    fov[k]=45.-12.*drift
    if not real:
        size[k,0]=.065+.044*drift
    tilt=v['tilt'].copy()
    lon=v['lon'].copy()
    spin=np.deg2rad(np.array([5.,37.,0.,-112.,8.,-267.,104.,48.,11.])+t[:,None]*[2.,2.,-1.,3.6,9.,7.,5.,-4.,5.])
    # Optical track: target offset, framing in radii, oblique viewing direction, roll and surface phase.
    pose=[
      None,
      (3.65,4.92,.157,.144, 21.,54., -12.,-1., 15., 25.,  28., 49.),
      (4.96,3.53,.139,.164, 53.,19., 4.,-9.,  27.,11., -31.,-33.),
      (5.78,7.54,.167,.122, 24.,54., -13., 13., 12.,-10., 70., 64.),
      (4.50,6.93,.177,.136, 22.,47., -17.,-2., 26.,13., 185.,60.),
      (4.64,8.76,.181,.116, 19.,53.,  14.,-8., -9.,12., 231.,84.),
      (6.82,10.65,.135,.089, 22.,50., -10.,-26., -5.,13., -144., 49.),
      (8.12,7.04,.136,.129, 48.,19.,  6.,-9.,  25., 6.,16.,-72.),
      (5.47,7.61,.153,.122, 21.,53., -7.,13., 17., -4.,84., 74.)]
    for j in range(1,9):
        k=(t>=TIMES[j])&(t<TIMES[j+1])
        s=(t[k]-TIMES[j])/(TIMES[j+1]-TIMES[j])
        m=.38*s+.62*ease(s,-.06,1.06)
        w0,w1,x0,x1,u0,u1,h0,h1,r0,r1,b0,b1=pose[j]
        focus[k]=xyz[k,j]
        width[k]=size[k,j]*(w0+(w1-w0)*m)
        az=np.degrees(np.unwrap(np.arctan2(xyz[k,j,1],xyz[k,j,0])))
        yaw[k]=az-u0-(u1-u0)*m
        elev[k]=h0+(h1-h0)*m
        bank[k]=r0+(r1-r0)*m
        sx[k]=x0+(x1-x0)*m
        sy[k]=.012+.022*np.sin((s-.5)*pi*(-1)**j)
        fov[k]=24. if j in (3,5,6,7,8) else 29.
        spin[k,j]=np.deg2rad(az+b0+b1*s)
    k=t>=WIDE
    u=t[k]-WIDE
    # Two scales of the same solar motion, with the camera rising out of the ecliptic again.
    yaw[k]=pieces(u,[(-3.,-28.),(6.,-81.),(14.,-40.),(22.,21.)])
    elev[k]=pieces(u,[(-1.,-22.),(3.,-7.),(8.,26.),(13.,32.),(21.,12.)])
    bank[k]=pieces(u,[(-3.,-12.),(5.,5.),(9.,3.),(17.5,55.),(21.,57.)])
    sx[k]=pieces(u,[(0.,-.016),(6.,0.),(10.,-.092),(19.2,.173)])
    sy[k]=pieces(u,[(0.,-.02),(3.,0.),(8.,.025),(14.,.0),(20.,.039)])
    width[k]=np.exp(pieces(u,[(-2.,18.),(1.5,26.),(8.7,73.),(12.,73.),(20.,89.)],True))
    fov[k]=pieces(u,[(0.,47.),(10.,43.),(19.2,37.)])
    axes=rays(yaw,elev,bank)
    distance=width/(2*np.tan(np.deg2rad(fov)*.5))
    eye=focus+axes[:,:,2]*distance[:,None]-width[:,None]*(axes[:,:,0]*sx[:,None]+axes[:,:,1]*sy[:,None])
    return dict(t=t,days=days,xyz=xyz+offset[:,None,:],center=c+offset[:,None,:],major=a,minor=b,E=E,mult=mult,
                width=width,size=size,tilt=tilt,lon=lon,spin=spin,axes=axes,eye=eye+offset,fov=fov,height=elev,sun=offset)
def helix(section):
    start,stop=(DRIFT,PORTRAIT) if section==0 else (97.5,COMPARE)
    t=np.arange(round(FPS*start),round(FPS*stop)+1)/FPS
    xyz=ephemeris(clock(t))[0]
    xyz=np.concatenate([np.zeros((len(t),1,3)),xyz],axis=1)
    return t,xyz+flow(t)[:,None,:]
def visibility(j):
    common=[]
    if j<=4:common.append((0 if j==3 else 9.2,PORTRAIT))
    if j:common.append((TIMES[j],TIMES[j+1]))
    common.append((WIDE,COMPARE))
    return common
def drops(j):
    return [(9.62,DRIFT+2.85),(WIDE,101.8)] if j<=4 else [(WIDE,101.8)]
def basis(x,y):
    a,b=x,y
    return np.array([[np.cos(a)*np.cos(b),-np.sin(a),np.cos(a)*np.sin(b)],[np.sin(a)*np.cos(b),np.cos(a),np.sin(a)*np.sin(b)],[-np.sin(b),0.,np.cos(b)]])

# Nominal art diameters and tones for heroes. The remaining irregulars are pinpoints.
LOOK={'Moon':(.239,'e6ded2'),'Phobos':(.092,'d1ae94'),'Deimos':(.066,'f1d1b7'),
      'Io':(.082,'ffd887'),'Europa':(.071,'e9ecf4'),'Ganymede':(.111,'d1bfaa'),'Callisto':(.097,'a99988'),
      'Amalthea':(.022,'c88664'),'Thebe':(.013,'cdab87'),
      'Mimas':(.039,'dedee7'),'Enceladus':(.049,'ebf5ff'),'Tethys':(.06,'d0d9e0'),'Dione':(.067,'f7f5e5'),
      'Rhea':(.082,'d5d2cb'),'Titan':(.137,'ffc177'),'Iapetus':(.068,'dbcfc1'),'Hyperion':(.027,'d6bc93'),
      'Ariel':(.058,'e3eaf4'),'Umbriel':(.049,'aca6a6'),'Titania':(.077,'d3d6d8'),'Oberon':(.069,'d3ccc9'),
      'Miranda':(.039,'b1bacc'),'Puck':(.017,'aaa29e'),'Triton':(.113,'eedacf'),'Proteus':(.038,'b3a5a4'),
      'Nereid':(.023,'d2c6bc'),'Larissa':(.014,'a7adba')}
@lru_cache(maxsize=1)
def catalogue():
    rows=list(csv.DictReader((DATA_DIR/'base_moons.csv').open(encoding='utf8')))
    indexes=np.array([int(r['planet']) for r in rows])
    assert len(set(r['code'] for r in rows))==456
    assert tuple(np.bincount(indexes,minlength=9))==BODIES
    return rows
def moons(d,j):
    start,stop=TIMES[j],TIMES[j+1]
    section=slice(round(start*FPS),round(stop*FPS))
    u=(d['t'][section]-start)[:,None]
    rows=[r for r in catalogue() if int(r['planet'])==j]
    names=[r['name'] for r in rows]
    a,e,om,m0,inc,node,period=np.array([[float(r[k]) for k in ('a_km','e','peri_deg','M_deg','i_deg','node_deg','P_days')] for r in rows]).T
    A=a/RADII[j]
    D={3:2.30,4:1.86,5:1.91,6:2.86,7:1.66,8:2.13}[j]
    first={3:384400.,4:9375.,5:421800.,6:186000.,7:129870.,8:354800.}[j]
    B=D+np.log(a/first)*{3:.1,4:.91,5:.85,6:.89,7:.80,8:.59}[j]
    if j==6:
        B=np.where(A<2.44,A,np.where(a<186000,2.44+.42*(a-142000)/44000,B))
    if j==7:
        B=np.where(a<52000,A,2.054+.47*np.log(a/52000.))
    B=np.maximum(B,1.22+np.log(np.maximum(1.,A))*.1)
    B=np.maximum(B,1.13/(1-e))
    R=np.array([LOOK.get(n,(.0034 if x<39 else .0026,'c8c6bb'))[0] for n,x in zip(names,A)])
    tint=np.array([list(bytes.fromhex(LOOK.get(n,(.0,'bcbfc9'))[1])) for n in names])/255.
    plane=basis(d['lon'][j],d['tilt'][j])
    if j==7:plane=plane@np.diag([1.,-1.,-1.])
    orient=np.stack([np.eye(3) if r['plane']=='ecliptic' else plane for r in rows])
    omega,mean,i,N=np.radians([om,m0,inc,node])
    def column(g):
        return np.einsum('mij,mj->mi',orient,np.stack([np.cos(g)*np.cos(N)-np.sin(g)*np.sin(N)*np.cos(i),np.cos(g)*np.sin(N)+np.sin(g)*np.cos(N)*np.cos(i),np.sin(g)*np.sin(i)],axis=-1))
    ax=column(omega)
    ay=column(omega+pi*.5)
    baseP={3:27.32,4:.3187,5:1.76,6:1.37,7:2.52,8:5.88}[j]
    stretch={3:7.4,4:5.02,5:5.12,6:5.96,7:7.05,8:8.60}[j]
    cycle=np.maximum(3.58,stretch*(period/baseP)**.44)
    # Phase selected for a visible transit or emergence within the shot.
    phases={'Moon':.40,'Phobos':.55,'Deimos':.19,'Io':.56,'Europa':.123,'Ganymede':.82,'Callisto':-.19,
            'Mimas':.81,'Enceladus':.38,'Dione':.07,'Tethys':.65,'Titan':.58,'Rhea':.94,'Iapetus':-.12,
            'Titania':.81,'Ariel':.175,'Oberon':-.12,'Miranda':.245,'Triton':.56,'Proteus':.89}
    for m,n in enumerate(names):
        if n not in phases:continue
        at=phases[n]*(stop-start)
        back=d['axes'][section][round(np.clip(at*FPS,0,len(u)-1)),:,2]
        mean[m]=np.arctan2(back@ay[m],back@ax[m])-2*pi*at/cycle[m]
    M=mean+2*pi*u/cycle
    E=M.copy()
    for _ in range(9): E-=(E-e*np.sin(E)-M)/(1.-e*np.cos(E))
    assert np.max(abs(E-e*np.sin(E)-M))<1.e-6
    position=((np.cos(E)-e)*B)[:,:,None]*ax+((np.sin(E)*np.sqrt(1.-e*e))*B)[:,:,None]*ay
    return dict(section=section,offset=position,names=names,rad=R,tint=tint,ax=ax,ay=ay,E=E,period=period,radius=B,rows=rows)
def skycatalog():
    import json
    assets=DATA_DIR/'sky'
    def direction(coords):
        ra,dc=np.deg2rad(np.asarray(coords).T[:2])
        return np.array([np.cos(dc)*np.cos(ra),np.cos(dc)*np.sin(ra),np.sin(dc)]).T
    stars=None
    traces=[]
    patterns=json.loads((assets/'lines.json').read_text(encoding='utf-8'))['features']
    for f in patterns:
        for poly in f['geometry']['coordinates']:
            pts=direction(poly)
            for a,b in zip(pts,pts[1:]):
                if np.linalg.norm(a-b)>.00001:traces.append([*a,*b])
    return stars,np.array(traces,dtype='f4'),len({r['id'] for r in patterns})
if __name__=='__main__':
    d=shoot()
    for j in range(3,9):
        mo=moons(d,j)
        print(j,mo['offset'].shape,np.min(np.linalg.norm(mo['offset'],axis=-1)-mo['rad']),mo['period'].min())
    print('stars',[(s.shape if hasattr(s,'shape') else s) for s in skycatalog()])
