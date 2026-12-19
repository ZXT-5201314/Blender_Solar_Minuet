"""Original Milky Way map. Coordinates in 50,000 ly; reference orbit at ~26,000 ly."""
from tenth import *
from light5 import preamble,noise
def flock(seed=27):
 rng=np.random.default_rng(seed)
 out=[]
 for kind,n in enumerate((175000,131000,98500,35000,21500,13000)):
    r=.085+1.22*rng.beta(1.96,2.53,n); hue=rng.random(n)
    if kind==1:r=.08+1.15*rng.beta(1.66,2.14,n)
    a=np.log(r/.52)*3.74+.57+(np.pi*.5)*rng.integers(4,size=n)
    a+=.060*np.sin(19.*r)+.035*np.cos(17.*a)
    a+=rng.normal(0.,(.063 if kind==0 else .14),n)/r
    if kind==1:a+=rng.uniform(-1.,1.,n)
    if kind==3: # stellar nurseries
        sizes=350
        rr=rng.uniform(.23,.94,sizes)
        zz=np.log(rr/.52)*3.74+.57+np.pi*.5*rng.integers(4,size=sizes)+rng.normal(0.,.106,sizes)
        r=rr.repeat(n//sizes)+rng.normal(0.,.009,n); a=zz.repeat(n//sizes)+rng.normal(0.,.014,n)
        hue=np.repeat(rng.random(sizes),n//sizes)
    if kind==4:
        a=rng.normal(0.,.36,n)
        r=.52*np.exp(a/3.55)+rng.normal(0,.019,n)
    x=r*np.cos(a);y=r*np.sin(a);z=rng.normal(0.,.010 if kind in (0,3,4) else .021,n)
    if kind==2:
        x,y,z=rng.normal(0.,1.,(3,n))*np.array([.161,.068,.048])[:,None]
        x,y=x*.9-y*.436,y*.9+x*.436
    if kind==5:
        x,y,z=rng.normal(0.,1.,(3,n))*np.array([.67,.67,.16])[:,None]
    col=np.array([[.63,.79,1.],[.97,.72,.52],[1.,.736,.418],[.91,.41,.45],[.64,.82,1.],[.78,.72,.62]])[kind]
    rgb=np.outer(1.-hue,col)+np.outer(hue,([.42,.64,1.] if kind==3 else [1.,.95,.87]))
    v=rng.random(n)
    m=(.024+.12*v**4+.56*v**160)*[1.,.86,.93,1.06,1.13,1.1][kind]
    out.append(np.column_stack((x,y,z,rgb*m[:,None],.44+.62*v**21)))
 return np.vstack(out).astype('f4')
def camera():
 q=T-GALAXY
 w=curve(q,[(-1.,.006),(1.2,.024),(3.,.124),(5.8,.53),(8.,1.27),(12.,2.71),(16.,2.87),(22.,3.09),(26.4,3.72)],True)
 # Solar position at t0 lies in the short segment between adjacent main arms.
 yaw=curve(q,[(-1.,-29.),(3.,-6.),(10.,27.),(18.,49.),(26.4,74.)])
 alt=curve(q,[(-1.,8.),(4.,16.),(9.,42.),(15.,57.),(21.,46.),(26.4,31.)])
 bank=curve(q,[(-1.,24.),(4.,10.),(11.,-10.),(23.,3.),(26.4,9.)])
 basis=rays(yaw,alt,bank)
 angle=curve(q,[(-1.,0.),(7.,0.),(11.,-.32),(14.,-1.38),(18.,-3.48),(22.,-5.64),(24.,-2.*pi),(27.,-2.*pi)])
 amount=1.-ease(q,2.5,11.)
 target=amount[:,None]*np.array([.52,0.,0.])
 x=curve(q,[(-1.,.107),(.85,.026),(3.9,.093),(6.55,.034),(10.,.071),(19.,.081),(26.,.039)])
 y=curve(q,[(-1.,.029),(3.,.035),(10.,.000),(18.,.041),(26.,.017)])
 # Register the locator with the visible Sun during the coordinate change.
 qa=CLOCK-cut.SOL
 offset=ease(T,GALAXY+2.3,GALAXY+5.)
 x=x*offset+(1.-offset)*curve(qa,[(0,0),(4.2,.023),(7.6,.171),(15.8,.19),(20.,.140),(25.99,0.),(35.6,.162),(39.3,.132),(43.,0.)])
 y=y*offset+(1.-offset)*curve(qa,[(0,0),(8.,.025),(19.,-.028),(25.99,0.),(33.6,.048),(43.,0.)])
 eye=target+w[:,None]*(1.21*basis[:,:,2]-x[:,None]*basis[:,:,0]-y[:,None]*basis[:,:,1])
 return w,basis,eye,angle
g_vert=preamble+"""
uniform mat3 axes;
uniform vec3 eye;
uniform float scale,visibility,fw;
in vec3 coords,ink;
in float mass;
out vec3 light;
out float width;
void main(){
 vec3 eyevec=axes*(coords-eye);
 float z=-eyevec.z;
 float fac=clamp(fw/(.0001+abs(z)),.11,2.7);
 float t=smoothstep(.02,.38,z/fw);
 float co=clamp(1./(fw*.94),.55,4.);
 light=ink*visibility*t*co;
 width=max(1.,scale*mass*(.85+.28*fac)*sqrt(co));
 gl_Position=vec4(2.*focal*eyevec.xy/resolution,z-.0001,z);
 gl_PointSize=ceil(5.5*width);
}
"""
g_frag=preamble+"""
in vec3 light;
in float width;
out vec4 frag;
void main(){
 vec2 p=(gl_PointCoord-.5)*5.5;
 frag=vec4(light*(exp(-dot(p,p))+.065*exp(-.3*dot(p,p))),1.);
}
"""
g_disc=preamble+noise+"""
uniform mat3 axes;
uniform vec3 eye;
uniform float scale,amp,angle,arc,range_;
uniform vec2 marker,core;
out vec4 frag;
void main(){
 vec2 sp=gl_FragCoord.xy;
 vec3 ray=transpose(axes)*normalize(vec3(sp-resolution*.5,-focal));
 float l=-eye.z/min(-.00001,ray.z);
 vec3 p=eye+ray*l;
 float r=length(p.xy);
 float a=atan(p.y,p.x),u=log(max(.006,r)/.52);
 vec3 col=vec3(0.);
 if(r<1.53 && ray.z<0.){
    float fade=(1.-smoothstep(.59,1.23,r));
    vec3 cl=vec3(p.xy,1.83);
    float cloud=fb(cl*11.);
    float filament=fb(cl*59.+cloud*4.);
    float g=fb(cl*180.+filament*5.);
    float mottled=cloud+.61*filament+.35*g-.97;
    float shape=(a-3.74*u-.57-.06*sin(19.*r))+.37*mottled;
    float disk=1.-smoothstep(1.,1.4,r);
    float peak=exp((cos(4.*shape)-1.)*max(1.4,r*4.8));
    float lanes=exp((cos(4.*shape-.83)-1.)*max(2.,r*8.));
    float orion=exp(-.5*sqr((r-.52*exp(a/3.55)+.025*mottled)/.024)-.5*sqr(a/.38));
    float arm=(peak+.76*orion)*smoothstep(.09,.32,r);
    float clumps=clamp(.87+2.62*mottled,.11,2.3);
    float scatter=exp(-4.*r);
    col+=vec3(.096,.126,.186)*arm*clumps;
    col+=vec3(.066,.066,.091)*(.66+.80*mottled);
    col+=vec3(.85,.61,.47)*scatter*(.8+1.6*mottled);
    col+=vec3(.24,.16,.126)*pow(smoothstep(.63,.90,g),2.)*arm;
    col*=.98-.74*smoothstep(.24,.91,lanes*.66+mottled*1.2)*smoothstep(.047,.22,r);
    vec2 bar=mat2(.90,-.436,.436,.90)*p.xy;
    col+=vec3(.52,.38,.24)*exp(-length(bar*vec2(4.,12.)));
    col*=fade;
    float lw=length(vec2(dFdx(r),dFdy(r)))*scale;
    float path=(r-.52)/max(.000001,lw);
    float frac=mod(-a+6.283185,6.283185);
    float trace=1.-smoothstep(-angle-.007,-angle+.006,frac);
    col+=vec3(.98,.77,.48)*arc*(.144+.58*trace)*(exp(-1.2*path*path)+.088*exp(-.11*path*path));
 }
 float rc=length(sp-core)/resolution.x;
 col+=vec3(1.,.72,.39)*(1.87*exp(-rc*34.*range_)+.16*exp(-rc*10.*range_));
 float rm=length(sp-marker)/scale;
 col+=vec3(1.,.63,.27)*(1.65*exp(-sqr(rm/4.6))+.58*exp(-rm/13.)+.37*exp(-sqr((rm-15.)/1.11)));
 col+=vec3(.93,.91,.85)*exp(-sqr(rm/3.2));
 frag=vec4(col*amp,1.);
}
"""
def install(ctx,Pass,gl,mid,scale,standard):
 global gc
 gc=camera()
 swarm=flock()
 buf=ctx.buffer(swarm.tobytes())
 strokes=Pass(g_frag,g_vert,[(buf,'3f 3f 1f','coords','ink','mass')])
 field=Pass(g_disc)
 def frame(k,t):
    w,axes,eye,angle=(x[k] for x in gc)
    opacity=float(gate(t,GALAXY-.76,CREDITS+.6,1.52))
    ctx.blend_func=gl.ONE,gl.ONE
    f=scale*1.21*W
    def view(x):
        p=(x-eye)@axes
        return mid+f*p[:2]/(-p[2]) if -p[2]>.02*w else np.array([-1.e7,-1.e7])
    sun=view(.52*np.array([np.cos(angle),np.sin(angle),0.]))
    point=view(np.zeros(3)) if -eye@axes[:,2]<0. else np.array([-1.e7,-1.e7])
    field.quad(mid,mid,axes=axes.T,eye=eye,amp=opacity,angle=float(angle),focal=f,marker=sun,core=point,
             range_=float(max(.14,w*.36)),arc=float(gate(t,GALAXY+6.,CREDITS-1.,2.3)))
    strokes.set(axes=axes.T,eye=eye,visibility=opacity,focal=f,fw=float(w))
    strokes.va.render(gl.POINTS)
    ctx.blend_func=standard
 return frame
