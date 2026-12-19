from light4 import *
# 3-D gradient layers, locked to the astronomical coordinate frame.
noise="""
float h31(vec3 x){
 x=fract(x*vec3(.1031,.1030,.0973));x+=dot(x,x.yzx+33.33);return fract((x.x+x.y)*x.z);
}
float val(vec3 p){
 vec3 i=floor(p),d=fract(p);d=d*d*(3.-2.*d);
 vec2 s=vec2(0.,1.);
 return mix(mix(mix(h31(i),h31(i+s.yxx),d.x),mix(h31(i+s.xyx),h31(i+s.yyx),d.x),d.y),
     mix(mix(h31(i+s.xxy),h31(i+s.yxy),d.x),mix(h31(i+s.xyy),h31(i+s.yyy),d.x),d.y),d.z);
}
float fb(vec3 p){
 return .51*val(p)+.255*val(2.08*p.yzx+3.)+.134*val(4.21*p.zxy+18.)+.071*val(p*8.63);
}
"""
sky=preamble+"""
in vec2 uv;
out vec4 frag;
uniform sampler2D sky;
uniform mat3 orientation;
uniform float level;
void main(){
 vec3 ray=orientation*normalize(vec3(gl_FragCoord.xy-resolution*.5,-focal));
 vec2 tc=latlong(ray);tc.y=1.-tc.y;
 vec3 at=textureLod(sky,tc,3.25).rgb;
 vec3 broad=textureLod(sky,tc,5.1).rgb;
 float b=exp(-6.7*abs(ray.z));
 float dust=textureLod(sky,tc,1.6).r;
 vec3 base=vec3(.010,.017,.033)+vec3(.009,.015,.023)*b;
 vec3 veil=mix(broad,min(at,broad*1.63+.006),.69);
 vec3 galaxy=vec3(.92,1.11,1.39)*max(veil-.005,vec3(0.))*(.48+.35*b);
 galaxy+=vec3(.82,.64,.51)*b*(.032+min(.17,dust))*.25;
 galaxy*=1.-.34*smoothstep(.12,.48,dot(uv-.5,uv-.5));
 frag=vec4(base+level*galaxy,1.);
}
"""
star_vert=preamble+"""
in vec3 direction;
in vec2 attr;
uniform mat3 basis;
uniform mat3 oldbasis;
uniform float scale,level;
out vec3 col;
out float rad,extent;
out vec2 trail;
void main(){
    vec3 v=basis*direction;
    float z=max(.000001,-v.z);
    vec3 o=oldbasis*direction;
    vec2 shift=(o.xy/max(-o.z,.02)-v.xy/z)*focal;
    trail=shift*min(.26,(5.*scale)/max(.01,length(shift)));
    float a=attr.x;
    vec3 tint=mix(vec3(.65,.80,1.),vec3(.98,.96,.91),smoothstep(0.,.68,attr.y));
    tint=mix(tint,vec3(1.,.69,.46),smoothstep(.64,1.,attr.y));
    col=level*tint*min(1.18,.071+1.18*pow(a,.79));
    rad=scale*(.314+.54*pow(a,.75));
    extent=ceil(rad*(a>.32?10.:6.)+length(trail));
    gl_PointSize=extent;
    gl_Position=vec4((2.*focal*v.xy+trail*z)/resolution,z-.002,-v.z);
}
"""
star_frag=preamble+"""
in vec3 col;
in float rad,extent;
in vec2 trail;
out vec4 frag;
void main(){
    vec2 p=(gl_PointCoord-.5)*extent*vec2(1.,-1.);
    float s=length(trail);
    vec2 d=trail/max(.0001,s);
    float r=length(p);
    float f=dot(p,d);
    float q=(r*r-f*f)/sqr(rad)+sqr(f/(rad+.34*s));
    float a=exp(-.79*q)*rad/(rad+.34*s);
    a+=.048*exp(-.185*q);
    frag=vec4(col*a,1.);
}
"""
# Faint achromatic centre, no flare spikes. Radius is a readability threshold only.
spark_f=preamble+"""
in vec3 shade;
in float flare;
out vec4 frag;
void main(){
    vec2 u=(gl_PointCoord-.5)*12.;
    float r2=dot(u,u);
    vec3 c=shade*(.85*exp(-.71*r2)+.074*exp(-.238*r2)+.009*exp(-.066*r2));
    c*=1.-.09*flare;
    frag=vec4(c,1.);
}
"""
# Frozen small-scale atmospheric structure is sampled in object space. Break up the belts at their boundaries.
globe=globe.replace('vec4 rings(',noise+'''
uniform sampler2D secondary;
vec4 rings(''').replace('            if(planet>=10){','''            if(planet>=2 && planet<=8 && planet!=3 && planet!=4 && pixelRad>37.){
                vec3 air=vec3(q.xy*5.,q.z*32.);
                float swirl=fb(air*1.8)-.49;
                vec3 br=vec3(q.xy*9.,q.z*67.+swirl*2.3);
                float w=fb(br)-.48;
                float rip=fb(br*vec3(6.,6.,2.3)+12.*w)-.48;
                float grain=val(q*683.)-.5;
                float h=swirl*.07+w*.113+rip*.080+grain*.025;
                float mask=smoothstep(60.,360.,pixelRad);
                if(planet==5||planet==6){
                   vec3 sec=textureLod(secondary,tc,max(0.,lod-1.)).rgb;
                   vec3 detail=sec-textureLod(secondary,tc,lod+2.2).rgb;
                   photo+=mask*(detail*(planet==5?.34:.66)+h*.59);
                   if(planet==6)photo=photo*vec3(.96,.935,.91)+vec3(.021,.011,.025);
                }
                if(planet==2){
                    float bands=fb(9.*q+swirl*.74+vec3(0.,0.,time*.011));
                    vec3 mist=textureLod(secondary,tc,max(0.,lod-.7)).rgb;
                    photo*=vec3(1.,.96,.92)*(.91+bands*.20);
                    photo+=mask*(1.12*h+.38*(mist-textureLod(secondary,tc,lod+3.).rgb));
                }
                if(planet==7)photo=photo*vec3(.89,.944,.988)+mask*(h*.90+.047*swirl);
                if(planet==8)photo=photo*vec3(.95,.91,.954)+mask*(h*1.23+.05*swirl);
            }
            if(planet>=10){''').replace('photo=tint*(.23+.97*grey+.39*(grey-textureLod(surface,tc,lod+1.15).g));','''
                    vec3 blurred=textureLod(surface,tc,lod+2.21).rgb;
                    photo=max(vec3(.025),photo*1.07+.58*(photo-blurred));
                    if(planet==12)photo=photo*mix(vec3(.90),tint,.22)+.017;
                    if(planet==13)photo=photo*1.29;
                    float bump=clamp((grey-dot(blurred,vec3(.24,.58,.18)))*1.94,-.16,.16);
                    mu+=bump*exp(-abs(mu)*2.1);
                    ''').replace('if(planet==11)photo=tint*(.83+.09*grey+.031*sin(23.*q.z));','''if(planet==11)photo=vec3(.99,.645,.294)*(.73+.45*grey+.12*sin(4.*q.z)+.06*(fb(q*23.)-.5));''')
