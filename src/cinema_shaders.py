# All camera-space points use Blender axes: right +X, up +Y, -Z forward.
preamble="""#version 330
uniform vec2 resolution;
const float pi=3.14159265358979;
uniform float focal;
float sat(float x){return clamp(x,0.,1.);}
float sqr(float v){return v*v;}
vec2 latlong(vec3 n){
    return vec2(.5+atan(n.y,n.x)/(2.*pi),.5-asin(clamp(n.z,-1.,1.))/pi);
}
"""
quad=preamble+"""
uniform vec2 origin,halfsize;
out vec2 uv;
void main(){
    uv=vec2(gl_VertexID%2,gl_VertexID/2);
    gl_Position=vec4(2.*(origin+halfsize*(2.*uv-1.))/resolution-1.,0.,1.);
}
"""
sky=preamble+"""
in vec2 uv;
out vec4 frag;
uniform sampler2D sky;
uniform mat3 orientation;
uniform float time;
void main(){
    vec3 ray=orientation*normalize(vec3(gl_FragCoord.xy-resolution*.5,-focal));
    vec2 coord=latlong(ray);
    float lod=clamp(log2(1430./focal)-.43*log2(max(.018,1.-ray.z*ray.z)),.0,3.);
    vec3 c=textureLod(sky,coord,lod).rgb;
    float m=dot(c,vec3(.28,.57,.15));
    float band=exp(-6.*abs(ray.z));
    float shimmer=.5+.5*sin(5.5*ray.y-3.*ray.x);
    vec3 galaxy=max(c-vec3(.003),vec3(0.))*vec3(1.19,1.48,1.8);
    galaxy+=max(.0,m-.022)*vec3(.7,.41,.18)*shimmer;
    vec3 base=vec3(.008,.015,.032)+vec3(.011,.021,.04)*band;
    float falloff=1.-.67*dot(uv-.5,uv-.5);
    frag=vec4((base+galaxy*.70)*falloff,1.);
}
"""
star_vert=preamble+"""
in vec3 direction;
in vec2 attr;
uniform mat3 basis;
uniform float scale;
out vec3 col;
out float rad;
void main(){
    vec3 v=basis*direction;
    float z=max(.000001,-v.z);
    gl_Position=vec4(2.*focal*v.xy/resolution,z-.002,-v.z);
    float a=attr.x;
    vec3 tint=mix(vec3(.55,.72,1.),vec3(1.,.99,.97),smoothstep(0.,.74,attr.y));
    tint=mix(tint,vec3(1.,.71,.42),smoothstep(.74,1.,attr.y));
    col=tint*(.17+.65*a);
    rad=scale*(.32+a*.6);
    gl_PointSize=ceil(rad*12.);
}
"""
star_frag=preamble+"""
in vec3 col;
in float rad;
out vec4 frag;
void main(){
    vec2 p=(gl_PointCoord-.5)*12.;
    float d=dot(p,p);
    frag=vec4(col*(.83*exp(-.62*d)+.06*exp(-.079*d)),1.);
}
"""
orbit_vert=preamble+"""
in vec3 phase;
uniform vec3 center,major,minor;
uniform float thickness,referenceDepth;
out float angle;
noperspective out float r;
out float energy;
void main(){
    vec3 p=center+major*phase.x+minor*phase.y;
    vec3 tangent=minor*phase.x-major*phase.y;
    float depth=-p.z;
    vec2 dt=depth*tangent.xy+tangent.z*p.xy;
    vec2 normal=normalize(vec2(dt.y,-dt.x));
    angle=phase.z;
    r=(gl_VertexID%2==0?1.:-1.)*9.*thickness;
    energy=clamp(referenceDepth/max(.001,depth),.33,2.4);
    vec2 xy=focal*p.xy+normal*r*depth;
    gl_Position=vec4(2.*xy/resolution,depth-.02,depth);
}
"""
orbit_frag=preamble+"""
in float angle;
noperspective in float r;
in float energy;
uniform float phase0,thickness,opacity,gap,tiltScene;
uniform vec3 color;
out vec4 frag;
void main(){
    float lag=mod(phase0-angle,2.*pi);
    float distanceToPlanet=min(lag,2.*pi-lag);
    float highlight=exp(-2.48*lag)*(1.-smoothstep(.6,1.52,lag));
    float a=r/thickness;
    float core=exp(-sqr(a/(.52+.26*sqrt(energy)+highlight*.32)));
    float silk=exp(-sqr(a/3.55))*(.033+.25*highlight+.039*tiltScene);
    float near=.96*smoothstep(gap*.54,gap,distanceToPlanet);
    vec3 base=mix(vec3(.49,.61,.72),color,.45+tiltScene*.52);
    float intensity=(core*(.61+.38*highlight+.16*tiltScene)+silk)*near;
    float fade=1.-tiltScene*.95*(1.-smoothstep(.12,.28,gl_FragCoord.y/resolution.y));
    frag=vec4(mix(base,color*1.28,highlight),min(1.,fade*opacity*intensity*(.35+.64*sqrt(energy))));
}
"""

