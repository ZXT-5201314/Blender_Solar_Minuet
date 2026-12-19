"""Blender flight choreography, in AU. Camera orientation columns are right, up, back."""
from orbits import *
DURATION=76.8
JOVE=33.1
SATURN=39.5
COMPARE=69.1
TOTAL=round(FPS*DURATION)
COUNT=round(FPS*COMPARE)
W4,H4=3840,2160
FILES=['8k_sun.jpg','8k_mercury.jpg','2k_venus_atmosphere.jpg','8k_earth_daymap.jpg','8k_mars.jpg','8k_jupiter.jpg','8k_saturn.jpg','2k_uranus.jpg','2k_neptune.jpg']
TONE=np.array([[255,202,136],[255,186,120],[248,215,156],[90,182,255],[255,128,92],[249,188,136],[242,216,170],[125,229,222],[100,146,255]])/255.
def smooth(t,a,b):
    x=np.clip((t-a)/(b-a),0.,1.)
    return x**3*(10.+x*(6.*x-15.))
def pieces(t,pts,exp=False):
    v=np.full_like(t,np.log(pts[0][1]) if exp else pts[0][1],dtype=float)
    for (t1,a),(t2,b) in zip(pts,pts[1:]):
        v+=ease(t,t1,t2)*(np.log(b/a) if exp else b-a)
    return v
def rays(theta,elevation,roll):
    az,alt,roll=np.deg2rad([theta,elevation,roll])
    xx=np.stack([np.cos(az),np.sin(az),az*0],axis=-1)
    yy=np.stack([-np.sin(az)*np.sin(alt),np.cos(az)*np.sin(alt),np.cos(alt)],axis=-1)
    zz=np.cross(xx,yy)
    s,c=np.sin(roll)[:,None],np.cos(roll)[:,None]
    return np.stack((c*xx+s*yy,-s*xx+c*yy,zz),axis=-1)
def when(t):
    dt=.03*t
    for a,b,v1,v2 in [(8.3,12.6,.03,30.),(18.4,23.,30.,6.),(31.2,33.2,6.,3.),
                       (47.,52.4,3.,307.),(56.,61.,307.,1010.)]:
        dt=dt+smooth_integral(t,a,b)*(v2-v1)
    return dt
