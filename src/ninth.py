from eighth import *
import eighth as previous
V9=ROOT/'v9'
DEL=OUT/'V9'
PORTRAIT=442.6
DURATION=598.
TOTAL=int(FPS*DURATION)
T=np.arange(TOTAL)/FPS
def extend(v):
    return np.concatenate((v,np.repeat(v[-1:],TOTAL-previous.TOTAL,axis=0)))
for field in ('CLOCK','pair_idx','HAS_BOARD','FOCUS','BOARD','GUIDE','PASS','HOST','BRIDGE'):
    globals()[field]=extend(getattr(previous,field))
DAYS=extend(previous.DAYS)
# Brake smoothly into the last full-system tableau. One common clock for every moving body.
i=round(393.*FPS);j=round(394.33*FPS);a=DAYS[i]
b=3229.95;u=np.linspace(0.,1.,j-i+1);v0=(DAYS[i]-DAYS[i-1])*(j-i);v1=.72*(j-i)/FPS
DAYS[i:j+1]=a+u*u*(3.-2.*u)*(b-a)+u*(1.-u)*(v0*(1.-u)-v1*u)
x=T[j:]-T[j]
q=np.maximum(0.,T[j:]-402.22)
def ramp(u,r):
    w=np.clip(u/r,0.,1.)
    return r*(w**3-.5*w**4)+np.maximum(0.,u-r)
DAYS[j:]=b+.72*x+630.*(ramp(q,5.91)-ramp(np.maximum(q-6.07,0.),3.0))
DAYS[T>=412.]=DAYS[round(412.*FPS)]
XYZ,EA=planets(DAYS)
SUN=(DAYS-DAYS[0])[:,None]*(1.77*AU/365.25)*DIR
# In this one graphic view, rescale whole orbits so that eccentricity, planes and true anomaly survive.
AMPL=gate(T,392.46,405.62,1.94)
MULTIPLIER=1.+AMPL[:,None]*(PA[-1]*np.log1p(PA/3.65)/np.log1p(PA[-1]/3.65)/PA-1.)
WANDER=XYZ.copy()
WANDER[:,1:]*=MULTIPLIER[:,:,None]
JUNCTIONS=(442.6,461.3,480.2,499.,518.8,536.,553.8)
PAGES=['片尾曲 · Fly Me to the Moon','配乐','美术与制作','卫星与轨道','星图与纹理','小步舞曲','晚安，地球']
ENDPAGE=574.6
BOOK=[(t,('Chapter 01 · 太阳系小步舞曲' if t==43.5 else 'See You Space Cowboy' if t==CREDITS else '群星同舞' if t==394.4 else s)) for t,s in BOOK if t<499.6]+list(zip(JUNCTIONS,PAGES))+[(ENDPAGE,'制作与来源')]
def shoot():
    src=previous.shoot()
    d={n:extend(v) for n,v in src.items()}
    d['days']=DAYS;d['t']=T;d['xyz']=XYZ-d['target'][:,None,:]
    h=np.where((T>=391.69)&(T<=408.37))[0]
    t=T[h]
    a=ease(t,391.69,394.36)*(1.-ease(t,402.27,408.37))
    n=ease(t,392.3,406.55)
    r=np.radians(181.+21.3*n)
    up=np.radians(10.9+14.3*n)
    p=np.stack((np.cos(r),np.sin(r),0*r),axis=-1)
    v=np.stack((np.sin(r)*np.cos(up),-np.cos(r)*np.cos(up),np.sin(up)),axis=-1)
    b=np.stack((p,np.cross(v,p),v),axis=-1)@rz(np.deg2rad(-5.1+10.6*n))
    old=d['axes'][h].copy()
    axes=axes_unit(old*(1.-a[:,None,None])+b*a[:,None,None])
    w0=d['width'][h]
    goal=(68.98+2.15*n)*AU
    w=np.exp((1.-a)*np.log(w0)+a*np.log(goal))
    fov=(1.-a)*d['fov'][h]+a*19.
    pos=-np.einsum('ki,kij->kj',d['eye'][h],old)/w0[:,None]
    px=pos[:,0]*(1.-a)+a*(-.012+.026*n)
    py=pos[:,1]*(1.-a)+a*(.057-.053*n)
    dist=w/(2.*np.tan(np.deg2rad(.5*fov)))
    d['eye'][h]=dist[:,None]*axes[:,:,2]-w[:,None]*(px[:,None]*axes[:,:,0]+py[:,None]*axes[:,:,1])
    d['axes'][h]=axes;d['width'][h]=w;d['fov'][h]=fov;d['dist'][h]=dist
    sky0=src['sky'][round(394.4*FPS)]
    ss=ease(t,392.2,395.3)*(1.-ease(t,402.88,409.05-1.))
    d['sky'][h]=axes_unit(d['sky'][h]*(1.-ss[:,None,None])+(sky0@rz(.11*n))*ss[:,None,None])
    return d

CARDS=('C0','C1','C2','C4','C5','C6','C3')
WINDOWS=[(a+1.7,b-1.5,1.56) for a,b in zip(JUNCTIONS,JUNCTIONS[1:]+(ENDPAGE,))]
ROLLNAMES=['00_Farewell','01_Milla','02_Music','03_Art','04_Orbit','05_Stars','06_Minuet','07_Goodnight','08_Credits']
CLEAN_END=576.4