globe=globe.replace('if(planet>=10)rgb*=1.22;', '''if(planet>=10)rgb*=planet==10?1.17:1.01;
            if(planet==11)rgb+=vec3(.35,.62,.98)*pow(1.-z,3.)*(.15+.85*haze);''').replace('if(planet==8) rgb*=vec3(1.,1.17,1.29);','if(planet==8)rgb*=vec3(.88,1.,1.19);')
globe=globe.replace('if(planet==1||planet==4) {','''if(planet==1||planet==4) {
                vec3 bump=textureLod(secondary,tc,max(0.,lod-.8)).rgb*2.-1.;
                vec3 east=normalize(vec3(-q.y,q.x,0.));
                vec3 tangent=invRot*light;
                mu+=.45*smoothstep(55.,520.,pixelRad)*dot(bump.xy,vec2(dot(tangent,east),dot(tangent,cross(q,east))));
                ''')
# Rich, limb-darkened solar photosphere. Smaller optical bloom in the wide shots.
sun=sun.replace('float corona(',noise+'float corona(').replace('warm*.33','warm*.152').replace('.096*exp','.038*exp').replace('(.73+.29*n)','(.39+.16*n)').replace('(.58+.25*n)','(.28+.15*n)').replace('brightest*.082','brightest*.021').replace('warm*.08*','warm*.029*').replace('brightest*1.55','brightest*.97').replace('warm*.53','warm*.25')
sun=sun.replace('vec3 c=vec3(1.,.535,.14)+f*vec3(.5,.50,.81);','''float cells=fb(local*177.+vec3(0.,0.,time*.18));
        float detail=fb(40.*local+.52*cells);
        vec3 dark=textureLod(surface,tc,3.1).rgb;
        float contrast=f-dot(dark,vec3(.5,.32,.18));
        float emit=clamp((f-.53)*1.15+contrast*.92+.44*(cells-.48)+.43*(detail-.48),-.54,.4);
        vec3 c=mix(vec3(1.,.58,.17),vec3(1.12,.64,.19)+emit*vec3(.89,1.12,.58),smoothstep(36.,230.,pr));
        c*=1.-.48*pow(d,4.);
        ''').replace('c+=.15*(1.-d*d);','c+=.124*(1.-d*d);')