def shoot(real=False):
    t=np.arange(COUNT)/FPS
    days=when(t)
    pos,cen,major,minor,E=ephemeris(days)
    xyz=np.concatenate([np.zeros((len(t),1,3)),pos],axis=1)
    mult=pieces(t,[(0,780),(18.5,780),(24.,238),(29.,238),(33.,505),(46.,505),(53.,940),(57.,940),(63.,2490)])
    size=mult[:,None]*RADII[None,:]/AU
    size[:,0]=pieces(t,[(0,.071),(18.4,.071),(24.,.017),(29.,.017),(33.,.069),(47.,.069),(53.,.132),(62.,.257)])
    if real: size[:,:]=RADII/AU
    yaw=pieces(t,[(0,147),(9.,72),(18.,22),(22.,-9),(27.,-36),(33.1,-66)])
    height=pieces(t,[(0,7.),(6.,13.),(13.,26.),(17.,29.),(21.,13.),(24.,2.9),(26.7,0.),(29.,-3.3),(33.1,-19.)])
    bank=pieces(t,[(0,-15.),(8.,-7.),(14.,-2.),(21.,3.),(24.,0.),(29.,0.),(33.1,7.)])
    width=np.exp(pieces(t,[(0,.078),(7.48,.15),(13.65,4.34),(18.2,4.12),(25.5,1.015),(27.9,.995),(33.1,3.97)],True))
    if real: width*=np.exp(-np.log(780.)*(1.-smooth(t,6.7,11.5)))
    focus=xyz[:,3,:]*(1.-smooth(t,10.07,13.62))[:,None]
    shift_x=pieces(t,[(0,.263),(6.9,.189),(11.55,0.)])
    shift_y=pieces(t,[(0,-.092),(7.,-.018),(10.3,0.),(13.5,.055),(17.6,.055),(24.2,.0),(29.,.0),(33.1,-.045)])
    fov=pieces(t,[(0,36.),(7.4,42.),(13.6,47.),(19.,47.),(25.,51.),(33.1,45.)])
    # The two close-ups track the actual heliocentric planet positions.
    k=(t>=JOVE)&(t<SATURN)
    z=(t[k]-JOVE)/(SATURN-JOVE)
    yaw[k]=52.-23.*z; height[k]=12.-16.*z; bank[k]=-8.+14.*z
    width[k]=size[k,5]*(2.66+2.03*ease(z,-.1,1.1))
    shift_x[k]=.214-.067*z; shift_y[k]=-.063+.102*z
    focus[k]=xyz[k,5]
    fov[k]=30.
    k=t>=SATURN
    s=t[k]
    yaw[k]=pieces(s,[(38.,74.),(47.,39.),(54.,14.),(60.,-13.),(69.1,-66.)])
    height[k]=pieces(s,[(38.2,12.),(46.4,-10.5),(53.,-25.),(56.,-22.),(59.,-5.),(61.,4.),(66.,25.),(69.1,27.)])
    bank[k]=pieces(s,[(38.,9.),(46.,-3.),(53.,-5.),(59.,0.),(65.,5.),(69.1,1.5)])
    width[k]=np.exp(pieces(s,[(38.7,3.84),(45.8,8.42),(53.4,24.7/(505.*RADII[6]/AU)),(56.7,24.1/(505.*RADII[6]/AU)),(63.2,74.5/(505.*RADII[6]/AU)),(69.1,73./(505.*RADII[6]/AU))],True))*505.*RADII[6]/AU
    if real:width[k]*=np.exp(-np.log(505.)*(1.-smooth(s,45.5,51.2)))
    shift_x[k]=pieces(s,[(39.,.193),(45.9,.114),(50.8,.0)])
    shift_y[k]=pieces(s,[(38.,.036),(46.,-.012),(53.,-.055),(56.,-.055),(59.8,0.),(64.,.052),(69.1,.054)])
    focus[k]=xyz[k,6]*(1-smooth(s,49.2,53.22))[:,None]
    fov[k]=pieces(s,[(39.,32.),(46.,38.),(52.,46.),(59.,47.),(65.,44.)])
    axes=rays(yaw,height,bank)
    distance=width/(2*np.tan(np.deg2rad(fov)*.5))
    eye=focus+axes[:,:,2]*distance[:,None]-width[:,None]*(axes[:,:,0]*shift_x[:,None]+axes[:,:,1]*shift_y[:,None])
    tilt=np.deg2rad([7.,.03,2.64,23.44,25.19,3.13,26.73,82.23,28.32])
    axis_lon=np.deg2rad([15.,0.,0.,14.,8.,8.,79.,0.,48.])
    spin=np.deg2rad(np.array([5.,37.,0.,-112.,8.,-267.,104.,48.,11.])+t[:,None]*[2.,2.,-1.,3.6,9.,7.,5.,-4.,5.])
    return dict(t=t,days=days,xyz=xyz,center=cen,major=major,minor=minor,E=E,mult=mult,
                width=width,size=size,tilt=tilt,lon=axis_lon,spin=spin,axes=axes,eye=eye,fov=fov,height=height)
def project(scene):
    v=np.einsum('fji,fik->fjk',scene['xyz']-scene['eye'][:,None,:],scene['axes'])
    d=-v[:,:,2]
    ratio=1./(2*np.tan(np.deg2rad(scene['fov'])*.5))
    pixels=1920*ratio[:,None]/np.clip(d,.0000001,None)
    return v[:,:,:2]*pixels[:,:,None]*[1,-1]+[960,540],scene['size']*pixels,d

if __name__=='__main__':
    f=shoot()
    p,r,d=project(f)
    for t in [0,4,7.5,9,10,11,11.5,12,13,15,17,19,21,22,23,24,25,26.7,28,29,30,31,32,33,33.1,36,39,39.5,43,46,48,49,50,51,52,54,56,58,59,60,61,62,64,66,68,69]:
        k=round(t*FPS)
        print(t,[(j,round(x),round(y),round(r[k,j])) for j,(x,y) in enumerate(p[k]) if -150<x<2070 and -150<y<1230 and d[k,j]>0])
    for j in range(9):
        print('nearest',j,np.min(np.linalg.norm(f['eye']-f['xyz'][:,j],axis=-1)/f['size'][:,j]))
