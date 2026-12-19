"""Magnifying lens. The map fixes the positions. The lens favours observed terrain."""
from tenth import *
PADS={'Phobos':(198,727,77),'Deimos':(198,727,77)}
DETS={}
for j,n,a,b in PAIRS:
    i=INDEX[n]
    x,y,r=PADS.get(n,(238,632,108))
    DETS[i]=(x,y,r,a,b,n,j)
def info(d):
    return {i:round(r*np.min(d['width'][(T>=a)&(T<b)])/W/MR[i]) for i,(x,y,r,a,b,n,j) in DETS.items()}
def envelope(i,t):
    x,y,r,a,b,n,j=DETS[i]
    return gate(t,a+.23,b-.26,.59)
def make(ui,sc):
    Plate,arc,spot,drawline,INK,GILT=ui
    for i,(x,y,r,a,b,n,j) in DETS.items():
        p=Plate(375,382)
        c=153
        m=154
        radius=r+19
        clr='#7f92a9'
        arc(p,c,m,radius,radius,0,clr,.8,-.32*pi,1.564*pi)
        arc(p,c,m,radius+5,radius+5,0,'#d4b57f',1.1,1.46*pi,1.85*pi)
        for a1 in (-.3,.0,.3,.6,.9,1.2,1.5):
            u=pi*a1;dx=np.cos(u);dy=np.sin(u)
            drawline(p,[(c+dx*(radius-2),m+dy*(radius-2)),(c+dx*(radius+5),m+dy*(radius+5))],clr,.71)
        size=24.
        p.pen('放大',c-62,m+radius+38,size,'xin','#cfb68a')
        p.pen(str(sc[i]),c+1,m+radius+37,size,'booki',INK)
        p.pen('倍',c+53,m+radius+38,size,'xin','#cfb68a')
        p.save('close'+n)
def install(Pass,shader,scale,mid,ctx,gl,extras):
    d,axes,local,moons,fallback=extras
    # Proteus, superellipsoid limb corresponding to the editable geometric model.
    shader=shader.replace('    if(planet>=13){','''    if(satellite==808 && d>.001){
        vec3 q=normalize(invRot*v);
        vec3 xyz=abs(q/vec3(1.025,.975,.933));
        float s=pow(dot(pow(xyz,vec3(2.4)),vec3(1.)),1./2.4);
        d*=s/(1.+.019*sin(q.x*7.+q.z*3.)*cos(q.y*5.-q.z));
    }
    if(planet>=13){''')
    shader=shader.replace('if(satellite==703||satellite==801){','''if(satellite==808){
        vec3 relief=textureLod(surface,tc,lod).rgb-textureLod(surface,tc,lod+2.3).rgb;
        photo+=vec3(.097)+.73*relief;
        photo+=vec3(.094*(fb(q*24.)-.49)+.082*(fb(q*133.)-.49));
    }
    if(satellite==701||satellite==702||satellite==704){
        vec3 relief=textureLod(surface,tc,lod).rgb-textureLod(surface,tc,lod+2.5).rgb;
        photo=vec3(.43)+(photo-vec3(.43))*1.23+.63*relief;
    }
    if(satellite==703||satellite==801){''')
    view=Pass(shader.replace('uniform vec3 center,light,tint;','uniform vec3 center,light,tint; uniform float detail;').replace('vec3(0.)),alpha);','vec3(0.)),alpha*detail);'))
    scales=info(d)
    view.set(surface=0,clouds=1,night=2,ringmap=3,secondary=4)
    blank=np.zeros((4,4),'f4')
    view.set(shadowsA=blank,shadowsB=blank)
    def frame(k):
        i=pair_idx[k]
        if i not in DETS:return
        t=T[k]
        opacity=envelope(i,t)
        if opacity<.001:return
        x,y,r,a,b,n,j=DETS[i]
        radius=scales[i]*W*MR[i]/d['width'][k]
        if radius>r+2:raise ValueError('lens radius')
        pix=radius*scale
        p=np.array([x,H-y])*scale
        offs,E=localmoons(DAYS[k],j)
        ix=np.searchsorted(np.flatnonzero(MNUM==j),i)
        u=-unit(offs[ix])@axes[k]
        z=UZ[i]@axes[k]
        v=unit(np.cross(z,u))
        lv=np.stack([u,v,z])
        if j in (7,8):
            a0={'Ariel':.92,'Umbriel':1.0,'Titania':.74,'Oberon':1.02,'Proteus':.16,'Triton':.47}[n]
            lv=np.array([[np.cos(a0),0.,np.sin(a0)],[0.,1.,0.],[-np.sin(a0),0.,np.cos(a0)]])@lv
        # Optical inserts use a separate look direction within the observed hemisphere.
        # Inclination/phase on the measured chart stay unchanged.
        if j==7 or n=='Proteus':
            az,tilt,roll,span={'Ariel':(.1,.45,2.15,1.15),'Umbriel':(1.66,.71,2.12,.59),
                'Titania':(.38,.49,2.13,.47),'Oberon':(-1.02,.52,2.13,.39),'Proteus':(.39,1.54,-.36,1.2)}[n]
            h=(t-a)/(b-a)-.5
            z0=tilt+.034*h
            ct,st=np.cos(z0),np.sin(z0)
            lv=rz(az-span*h)@np.array([[ct,0.,st],[0.,1.,0.],[-st,0.,ct]])@rz(roll)
        mt=moons.get(i,fallback);mt.use(0);fallback.use(4)
        center=np.r_[(p-mid)/pix,-12.]
        light=unit(local[k,0]-local[k,j])
        # Soft front fill, separate from the placement chart.
        light=unit(light+[0.,.07,.04 if n=='Umbriel' else .32])
        ctx.disable(gl.DEPTH_TEST)
        code=11 if n=='Titan' else 13 if j==4 else 12
        side=1.34*pix+3.
        view.quad(p,(side,side),focal=float(pix),center=center,light=light,tint=np.ones(3),invRot=lv,
              planet=code,R=1.,pixelRad=float(pix),texWidth=float(mt.width),ortho=True,time=float(t),satellite=int(ROWS[i]['code']),detail=float(opacity))
    return frame
