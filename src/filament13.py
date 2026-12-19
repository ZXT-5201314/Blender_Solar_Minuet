"""A corotating, inclined plasma curtain on the front hemisphere.
Integrate variable absorption and emission through the structure until the first photosphere hit.
All noise is transported along the field. No layer is glued to screen coordinates."""
import numpy as np
FRAG="""#version 330
uniform sampler3D turbulence;
uniform mat3 rest;
uniform vec2 resolution,disc;
uniform float radius,age;
out vec4 frag;
const float pi=3.141592653589793;
float sq(float a){return a*a;}
float gauss(vec2 v){return exp(-dot(v,v));}
float sat(float x){return clamp(x,0.,1.);}
float pulse(float t,float a,float b,float c,float d){return smoothstep(a,b,t)*(1.-smoothstep(c,d,t));}
vec4 field(vec3 coords){return 2.0*textureLod(turbulence,coords/128.,0.)-1.;}
float random01(vec2 x){return fract(52.982*fract(dot(x,vec2(.06711056,.00583715))));}
void main(){
    vec2 st=(gl_FragCoord.xy-disc)/radius;
    float d2=dot(st,st);
    if(d2>.87)discard;
    float t=age;
    float live=pulse(t,0.08,4.6,16.6,22.42);
    if(live<.00001)discard;
    vec3 surf=rest*vec3(st,sqrt(1.-d2));
    vec3 axis=rest[2];
    if(surf.x<-.62||surf.x>.80||surf.y<-.53||surf.y>.68)discard;
    float lift=.04+.96*smoothstep(1.1,10.57,t)-.73*smoothstep(13.54,21.93,t);
    float drop=smoothstep(11.5,19.8,t);
    float split=pulse(t,5.,12.6,15.95,21.);
    // The two heated roots are fixed to the rotating surface. The hot channels turn on asynchronously.
    vec2 A=vec2(-.305,-.077), B=vec2(.454,.017);
    vec2 vroot=(surf.xy-A)*vec2(1.,.88);
    vec2 wroot=(surf.xy-B)*vec2(1.,.85);
    vec4 rock=field(surf*105.+vec3(t*.24,0.,t*.075));
    vec4 texture2=field(surf*267.+vec3(-t*.62,.13*t,t*.041));
    float fleck=.64+.53*rock.g+.24*texture2.r;
    float aura=(gauss((vroot+.012*rock.xy)/.069)*(.83+.14*cos(t*2.3))+
                gauss((wroot+.017*rock.zy)/.055)*(.71+.21*cos(t*1.37)));
    float nodes=(gauss((vroot+.013*rock.xy)/.026)+gauss((wroot+.023*rock.zy)/.029));
    // Wisps sprout from multiple heated points along either polarity.
    float roots=gauss((vroot+.023*rock.xy+.009*texture2.xz)*vec2(20.,33.))+
                gauss((wroot+.026*rock.zy+.009*texture2.zy)*vec2(18.,32.));
    float bright=live*roots*smoothstep(-.63,.73,rock.x+.87*texture2.g+.32*rock.b);
    float fans=live*pow(clamp(roots,0.,1.),.75)*smoothstep(-.48,.48,rock.z+.41*texture2.w);
    vec3 flares=vec3(.205,.086,.006)*fans+vec3(.62,.49,.27)*bright;
    vec3 glow=live*max(fleck,0.)*(vec3(.33,.111,.01)*aura+vec3(.71,.472,.092)*nodes);
    // The emitting and absorbing pieces share the same varying, 3-D flux rope.
    float thru=1.; vec3 c=vec3(0.);
    const int steps=192;
    float stepZ=.628/float(steps);
    float jitter=random01(gl_FragCoord.xy)*.99;
    vec3 pos=surf+axis*(.628-jitter*stepZ);
    vec3 advance=stepZ*axis;
    for(int it=0;it<steps;it++,pos-=advance){
        float u=(pos.x-A.x)/(B.x-A.x);
        if(u<.155 || u>.845){
            // Let the low layers fan apart gently instead of converging to a single sharp tip.
            float spread=(1.-smoothstep(0.,.155,min(u,1.-u)));
            float flareNoise=field(pos*47.+vec3(0.,-.71*t,.085*t)).x;
            u+=spread*(flareNoise*.037+.026*sin(pos.z*65.-t*.92)+.013*sin(pos.z*150.-t*.57));
        }
        if(u<-.076||u>1.085)continue;
        float a=sat(u);
        float s=pow(max(0.,4.*a*(1.-a)),.75);
        
        float lag=lift*(1.+.062*sin(t*1.1-6.1*u)+.028*cos(10.*u+.65*t));
        float swell=lag*s;
        float yc=mix(A.y,B.y,a)+swell*(.263+.042*sin(5.8*u+.3)+.013*cos(13.*u-.72*t))
                 +s*(.032*sin(3.8*u-.49*t)+.016*drop*cos(13.*u))
                 -.103*drop*s*s*(.5+.5*sin(6.*u-1.2));
        float zc=sqrt(max(.002,1.-sq(pos.x)-sq(yc)))+swell*(.306+.044*cos(6.5*u-.31*t));
        vec2 q=pos.yz-vec2(yc,zc);
        if(abs(q.x)>.226||abs(q.y)>.249)continue;
        float phase=4.18*u-.47*t+.65*sin(6.7*u-.30*t)+.32*sin(12.3*u-.58*t);
        float width=.015+.035*s*(.61+.55*lift)+.003*sin(20.*u+.44*t);
        if(dot(q,q)>sq(3.92*width+.042))continue;
        // Cross-field eddies of different sizes. Offsets follow the plasma as it drains toward each foot.
        vec3 base=vec3(8.65*u-.52*t,14.8*q.x+.37*t,15.6*q.y+.113*t);
        vec4 broad=field(base+vec3(.23,1.4,6.2));
        vec4 small=field(base*2.71-vec3(.17*t,.12*t,.22*t)+broad.yzx*.32);
        vec2 wav=q+(.014+.012*s)*broad.xy+.009*small.zy;
        float co=cos(phase),sn=sin(phase);
        vec2 roll=mat2(co,sn,-sn,co)*wav;
        float tear=.026*s*(.34+.66*split);
        vec2 u1=(roll-vec2(.53*width,tear)) / (width*vec2(.77,.69));
        vec2 u2=(roll+vec2(.70*width,.33*tear)) / (width*vec2(.61,.66));
        vec2 u3=(wav-vec2(-s*(.065*lift+.013*sin(23.*u-.56*t)),.011))/
                (vec2(.35,.44)*width+.004);
        vec2 u4=(wav-vec2(.089*s*split,.037*s*lift))/(width*vec2(.24,.43)+.003);
        float g1=gauss(u1);float g2=gauss(u2);float g3=gauss(u3);float g4=gauss(u4);
        float g0=gauss(wav/(width*vec2(1.37,1.26)));
        float mass=.69*g1+g2*.93+.36*g3+.33*g4+.038*g0;
        vec2 thin=q+.017*broad.zy+.005*small.xy-
           s*vec2((.086+.063*split)*lift+.026*cos(12.*u-.48*t),.019+.034*sin(6.*u+.6*t));
        float canopy=gauss(thin /vec2(.011,.018))*split*(.6+.4*broad.z);
        vec2 streamer=q+.016*broad.yx+.006*small.xz+
           s*vec2((.052+.068*split)*lift+.043*cos(10.*u-.52*t),-.047+.04*sin(9.*u+.7*t));
        float rain=gauss(streamer/vec2(.009,.020))*split;
        mass+=.35*rain+.46*canopy;
        // Secondary threads curve around the core in a widening, slowly unwinding spiral.
        float wrap=7.*u-.62*t+1.31*sin(4.72*u+.23*t);
        vec2 strandA=q+(.009+.005*s)*broad.zx+.0034*small.yz-
           s*vec2((.039+.017*split)*sin(wrap)+.007*cos(26.*u-.72*t),.066+.034*cos(wrap));
        vec2 strandB=q+.008*broad.yx+.0047*small.xz-
           s*vec2(.039*cos(wrap+1.4)+.087*split+.019*sin(8.5*u-.73*t),.046+.039*sin(wrap));
        float archA=gauss(strandA/vec2(.014,.021));
        float archB=gauss(strandB/vec2(.009,.018));
        mass+=.39*archA+.42*archB;
        if(mass<.0004)continue;
        // Long, fine striations are not a single plane: they wind around the common axis.
        vec3 cell=vec3(13.*u-.97*t,roll*108.);
        vec4 mid=field(cell+vec3(0.,broad.y,broad.x)*.5+.24*small.xyz);
        vec4 lint=field(cell*2.49+mid.xyz*.69+vec3(-t*.37,t*.14,0.));
        vec4 grain=field(cell*5.02+.69*lint.xyz+vec3(t*.49,0.,0.));
        float strands=smoothstep(-.02,.56,mid.y+.46*lint.x+.32*grain.b);
        float torn=smoothstep(-.71,.37,.77*broad.w+.40*small.w+.36*mid.w);
        float blocks=1.-drop*.67*smoothstep(-.2,.45,small.x+mid.z*.54);
        float foot=smoothstep(-.024,.064,u)*(1.-smoothstep(.929,1.026,u));
        float filling=(.092+.88*strands+.60*torn+.26*lint.a+.085*grain.r)*blocks;
        float dens=mass*max(.02,filling)*foot*live*(1.2-.28*drop);
        // Temperature follows moving packets. Some of the material falls down either leg.
        float k0=exp(-sq((u-(.08+.85*smoothstep(.65,14.64,t)))/.153));
        float k1=exp(-sq((u-(.65-.62*smoothstep(10.22,20.5,t)))/.092));
        float k2=exp(-sq((u-(.52+.48*smoothstep(12.27,19.9,t)))/.087));
        float burst=.55*k0+.35*k1+.42*k2+.29*(1.-s);
        float thread=smoothstep(.04,.72,mid.x+.34*lint.g+.23*grain.b+.11*small.y);
        float heat=sat(.16+burst+.33*thread+.21*small.x+.19*lint.g+.22*broad.z);
        float hit=smoothstep(.56,.94,heat)*(.36+.64*thread);
        float gold=hit*(.22+.71*strands);
        // Filament cross-sections are narrow, irregular and hotter on the twist. Eruptions move along the braid.
        vec4 line=field(vec3(8.6*u-.81*t,vec2(196.,59.)*strandA)+.32*small.yzw);
        vec4 braid=field(vec3(12.9*u+.68*t,vec2(225.,79.)*strandB)+.24*broad.xyz);
        float flareA=smoothstep(-.28,.63,line.r+.23*line.z+.27*lint.g);
        float flareB=smoothstep(-.34,.42,braid.b+.34*braid.g+.23*grain.g);
        float flash=.14+.75*burst+.52*smoothstep(-.44,.64,small.y+broad.a);
        float jetA=(.16+.72*flareA)*archA+1.61*gauss((strandA+vec2(.0023*line.y,.001*line.g))/vec2(.0033,.013));
        float jetB=(.095+.74*flareB)*archB+1.20*gauss((strandB+vec2(.0033*braid.y,0.))/vec2(.0021,.012));
        float flare=(.58*canopy*thread+.53*rain*strands+jetA*(.31+.85*flareA)+jetB*split*(.32+.84*flareB))*flash;
        vec3 cool=mix(vec3(.145,.007,.001),vec3(.50,.046,.008),sat(.37+.4*mid.w+.31*heat));
        vec3 hot=mix(vec3(1.04,.215,.012),vec3(1.78,1.052,.237),heat);
        vec3 emit=mix(cool,hot,gold);
        float opacity=1.-exp(-max(0.,dens)*stepZ*31.);
        c+=thru*(emit*opacity+vec3(1.06,.381,.061)*stepZ*12.*gold*(g3+g4+.31*g0)*foot*live);
        c+=thru*vec3(1.38,.82,.24)*stepZ*23.*flare*foot*live*blocks;
        thru*=1.-opacity;
        if(thru<.007)break;
    }
    if(thru>.99999 && aura<.001)discard;
    frag=vec4(c+thru*glow+flares*(.49+.51*thru),1.-thru);
}
"""
def install(Pass,gl,ctx,standard,inv,FPS):
    # The 3D noise field is a reproducible volume. It contains no image data.
    cloud=np.random.default_rng(92193).integers(0,256,size=(128,128,128,4),dtype='u1')
    volume=ctx.texture3d((128,128,128),4,cloud.tobytes())
    volume.filter=gl.LINEAR,gl.LINEAR
    volume.repeat_x=True;volume.repeat_y=True;volume.repeat_z=True
    program=Pass(FRAG);basis=inv[394*FPS,0].T
    def draw(t,k,origin,pr):
        if not 382.1<t<404.51 or pr<48.:return
        ctx.disable(gl.DEPTH_TEST)
        ctx.blend_func=gl.ONE,gl.ONE_MINUS_SRC_ALPHA
        volume.use(9)
        program.quad(origin,(.97*pr,.94*pr),disc=origin,age=float(t-382.06),
                     radius=float(pr),rest=basis@inv[k,0],turbulence=9)
        ctx.blend_func=standard
        ctx.enable(gl.DEPTH_TEST)
    return draw