globe=preamble+"""
uniform vec3 center,light,tint;
uniform mat3 invRot;
uniform int planet;
uniform float R,pixelRad,scale,time,texWidth;
uniform sampler2D surface,clouds,night,ringmap;
uniform bool ortho;
out vec4 frag;
vec4 rings(vec3 p,float lod) {
    float r=length(p);
    float u=clamp((r-1.16)/1.27,0.,1.);
    vec4 ink=textureLod(ringmap,vec2(u,.43),lod);
    float v=smoothstep(1.17,1.24,r)*(1.-smoothstep(2.34,2.42,r));
    float tau=ink.a*v;
    vec3 stone=pow(max(ink.rgb,vec3(.018)),vec3(.73))*vec3(1.39,1.37,1.32);
    return vec4(stone,tau);
}
vec3 ocean(vec2 tc,vec3 n,vec3 ray,float lod,float z,float mu){
    vec3 earth=textureLod(surface,tc,lod).rgb;
    float water=smoothstep(.035,.14,earth.b-earth.r)*(1.-smoothstep(.05,.18,earth.g-earth.r));
    vec2 ct=tc+vec2(.00038*time,.0);
    float cl=textureLod(clouds,ct,lod).r;
    float occlusion=textureLod(clouds,ct+vec2(-.0008,.00011),lod).r;
    vec3 lights=textureLod(night,tc,lod).rgb;
    vec3 bloom=textureLod(night,tc,max(4.,lod+1.5)).rgb;
    float fresnel=pow(1.-z,3.7);
    float sunlight=pow(.5*(mu+sqrt(mu*mu+.005)),.54);
    float daylight=smoothstep(-.135,.055,mu);
    float twilight=smoothstep(-.23,.06,mu);
    float dusk=exp(-abs(mu+.005)*9.5);
    float spec=pow(sat(dot(n,normalize(light-ray))),91.);
    vec3 specular=mix(vec3(.97,.74,.48),vec3(.94,.95,1.),daylight)*spec*water;
    earth=pow(earth,vec3(1.14))*vec3(.96,1.025,1.08);
    earth=mix(earth,vec3(.022,.116,.235),water*.26);
    earth*=1.-.49*occlusion;
    earth+=.45*specular;
    float thick=clamp(1.23*cl,0.,1.);
    vec3 cloudColor=mix(vec3(.93,.96,1.),vec3(1.,.70,.40),dusk*.67);
    earth=mix(earth,cloudColor,thick);
    vec3 lit=earth*(sunlight*1.18+vec3(.025,.027,.051))*(.76+.24*daylight);
    lit+=vec3(.006,.016,.037)*twilight;
    lit+=dusk*vec3(.21,.062,.01)*(.15+cl+.55*fresnel);
    vec3 city=(lights*vec3(1.45,1.24,.96)+bloom*vec3(1.,.77,.43)*.87);
    lit+=city*(1.-smoothstep(-.21,.025,mu))*(1.-.85*cl);
    lit+=vec3(.094,.315,.68)*pow(1.-z,1.77)*(.12+twilight);
    lit+=vec3(.32,.58,.91)*pow(1.-z,6.)*(.21+.8*daylight);
    return lit;
}
void main(){
    vec2 off=gl_FragCoord.xy-resolution*.5;
    vec3 ray=ortho?vec3(0.,0.,-1.):normalize(vec3(off,-focal));
    vec3 c=ortho?center-vec3(off/focal,0.):center;
    float foot=dot(ray,c);
    vec3 v=(ray*foot-c)/R;
    float d=length(v);
    float px=max(.00012,1./pixelRad);
    float z=sqrt(max(0.,1.-d*d));
    vec3 n=normalize(v-ray*z);
    float mu=dot(n,light);
    float bodyAlpha=1.-smoothstep(1.-.64*px,1.+.64*px,d);
    vec3 axis=vec3(invRot[0].z,invRot[1].z,invRot[2].z);
    vec3 rgb=vec3(0.);
    float alpha=bodyAlpha;
    float incline=abs(dot(ray,axis));
    float ringlod=max(0.,log2(8192./(pixelRad*1.27*max(.055,incline)))-.82);
    float radDist=foot-R*z;
    if(bodyAlpha>0.){
        vec3 q=normalize(invRot*n);
        vec2 tc=latlong(q);
        float lod=max(0.,log2(texWidth/(pixelRad*6.283))-.36-.57*log2(max(.09,z)));
        if (planet==3){
            rgb=ocean(tc,n,ray,lod,z,mu);
        } else {
            vec3 photo=textureLod(surface,tc,lod).rgb;
            float albedo=dot(photo,vec3(.24,.58,.18));
            photo=mix(vec3(albedo),photo,1.17);
            if(planet==5 || planet==6){
                vec3 local=textureLod(surface,tc,lod+2.9).rgb;
                photo+=.75*(photo-local);
                photo=pow(max(vec3(0.),photo),vec3(1.28))*1.05;
                if (planet==5){
                    float redSpot=exp(-sqr((tc.x-.368)*25.)-sqr((tc.y-.612)*32.));
                    photo*=vec3(1.+.06*redSpot,1.-.19*redSpot,1.-.28*redSpot);
                }
            }
            float lit=pow(.5*(mu+sqrt(mu*mu+.0015)),.5);
            float haze=smoothstep(-.18,.22,mu);
            float rim=pow(1.-z,3.);
            vec3 day=vec3(1.14,1.115,1.09)*lit;
            vec3 fill=vec3(.044,.062,.101)+vec3(.17,.179,.195)*(1.-smoothstep(30.,185.,pixelRad/scale));
            if (planet==6){
                float ds=dot(light,axis);
                float h=-dot(n,axis)/(abs(ds)>.0001?ds:.0001);
                float mask=h>0.?rings(n+h*light,ringlod).a:0.;
                day*=1.-.83*mask;
            }
            rgb=photo*(day+fill);
            rgb+=tint*rim*(.064+.23*haze);
            rgb+=vec3(.026,.067,.13)*pow(1.-z,1.89);
            if(planet==1||planet==4) rgb*=1.24;
            if(planet==8) rgb*=vec3(1.,1.17,1.29);
        }
    }
    if(planet==6){
        float slope=dot(axis,ray);
        float hit=dot(axis,c)/(abs(slope)<1.e-6?1.e-6:slope);
        vec3 r=(ray*hit-c)/R;
        float len=length(r);
        if(hit>0. && (hit<radDist || bodyAlpha<1.) && len>1.158 && len<2.431){
            vec4 ink=rings(r,ringlod);
            float shade=dot(r,light)<0.?1.-smoothstep(.967,1.037,length(r-light*dot(r,light))):0.;
            float litFace=smoothstep(-.027,.05,-slope*dot(axis,light));
            vec3 ringC=ink.rgb*(.60+.43*litFace)*(1.-.86*shade);
            ringC+=vec3(.077,.10,.146)*shade;
            float opacity=1.-pow(max(.0,1.-ink.a),.83/max(.32,pow(incline,.62)));
            vec3 mixed=ringC*opacity+rgb*alpha*(1.-opacity);
            alpha+=opacity*(1.-alpha);
            rgb=mixed/max(.00001,alpha);
            radDist=hit;
        }
    }
    if (d>1. && planet!=6){
        float amount=(planet==3?.017:.005);
        float aura=exp(-(d-1.)/(amount+px*.5))*(.085+.72*smoothstep(-.23,.45,mu));
        if(planet!=3) aura*=.36;
        rgb=mix(planet==3?vec3(.24,.61,1.):tint,rgb,alpha);
        alpha+=aura*(1.-alpha);
    }
    if (alpha<.001) discard;
    frag=vec4(max(rgb,vec3(0.)),alpha);
    gl_FragDepth=1.-.01/max(.011,-radDist*ray.z);
}
"""
sun=preamble+"""
uniform float pr,scale,time,depth;
uniform vec2 origin;
uniform sampler2D surface;
uniform mat3 invRot;
out vec4 frag;
float corona(float a,float r){
    return .4*sin(8.*a)+.32*sin(31.*a-.4*time)+.29*sin(66.*a+.25*time)+.24*sin(123.*a+.6)+.19*sin(203.*a+time*.32);
}
void main(){
    vec2 p=gl_FragCoord.xy-origin;
    float l=length(p);
    float d=l/pr;
    float h=max(0.,l-pr)/max(pr,scale*14.);
    float an=atan(p.y,p.x);
    float n=corona(an+.025*sin(5.*an+h*3.-time*.4),h);
    vec3 warm=vec3(1.,.46,.13);
    vec3 brightest=vec3(1.,.83,.58);
    vec3 halo=warm*.33*exp(-h*.89)*(.85+.12*n);
    halo+=vec3(1.,.35,.09)*.096*exp(-h*.23);
    halo+=mix(warm,brightest,.45)*(.73+.29*n)*exp(-h*4.6);
    halo+=warm*exp(-abs(d-1.-.017*n)*22.)*(.58+.25*n);
    float r1=max(16.*scale,pr);
    halo+=brightest*.082*exp(-abs(p.y)/(scale*1.7)-abs(p.x)/(r1*3.6));
    halo+=warm*.08*exp(-abs(p.y)/(scale*6.6)-abs(p.x)/(r1*1.8));
    float a=1.-smoothstep(1.-1./pr,1.+1./pr,d);
    if(a>.0){
        vec3 local=normalize(vec3(p/pr,sqrt(max(0.,1.-d*d))));
        vec2 tc=latlong(invRot*local);
        vec3 fire=textureLod(surface,tc,max(0.,log2(650./pr))).rgb;
        float f=dot(fire,vec3(.5,.32,.18));
        vec3 c=vec3(1.,.535,.14)+f*vec3(.5,.50,.81);
        c+=.15*(1.-d*d);
        halo=mix(halo,c,a);
    }
    frag=vec4(halo,a);
    gl_FragDepth=1.-.01/(depth*(1.+step(.013,a)*-.002));
}
"""
overlay=preamble+"""
uniform sampler2D graphics;
uniform float opacity;
in vec2 uv;
out vec4 frag;
void main(){
    vec4 c=texture(graphics,vec2(uv.x,1.-uv.y));
    frag=vec4(c.rgb,c.a*opacity);
}
"""