wire_v=wire_v.replace('light=.88+.55*tail;','light=.86+.31*tail;')
wire_f=wire_f.replace('.075*exp(','.042*exp(')
finish=finish.replace('*.0059','*.0047').replace('glow-.058','glow-.075')

# revised illumination on high albedo ice. A separate zenith for the partly surveyed moons.
globe=globe.replace('uniform sampler2D secondary;', '''uniform sampler2D secondary;
uniform int satellite;''')
globe=globe.replace('photo=max(vec3(.025),photo*1.07+.58*(photo-blurred));','''
    vec3 hue=photo;
    photo=max(vec3(.012),photo*.856+1.10*(photo-blurred));
    if(planet==12) {
       photo+=.42*(hue-vec3(.736));
       if(satellite==502||satellite==602||satellite==605) photo=clamp(photo*1.02-.114+(hue-.8)*.48,.032,.93);
       if(satellite==703||satellite==801){
           float lost=smoothstep(.30,.54,tc.y);
           vec3 delta=textureLod(surface,vec2(tc.x,.43-.41*max(tc.y-.37,0.)),lod).rgb;
           vec3 resid=delta-textureLod(surface,vec2(tc.x,.43-.41*max(tc.y-.37,0.)),lod+3.).rgb;
           photo+=lost*(resid*.91+.22*(fb(q*57.)-.485));
       }
    }
    if(planet==13){
       vec3 detail=textureLod(secondary,tc,lod+.95).rgb-textureLod(secondary,tc,lod+3.8).rgb;
       float stone=.192+.28*(fb(q*6.)-.51)+.11*(fb(q*65.)-.47)+.033*(val(q*438.)-.5);
       photo=photo+.78*detail+stone*vec3(1.09,1.,.96);
    }''')
globe=globe.replace('if(planet>=13)photo*=.76+.15*sin(17.*q.x+14.*q.z)*cos(11.*q.y+6.*q.z);','')
globe=globe.replace('if(planet==3){','if(planet==3){').replace('float lit=pow(.5*(mu+sqrt(mu*mu+.0015)),.5);','float lit=pow(.5*(mu+sqrt(mu*mu+.0015)),planet>=11?.70:.55);')
globe=globe.replace('if(planet==8)rgb*=vec3(.88,1.,1.19);','if(planet==8)rgb*=vec3(.68,.84,1.12); if(planet==2||planet==4)rgb*=.928;')
sun=sun.replace('float n=corona(an+.025*sin(5.*an+h*3.-time*.4),h);','''float n=corona(an+.025*sin(5.*an+h*3.-time*.4),h);
float cut=smoothstep(30.,75.,pr);
if(h<.45 && d>.98 && cut>.0){
    vec3 r=vec3(normalize(p)*12.,h*40.-time*.14);
    n=mix(n,1.42*(fb(r*vec3(1.,1.,.46))-.49)+.60*(fb(4.*r)-.47),cut);
}
n*=mix(1.,exp(-6.*h),cut);''').replace('    frag=vec4(halo,a);','    halo+=vec3(1.,.77,.49)*(1.-smoothstep(.0,2.4,pr))*exp(-sqr(l/(hot*.43))); frag=vec4(halo,a);')
star_vert=star_vert.replace('min(.26,(5.*scale)','min(.105,(1.65*scale)').replace('.071+1.18*pow(a,.79)','.088+1.26*pow(a,.72)').replace('(.314+.54*pow','(.37+.58*pow')
sky=sky.replace('level*galaxy','1.29*level*galaxy')
