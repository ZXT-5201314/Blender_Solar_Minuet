"""JPL Solar System Dynamics, Approximate Positions of the Planets, table 1.
Epoch J2000.0, rates per Julian century. Earth uses Earth-Moon barycenter.
"""
from pathlib import Path
import numpy as np
from math import pi
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
DATA_DIR = BASE/'data'
OUT = BASE/'build'
FPS = 50
MAIN = 42
END = 50
W, H = 1920, 1080
AU = 149597870.7
NAMES = '太阳 水星 金星 地球 火星 木星 土星 天王星 海王星'.split()
MAPS = 'sun mercury venus_atmosphere earth_daymap mars jupiter saturn uranus neptune'.split()
RADII = np.array([695700.,2439.4,6051.8,6371.0084,3389.50,69911.,58232.,25362.,24622.])
PALETTE = ['ffc478','ddd2c5','ffc989','73ccff','fa8c68','ffc698','f1d0a1','80e4e4','81a5ff']
RGB = np.array([list(bytes.fromhex(c)) for c in PALETTE])/255.
# a, e, I, L, longitude of perihelion, longitude of ascending node
# https://ssd.jpl.nasa.gov/planets/approx_pos.html
TABLE = np.array([
    [0.38709927,0.20563593,7.00497902,252.2503235,77.45779628,48.33076593],
    [3.7e-7,0.00001906,-0.00594749,149472.67411175,0.16047689,-0.12534081],
    [0.72333566,0.00677672,3.39467605,181.9790995,131.60246718,76.67984255],
    [0.0000039,-0.00004107,-0.0007889,58517.81538729,0.00268329,-0.27769418],
    [1.00000261,0.01671123,-0.00001531,100.46457166,102.93768193,0],
    [0.00000562,-0.00004392,-0.01294668,35999.37244981,0.32327364,0],
    [1.52371034,0.0933941,1.84969142,-4.55343205,-23.94362959,49.55953891],
    [0.00001847,0.00007882,-0.00813131,19140.30268499,0.44441088,-0.29257343],
    [5.202887,0.04838624,1.30439695,34.39644051,14.72847983,100.47390909],
    [-0.00011607,-0.00013253,-0.00183714,3034.74612775,0.21252668,0.20469106],
    [9.53667594,0.05386179,2.48599187,49.95424423,92.59887831,113.66242448],
    [-0.0012506,-0.00050991,0.00193609,1222.49362201,-0.41897216,-0.28867794],
    [19.18916464,0.04725744,0.77263783,313.23810451,170.9542763,74.01692503],
    [-0.00196176,-0.00004397,-0.00242939,428.48202785,0.40805281,0.04240589],
    [30.06992276,0.00859048,1.77004347,-55.12002969,44.96476227,131.78422574],
    [0.00026291,0.00005105,0.00035372,218.45945325,-0.32241464,-0.00508664]
]).reshape(8,2,6)

def ephemeris(days):
    base = TABLE[:,0,:] + np.asarray(days).reshape(-1,1,1)/36525*TABLE[:,1,:]
    a,e = base[...,0],base[...,1]
    inc,L,peri,node = np.moveaxis(np.deg2rad(base[...,2:]),-1,0)
    M=(L-peri+pi)%(2*pi)-pi
    E=M+e*np.sin(M)
    for _ in range(6):
        E -= (E-e*np.sin(E)-M)/(1-e*np.cos(E))
    assert np.max(np.abs(E-e*np.sin(E)-M)) < 1e-12
    omega=peri-node
    co,so,cn,sn,ci,si=np.cos(omega),np.sin(omega),np.cos(node),np.sin(node),np.cos(inc),np.sin(inc)
    p=np.stack([co*cn-so*sn*ci, co*sn+so*cn*ci, so*si],axis=-1)
    q=np.stack([-so*cn-co*sn*ci,-so*sn+co*cn*ci,co*si],axis=-1)
    b=a*np.sqrt(1-e*e)
    center=-(a*e)[...,None]*p
    major=a[...,None]*p
    minor=b[...,None]*q
    pos=center+np.cos(E)[...,None]*major+np.sin(E)[...,None]*minor
    return pos, center, major, minor, E