finish=preamble+"""
uniform sampler2D base;
in vec2 uv;
out vec4 frag;
void main(){
    vec3 c=textureLod(base,uv,0.).rgb;
    vec3 glow=textureLod(base,uv,3.).rgb*.14+textureLod(base,uv,5.).rgb*.21+textureLod(base,uv,7.).rgb*.29;
    c+=max(glow-.08,0.)*.20;
    c=max(vec3(0.),c-.004)*1.05;
    vec3 peak=max(c-.8,vec3(0.));
    c=min(c,vec3(.8))+.2*(1.-exp(-peak*5.0));
    c*=1.-.26*dot(uv-.5,uv-.5);
    float grain=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00583))));
    frag=vec4(c+(grain-.5)*.0039,1.);
}
"""

# Pack planar, limited-range Rec.709 4:2:0 directly into RGBA bytes, one frame per readback.
planar=preamble+"""
uniform sampler2D picture;
out vec4 frag;
float pixel(int x,int y){
    int w=int(resolution.x);
    int h=int(resolution.y);
    if(y<h){
        vec3 rgb=texelFetch(picture,ivec2(x,h-1-y),0).rgb;
        return .0627451+.8588235*dot(rgb,vec3(.2126,.7152,.0722));
    }
    int j=(y-h)*w+x;
    bool second=j>=w*h/4;
    j=j%(w*h/4);
    int px=j%(w/2);
    int py=j/(w/2);
    vec3 rgb=textureLod(picture,vec2(2*px+1,h-2*py-1)/resolution,.0).rgb;
    vec3 weights=second?vec3(.5,-.454153,-.045847):vec3(-.114572,-.385428,.5);
    return .5019608+.87843137*dot(rgb,weights);
}
void main(){
    int x=int(gl_FragCoord.x)*4;
    int y=int(gl_FragCoord.y);
    frag=vec4(pixel(x,y),pixel(x+1,y),pixel(x+2,y),pixel(x+3,y));
}
"""
