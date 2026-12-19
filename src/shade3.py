from cinema_shaders import *
# Equatorial catalog for the pinpoint stars. The diffuse panorama uses Galactic coordinates.
sky=sky.replace('vec2 coord=latlong(ray);','''vec2 coord=latlong(ray);coord.y=1.-coord.y;''').replace('base+galaxy*.70','base+galaxy*.87')
star_vert=star_vert.replace('(.17+.65*a)','(.106+.71*a)').replace('(.32+a*.6)','(.35+a*.87)')
star_frag=star_frag.replace('.06*exp(-.079*d)', '.092*exp(-.079*d)+.023*exp(-.048*d)')
thread_vert=preamble+"""
in vec3 start,stop;
uniform mat3 basis;
uniform float scale;
noperspective out float u;
noperspective out float arclen;
flat out float total;
void main(){
    vec3 a=basis*start,b=basis*stop;
    float z=-a.z,w=-b.z;
    vec2 d=focal*(b.xy/max(w,.01)-a.xy/max(z,.01));
    vec2 ortho=normalize(vec2(d.y,-d.x));
    int index=gl_VertexID%4;
    vec3 p=(index<=1)?a:b;
    u=(index%2==1)?1.6:-1.6;
    total=length(d)/scale;
    arclen=(index<=1)?0.:total;
    vec2 screen=focal*p.xy-ortho*u*scale*p.z;
    gl_Position=vec4(2.*screen/resolution,-p.z-.002,-p.z);
    if(z<.22||w<.22)gl_Position=vec4(2.,2.,2.,1.);
}
"""
thread_frag=preamble+"""
uniform float opacity;
noperspective in float u;
noperspective in float arclen;
flat in float total;
out vec4 frag;
void main(){
    float fade=smoothstep(3.,11.,min(arclen,total-arclen));
    frag=vec4(vec3(.48,.66,.99)*opacity*fade*exp(-sqr(u/.61)),1.);
}
"""
ribbon_vert=preamble+"""
in vec3 point,velocity;
in float frame;
uniform mat3 view;
uniform vec3 eye;
uniform float thickness,now,history,dist;
noperspective out float r;
out float strength;
void main(){
    vec3 p=view*(point-eye);
    vec3 v=view*velocity;
    float depth=-p.z;
    vec2 d=depth*v.xy+v.z*p.xy;
    vec2 n=normalize(vec2(d.y,-d.x));
    float lag=sat((now-frame)/history);
    r=(gl_VertexID%2==0?1.:-1.)*8.;
    float relative=clamp(dist/max(.01,depth),.36,1.48);
    float wid=thickness*(1.05-.39*lag)*sqrt(relative);
    vec2 xy=focal*p.xy+n*r*wid*depth;
    strength=(1.-smoothstep(.04,1.,lag))*(1.-.33*lag)*relative;
    gl_Position=vec4(2.*xy/resolution,depth-.02,depth);
}
"""
ribbon_frag=preamble+"""
uniform vec3 color;
uniform float opacity;
in float strength;
noperspective in float r;
out vec4 frag;
void main(){
    vec3 peak=mix(color,vec3(1.),.27);
    vec3 glow=peak*.78*exp(-sqr(r/.70))+color*.29*exp(-sqr(r/1.7))+color*.10*exp(-sqr(r/4.8));
    frag=vec4(glow*strength*opacity,1.);
}
"""
globe=globe.replace('uniform int planet;',"""uniform int planet;
uniform mat4 shadowsA,shadowsB;
float eclipse(vec3 point,mat4 blocks){
    float atten=1.;
    for(int i=0;i<4;i++){
        vec4 oc=blocks[i];
        vec3 pc=oc.xyz-point;
        float t=dot(pc,light);
        if (oc.w>0. && t>0.){
            float r=length(pc-light*t);
            float feather=max(0.0025,.053*oc.w+.003*t);
            atten*=.16+.84*smoothstep(oc.w-feather,oc.w+feather,r);
        }
    }
    return atten;
}""").replace('    if(planet==6){\n        float slope=',"""    if (planet>=3 && planet<=8 && bodyAlpha>0. && mu>0.){
        rgb*=eclipse(n,shadowsA)*eclipse(n,shadowsB);
    }
    if(planet==6){
        float slope=""")