def ease(t,start,stop):
    z=np.clip((t-start)/(stop-start),0.,1.)
    return z*z*(3.-2.*z)

def smooth_integral(t,a,b):
    z=np.clip((t-a)/(b-a),0.,1.)
    return (b-a)*(z**3-.5*z**4)+np.maximum(0.,t-b)

def date_at(t):
    days=.056*t
    for a,b,v1,v2 in [(4.2,8.2,.056,35.),(18.4,22.3,35.,320.),(29.,33.,320.,1060.)]:
        days=days+(v2-v1)*smooth_integral(t,a,b)
    return days

def view(t,xyz):
    outer=ease(t,16.4,22.1)
    wide=ease(t,27.2,32.8)
    lift=ease(t,0.,3.4)
    zoom=ease(t,2.7,7.65)
    width=(.185+.058*lift)*np.exp(np.log(4.04/.243)*zoom+np.log(22.85/4.04)*outer+np.log(69.6/22.85)*wide)
    width*=1-.05*ease(t,8,16.4)+.05*outer-.032*ease(t,33,42)
    theta=np.deg2rad(67.-31*ease(t,0,15.4)-30*ease(t,15.4,29.3)-28*ease(t,29.3,42))
    elev=np.deg2rad(16.+20*ease(t,1.5,8.4)-12*ease(t,8.4,16.4)+11*ease(t,16.4,23)-10*ease(t,23,29)+8*ease(t,29,34)-2*ease(t,34,42))
    right=np.stack((np.cos(theta),np.sin(theta),0*t),axis=-1)
    up=np.stack((-np.sin(theta)*np.sin(elev),np.cos(theta)*np.sin(elev),np.cos(elev)),axis=-1)
    back=np.cross(right,up)
    axes=np.stack([right,up,back],axis=-1)
    focus=xyz[:,2,:]*(1-ease(t,5.18,7.6))[:,None]-right*(width*(.193*(1-ease(t,3.0,5.85))))[:,None]
    # Every planet uses the same magnification in each frame.
    s=ease(width,4.0,10.2)
    mult=(1-s)*1090.+s*(width*.0197/(RADII[5]/AU))
    size=mult[:,None]*(RADII[None,:]/AU)
    size[:,0]=.101+.044*outer+.074*wide
    return focus,axes,width,size,mult

# Align the eight planets in a separate size comparison in a plane normal to the camera.
LINE_X = np.array([0,116.,272.,428.,584.,837.,1280.,1602.,1805.])
LINE_R = RADII*(154./RADII[5])
def film():
    time=np.arange(FPS*MAIN)/FPS
    days=date_at(time)
    pos,c,u,v,E=ephemeris(days)
    f,axes,width,size,mult=view(time,pos)
    xyz=np.concatenate((np.zeros((len(time),1,3)),pos),axis=1)
    # Axes and prime meridians are pictorial. Spin is slowed to remain legible.
    tilts=[7.,.03,2.64,23.44,25.19,3.13,26.73,82.23,28.32]
    rotation=np.deg2rad(np.array([5.,37.,0.,-122.,8.,175.,104.,48.,11.])+time[:,None]*[2.,2.,-1.,14.,11.,16.,14.,-9.,11.])
    return dict(days=days,xyz=xyz,center=c,major=u,minor=v,E=E,focus=f,axes=axes,width=width,size=size,mult=mult,tilt=np.deg2rad(tilts),spin=rotation)
if __name__=='__main__':
    d=film()
    for t in [0,3,4,5,5.5,6,6.5,7,9,12,17,19,20,21,22,27,29,32,36,39,41.9]:
        i=int(t*FPS)
        p=(d['xyz'][i]-d['focus'][i])@d['axes'][i]*W/d['width'][i]
        p[:,:2]=p[:,:2]*[1,-1]+[W/2,H/2]
        print(t,'width',round(d['width'][i],2),'year',round(2000+d['days'][i]/365.25,2),[(j,round(x),round(y)) for j,(x,y,z) in enumerate(p) if -50<x<1970 and -50<y<1130])
