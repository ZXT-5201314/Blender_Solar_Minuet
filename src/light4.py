from shade3 import *
sky=sky.replace('uniform float time;','uniform float time,level;').replace('base+galaxy*.87','base+galaxy*.91*level')
star_vert=star_vert.replace('uniform float scale;','uniform float scale,level;').replace('col=tint*','col=level*tint*')
sun=sun.replace('float h=max(0.,l-pr)/max(pr,scale*14.);','float h=max(0.,l-pr)/max(pr,scale*10.5);')
# Analytic ellipse projected in space, with a stable pixel-width cross-section.
wire_v=preamble+"""
uniform float scale;
in vec3 pin,radial,along,ink;
in vec4 info;
out float light,opacity;
out vec3 stroke;
noperspective out float side;
void main(){
    float ang=info.x*(float(gl_VertexID/2)/256.-1.);
    vec3 p=pin-2.*sqr(sin(.5*ang))*radial+sin(ang)*along;
    vec3 v=cos(ang)*along-sin(ang)*radial;
    float z=-p.z;
    vec2 d=z*v.xy+v.z*p.xy;
    vec2 n=normalize(vec2(d.y,-d.x)+vec2(.0000001,0.));
    side=gl_VertexID%2==0?4.5:-4.5;
    float tail=exp(-abs(ang)*4.)*step(ang,0.);
    vec2 xy=focal*p.xy+z*n*(side*info.z*scale);
    gl_Position=vec4(2.*xy/resolution,z-.02,z);
    light=.88+.55*tail;
    opacity=info.y*clamp(pow(info.w/max(.04,z),.32),.28,1.42);
    stroke=ink;
}
"""
wire_f=preamble+"""
in vec3 stroke;
in float light,opacity;
noperspective in float side;
out vec4 frag;
void main(){
    float a=exp(-side*side*1.56)+.075*exp(-.15*side*side);
    frag=vec4(stroke,min(.92,a*light*opacity));
}
"""
spark_v=preamble+"""
in vec3 coords,sparkColor;
in vec2 st;
uniform float scale;
out vec3 shade;
out float flare;
void main(){
    float z=-coords.z;
    gl_Position=vec4(2.*coords.xy*focal/resolution,z-.02,z);
    gl_PointSize=st.x*scale*12.;
    shade=sparkColor;flare=st.y;
}
"""
spark_f=preamble+"""
in vec3 shade;
in float flare;
out vec4 frag;
void main(){
    vec2 u=(gl_PointCoord-.5)*12.;
    float r2=dot(u,u);
    vec3 c=shade*(1.08*exp(-.90*r2)+.25*exp(-.205*r2)+.044*exp(-.068*r2));
    c+=flare*shade*(.38*exp(-abs(u.x)*.85-abs(u.y)*9.)+.15*exp(-abs(u.y)*.85-abs(u.x)*9.));
    frag=vec4(c,1.);
}
"""
# A filmic grade, reciprocal halo only for main highlights.
finish=finish.replace('*.0063','*.0059')
sun=sun.replace('uniform float pr,scale,time,depth;', 'uniform float pr,scale,time,depth,hot;').replace('max(pr,scale*10.5)', 'max(pr,hot)').replace('    frag=vec4(halo,a);','''    halo+=brightest*1.55*exp(-sqr(l/(.79*hot)))*(1.-a);
    halo+=warm*.53*exp(-sqr(l/(1.38*hot)))*(1.-a);
    frag=vec4(halo,a);''')
globe=globe.replace('photo=(photo*1.35+.72*(photo-local))*tint;', 'photo=(photo*.96+.88*(photo-local))*tint;')