globe=globe.replace('photo=mix(vec3(albedo),photo,1.17);',"""photo=mix(vec3(albedo),photo,1.17);
            if(planet==1||planet==4) {
                vec3 grad=textureLod(surface,tc,lod+2.1).rgb;
                photo+=.67*(photo-grad);
                vec2 delta=(1.33/texWidth)*vec2(1.,2.);
                float gx=textureLod(surface,tc+vec2(delta.x,0.),lod).r-textureLod(surface,tc-vec2(delta.x,0.),lod).r;
                float gy=textureLod(surface,tc+vec2(0.,delta.y),lod).r-textureLod(surface,tc-vec2(0.,delta.y),lod).r;
                mu+=smoothstep(22.,172.,pixelRad)*exp(-abs(mu)*3.)*clamp(1.4*gx-.5*gy,-.18,.18);
            }
            if(planet==2 || planet==7 || planet==8){
                vec3 grad=textureLod(surface,tc,lod+2.75).rgb;
                photo+=1.56*(photo-grad);
                float latitude=tc.y+.0021*sin(51.*tc.x-11.*tc.y+time*.28)+.00087*sin(92.*tc.x+1.7*tc.y);
                float belt=.27*sin(latitude*127.)+.12*sin(latitude*391.-.18*time)+.10*sin(latitude*602.);
                if(planet==7)photo*=vec3(.84,1.,1.09)*(.97+.054*belt);
                if(planet==8)photo*=vec3(.94,1.,1.04)*(.98+.09*belt);
                if(planet==2)photo*=vec3(1.12,.99,.81)*(.99+.025*belt);
            }
            if(planet>=10){
                float grey=albedo;
                if(planet==10) {
                    float local=textureLod(surface,tc,lod+1.9).g;
                    photo=(photo*1.35+.72*(photo-local))*tint;
                } else {
                    photo=tint*(.23+.97*grey+.39*(grey-textureLod(surface,tc,lod+1.15).g));
                    if(planet==11)photo=tint*(.83+.09*grey+.031*sin(23.*q.z));
                }
            }
""").replace('if (d>1. && planet!=6)', 'if (d>1. && planet!=6 && planet<10)')
globe=globe.replace('if(planet==8) rgb*=vec3(1.,1.17,1.29);','''if(planet==8) rgb*=vec3(1.,1.17,1.29);
            if(planet==2||planet==7||planet==8){
                rgb+=tint*pow(1.-z,2.4)*(.058+.22*haze);
            }
            if(planet>=10)rgb*=1.22;''')
finish=finish.replace('*.0039','*.0063').replace('glow-.08','glow-.058')

# Penumbrae and the narrow inner rings. Work in local units for stable AA across the camera move.
globe=globe.replace('float feather=max(0.0025,.053*oc.w+.003*t);','float feather=max(0.005,.39*oc.w+.005*t);').replace('atten*=.16+.84*','atten*=.44+.56*')
globe=globe.replace('if(planet==1||planet==4) rgb*=1.24;', 'if(planet==1) rgb*=vec3(1.085,1.07,1.03); if(planet==4)rgb*=1.14;')
globe=globe.replace('    if (alpha<.001) discard;',"""
    if(planet==7 && pixelRad/scale>116.){
        float slope=dot(axis,ray);
        float hit=dot(axis,c)/(abs(slope)<1.e-6?1.e-6:slope);
        vec3 pos=(ray*hit-c)/R;
        float r=length(pos);
        if(hit>0. && (hit<radDist || bodyAlpha<1.) && r>1.48 && r<2.1){
            const float arcs[10]=float[10](41837.,42235.,42571.,44719.,45661.,47176.,47627.,48300.,50026.,51149.);
            const float alpha0[10]=float[10](.23,.27,.235,.41,.37,.13,.24,.24,.12,.63);
            float dip=0.;
            for (int i=0;i<10;i++){
                float dist=abs(r-arcs[i]/25362.)*pixelRad/scale;
                dip+=alpha0[i]*exp(-sqr(dist/(i==9?1.05:.72)))+.049*exp(-sqr(dist/3.2));
            }
            float shade=dot(pos,light)<0.?smoothstep(.947,1.12,length(pos-light*dot(pos,light))):1.;
            vec3 ice=vec3(.55,.70,.74)*(.14+.86*shade);
            rgb=ice;
            alpha=clamp(dip,0.,1.);
            radDist=hit;
        }
    }
    if (alpha<.001) discard;""")
globe=globe.replace('    float z=sqrt(max(0.,1.-d*d));',"""
    if(planet>=13){
        vec3 g=invRot*normalize(v);
        float rough=sin(g.x*9.+g.z*7.)*cos(g.y*13.)*.03+.016*sin(15.*g.x-4.*g.z);
        d*=length(g*vec3(.89,1.04,1.27))+rough;
    }
    float z=sqrt(max(0.,1.-d*d));""").replace('if(planet==11)photo=', 'if(planet>=13)photo*=.76+.15*sin(17.*q.x+14.*q.z)*cos(11.*q.y+6.*q.z); if(planet==11)photo=')
