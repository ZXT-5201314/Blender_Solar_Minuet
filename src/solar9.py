
"""Photosphere and magnetic activity. Time-compressed visual interpretation, not an observation."""
# Anchor spot pairs in the rotating Sun frame. Build the spots in a local tangent chart.
code="""
uniform mat3 spotBasis;
float windowAt(float x,float a,float b,float c,float d){
    return smoothstep(a,b,x)*(1.-smoothstep(c,d,x));
}
float spotDark(vec2 uv,vec2 ref,vec2 radii,float seed,float split){
    vec2 g=(uv-ref)/max(vec2(.0001),radii);
    float len=length(g);
    if(len>1.42)return 0.;
    g+=.27*vec2(fb(vec3(g*2.2,seed+time*.22)),fb(vec3(g.yx*2.,seed+6.+time*.14)))-.13;
    float phi=atan(g.y,g.x);
    float nib=fb(vec3(g*5.7,seed+time*.17))-.468;
    float fib=fb(vec3(cos(phi)*23.,sin(phi)*23.,len*3.-.4*time+seed));
    float r=length(g)+.32*nib+.19*(fib-.42)+.057*sin(phi*5.+seed+time*.4);
    float bridge=exp(-sqr((g.x-.28*g.y+.12*sin(g.y*7.+seed))/.098))*split;
    float dark=(.55+.55*(fib-.46))*(1.-smoothstep(.57,1.10,r))+
        .485*(1.-smoothstep(.33,.57,r+.038*sin(phi*7.+seed)));
    return clamp(dark*(1.-.82*bridge),.0,.996);
}
float small(vec2 q,float radius){
    return 1.-smoothstep(.35,1.24,length(q)/radius);
}
vec3 active(vec3 skyN,vec3 color){
    float on=windowAt(time,353.11,356.5,389.8,392.81)*smoothstep(38.,206.,pr);
    if(on<.0001)return color;
    vec3 q=spotBasis*invRot*skyN;
    if(q.z<.016)return color;
    vec2 z=q.xy;
    float a=windowAt(time,361.,370.9,374.09,382.8);
    float divided=smoothstep(371.8,375.45,time);
    float pulse=windowAt(time,370.36,372.23,372.64,375.35);
    float late=windowAt(time,373.3,373.97,374.31,377.6);
    float e=windowAt(time,356.2,361.4,365.93,372.18);
    float b=windowAt(time,376.,381.,383.4,389.12);
    float s=time-373.;
    vec2 u=vec2(.218-.015*a-.019*divided,.226+.012*a);
    vec2 v=vec2(.315+.049*a+.046*divided,.199-.005*a);
    float dim=0.;
    vec3 flare=vec3(0.);
    if(distance(z,vec2(.28,.21))<.32){
        float grow=.57+.61*a-.21*divided;
        dim=spotDark(z,u,vec2(.061,.049)*grow,3.,divided);
        dim=max(dim,spotDark(z,v,vec2(.041,.036)*(.43+.70*a+.21*divided),1.,.1));
        dim=max(dim,spotDark(z,u+vec2(-.044,.023)*(.7+.41*a+divided),vec2(.023,.020)*(.32+1.07*a+.15*divided),7.,.0));
        dim=max(dim,spotDark(z,u+vec2(.012,-.051),vec2(.024,.018)*(.14+.61*a+.74*divided),11.,.42));
        dim=max(dim,spotDark(z,mix(u,v,.53)+vec2(.0,-.013-.016*divided),vec2(.021,.015)*(.71+.51*a-.35*divided),8.,.0));
        dim=max(dim,spotDark(z,v+vec2(.037,.018),vec2(.015,.011)*(.27+.83*a),22.,.0));
        float grains=fb(vec3(z*86.,time*.33));
        vec2 center=mix(u,v,.52);
        vec2 p=z-center;
        float dist=length(p*vec2(.84,1.66));
        float belt=1.-smoothstep(.07,.18,dist);
        float wave=.012*sin(47.*p.x+time*.75)+.013*sin(16.*p.x+s);
        float ribbon=p.y+.22*p.x+.015*(grains-.5)+wave;
        float sharp=exp(-sqr((abs(ribbon)-(.007+.019*divided))/.0049));
        dim=max(dim,.90*smoothstep(.672,.81,grains)*belt*(.42+.58*a));
        float crest=exp(-sqr(dist/.097));
        flare+=vec3(1.,.72,.35)*(.3+grains)*crest*(.13+.41*a);
        flare+=vec3(1.,1.,.884)*crest*(pulse+.68*late)*(.38+1.42*sharp)*(.42+grains);
        flare+=vec3(1.,.93,.91)*exp(-sqr(length(p-vec2(.008,.006))/.024))*(2.9*pulse+1.2*late);
        float knots=0.;
        for(int i=0;i<18;i++){
            float n=float(i);
            vec2 pos=center+vec2(.135*cos(9.31*n+.32),.035*sin(n*3.76-.33)-.04*cos(9.31*n+.32))*(.32+.5*a+.44*divided);
            pos+=vec2(.012*sin(.47*s+n),.016*cos(.295*s+n))+.032*divided*vec2(sin(n),cos(n));
            knots+=small(z-pos,.0021+.0055*sqr(sin(n*45.+1.)))*(.59+.33*cos(n*2.29+.7*s));
        }
        dim=max(dim,min(.93,knots)*(.39+.61*a));
    }
    if(distance(z,vec2(-.322,-.158))<.235){
        vec2 p=z-vec2(-.322,-.158);
        vec2 pos=vec2(.03,.007)+vec2(.016,-.009)*e;
        dim=max(dim,spotDark(p,pos,vec2(.021,.027)*(.64+1.06*e+.68*b),6.,.57*e));
        dim=max(dim,spotDark(p,-pos,vec2(.036,.022)*(.44+.92*e+.38*b),16.,.21));
        dim=max(dim,spotDark(p,vec2(.053,-.021),vec2(.009,.013)*(.38+.8*e+b),11.,.0));
        dim=max(dim,spotDark(p,vec2(-.085,.012),vec2(.011,.012)*(.41+e),18.,.0));
        float fl=windowAt(time,361.15,362.45,362.83,365.77);
        float k=p.y+.011*sin(63.*p.x+2.*s)+.012;
        flare+=vec3(.96,.92,.72)*fl*exp(-sqr(length(p)/.059))*(.44+.87*exp(-sqr(k/.004)));
    }
    if(distance(z,vec2(.58,-.22))<.17){
        dim=max(dim,spotDark(z,vec2(.597,-.229),vec2(.016,.018)*(.72+.49*b),7.,.0));
        dim=max(dim,spotDark(z,vec2(.552,-.211),vec2(.012,.011)*(.45+b),9.,.0));
    }
    return mix(color,(color+flare*(1.-dim))*(1.-.981*dim),on);
}
"""
def integrate(source):
    return source.replace('float corona(float a,float r){',code+'float corona(float a,float r){').replace(
        'halo=mix(halo,c,a);','halo=mix(halo,active(local,c),a);')
