"""Draw numeric Gaia EDR3 cell populations as a spherical cloud of light.
No panorama, sky image sampler, artificial star coordinates or screen-space noise stars.
The separately rendered XHIP layer supplies point positions, magnitudes & B-V.
"""
import numpy as np
from pathlib import Path
def points(fine):
    step=1 if fine else 4
    path=Path(__file__).resolve().parents[1]/'data'/'sky'/'gaia'
    y,x=np.indices((512//step,512//step))*step+(step+1)*.5
    for face in range(12):
        data=(path/f'Npix{face}.fits').read_bytes()
        header=data[:2880].decode('ascii')
        def get(key):
            j=header.index(key)
            return float(header[j+10:j+30])
        dx=x-get('CRPIX1');dy=y-get('CRPIX2')
        X=-(dx+dy)*(45./512.);Y=(dx-dy)*(45./512.)
        assert np.max(abs(Y))<=90.
        sigma=np.where(abs(Y)<=45.,1.,2.-abs(Y)/45.)
        z=np.where(abs(Y)<=45.,Y/67.5,np.sign(Y)*(1.-sigma*sigma/3.))
        center=np.floor(X/90.)*90.+45.
        phi=np.deg2rad(center+(X-center)/sigma)
        r=np.sqrt(1.-z*z)
        n=np.frombuffer(data[2880:2880+1048576],dtype='>f4').reshape(512,512).astype('f4')
        if step>1:n=n.reshape(512//step,step,512//step,step).mean((1,3))
        assert np.isfinite(n).all() and n.min()>=0
        yield np.stack([r*np.cos(phi),r*np.sin(phi),z,n],-1).reshape(-1,4).astype('f4')
V="""#version 330
uniform vec2 resolution;
uniform float focal,spread,level;
uniform mat3 basis;
in vec3 direction;
in float density;
out float edge;
out vec3 power;
void main(){
 vec3 q=basis*direction;
 float z=-q.z;
 if(z<.04 || any(greaterThan(abs(q.xy)*focal,(resolution*.5+160.)*z))){
     gl_Position=vec4(2.,2.,2.,1.);gl_PointSize=1.;power=vec3(0.);edge=1.;return;
 }
 float w=spread*focal/(z*sqrt(z));
 gl_PointSize=ceil(w*5.);
 edge=gl_PointSize/w;
 float d=pow(max(density/8500.,0.),.67);
 power=level*(vec3(.005,.008,.017)+d*vec3(.118,.142,.199))*.159;
 gl_Position=vec4(2.*focal*q.xy/resolution,z-.002,z);
}"""
F="""#version 330
in float edge;
in vec3 power;
out vec4 frag;
void main(){
 vec2 p=(gl_PointCoord-.5)*edge;
 frag=vec4(power*exp(-.5*dot(p,p)),0.);
}"""
def install(ctx,gl,Pass):
    cache={}
    def draw(s,fs,level,fine=False):
        if fine not in cache:
            data=np.concatenate(list(points(fine)))
            cache[fine]=Pass(F,V,[(ctx.buffer(data.tobytes()),'3f 1f','direction','density')])
            print('Gaia count bins',len(data),'fine',fine,flush=True)
        shader=cache[fine]
        shader.set(basis=s.T,focal=fs,level=float(level),spread=.002 if fine else .008)
        shader.va.render(gl.POINTS)
    return draw
def farewell_view(gal,dt):
    lon=np.deg2rad(22.-.027*dt)
    tilt=np.deg2rad(29.)
    fwd=gal.T@np.array([np.cos(lon),np.sin(lon),0.])
    side=gal.T@np.array([np.sin(lon),-np.cos(lon),0.])
    up=np.cross(side,fwd)
    return np.stack([side*np.cos(tilt)-up*np.sin(tilt),side*np.sin(tilt)+up*np.cos(tilt),-fwd],axis=1)
