"""Solar Minuet V14. GPU rendering and composition, using Blender camera samples."""
import time, sys, datetime, subprocess, os, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import families14 as arrange
import uranus,filament13
style='final'
# Prefer the discrete GPU on hybrid Windows machines. Other GPU vendors are supported by OpenGL.
if os.name=='nt':
    import ctypes
    try:
        driver=ctypes.WinDLL('nvcuda.dll')
        driver.cuInit(0)
    except OSError:
        pass
from tenth import *
import moderngl as gl
from PIL import Image, ImageFont, ImageDraw, ImageFilter
import imageio_ffmpeg as av
import light5 as shaders

scale=int(os.environ.get('MINUET_SCALE','1'))
dims=(W*scale,H*scale)
screen=np.array(dims,dtype=float)
mid=screen/2.
ctx=gl.create_standalone_context(require=330)
print('OpenGL:',ctx.info['GL_RENDERER'],'resolution',dims,flush=True)
tex=ctx.texture(dims,4,dtype='f2')
tex.repeat_x=False
tex.repeat_y=False
layer=ctx.framebuffer([tex],depth_attachment=ctx.depth_renderbuffer(dims))
picture=ctx.texture(dims,4)
picture.filter=(gl.LINEAR,gl.LINEAR)
result=ctx.framebuffer([picture])
ctx.enable(gl.PROGRAM_POINT_SIZE|gl.BLEND)
standard=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
ctx.blend_func=standard
class Pass:
    def __init__(self,frag,vert=shaders.quad,data=None):
        self.prog=ctx.program(vertex_shader=vert,fragment_shader=frag)
        self.va=ctx.vertex_array(self.prog,data or [])
        for k,v in [('resolution',dims),('scale',float(scale))]:
            if k in self.prog:self.prog[k].value=v
    def set(self,**kw):
        for k,v in kw.items():
            if isinstance(v,np.ndarray) and v.ndim==2:
                self.prog[k].write(np.ascontiguousarray(v.T,dtype='f4').tobytes())
            else:
                self.prog[k].value=tuple(v) if isinstance(v,np.ndarray) else v
    def quad(self,origin,half,**kw):
        self.set(origin=origin,halfsize=half,**kw)
        self.va.render(gl.TRIANGLE_STRIP,vertices=4)
def upload(im,mip=False):
    rgb=im.convert('RGBA')
    data=ctx.texture(rgb.size,4,rgb.tobytes())
    data.repeat_x=mip
    data.repeat_y=False
    if mip:
        data.build_mipmaps()
        data.filter=gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR
    return data
def texture(file):
    with Image.open(BASE/'textures'/file) as im:
        return upload(im,True)
# True orthographic orbit projection. Depth is still used for occultations.
shaders.spark_v=shaders.spark_v.replace('in vec3 coords','uniform float flatScale; in vec3 coords').replace('xy*focal/resolution','xy*(flatScale>0.?z*flatScale:focal)/resolution')
shaders.wire_v=shaders.wire_v.replace('in vec3 pin','uniform float flatScale; in vec3 pin').replace('vec2 d=z*v.xy+v.z*p.xy;', 'vec2 d=(flatScale>0.)?v.xy:z*v.xy+v.z*p.xy;').replace('vec2 xy=focal*p.xy','vec2 xy=(flatScale>0.?z*flatScale:focal)*p.xy')
shaders.wire_v=shaders.wire_v.replace('light=.86+.31*tail;','light=(.85+.23*tail)*(flatScale>0.?(.56+.76*smoothstep(-1.2,1.2,358.075-z)):1.);')
import starfield10
dust=starfield10.install(ctx,gl,Pass)
bridge=ctx.texture(dims,4)
bridgeF=ctx.framebuffer([bridge])
blendpass=Pass(shaders.overlay.replace('1.-uv.y','uv.y'))
anchor=shaders.globe.index('    if(planet==7 && pixelRad/scale>116.)')
end_ring=shaders.globe.index('    if (alpha<.001)',anchor)
body=Pass(shaders.globe[:anchor]+uranus.ring+shaders.globe[end_ring:])
import solar9
spot=solar9.integrate(shaders.sun)
sun=Pass(spot)
textpass=Pass(shaders.overlay)
finish=Pass(shaders.finish)
phi=np.repeat(np.linspace(0,2*pi,4097),2)
orbvbo=ctx.buffer(np.column_stack([np.cos(phi),np.sin(phi),phi]).astype('f4').tobytes())
path=Pass(shaders.orbit_frag,shaders.orbit_vert,[(orbvbo,'3f','phase')])
stardata,pairs,nsigns=skycatalog()
print('XHIP stars, constellation patterns',len(stardata),nsigns,flush=True)
idx=np.array([0,1,2,2,1,3])
threadbuf=ctx.buffer(np.repeat(pairs,4,0).astype('f4').tobytes())
threadidx=ctx.buffer((idx+4*np.arange(len(pairs))[:,None]).astype('i4').tobytes())
threads=Pass(shaders.thread_frag,shaders.thread_vert,[(threadbuf,'3f 3f','start','stop')])
threads.va=ctx.vertex_array(threads.prog,[(threadbuf,'3f 3f','start','stop')],index_buffer=threadidx)
starbuff=ctx.buffer(stardata.astype('f4').tobytes())
arrange.dim_stars(shaders)
stars=Pass(shaders.star_frag,shaders.star_vert,[(starbuff,'3f 2f','direction','attr')])
maps=[texture(file) for file in FILES]

cloud=texture('8k_earth_clouds.jpg')
night=texture('8k_earth_nightmap.jpg')
ring=texture('8k_saturn_ring_alpha.png')
cloud.use(1);night.use(2);ring.use(3)
body.set(surface=0,clouds=1,night=2,ringmap=3)

moontextures={INDEX[n]:texture(name) for n,name in SHEETS.items()}
surface2={i:texture(nm) for i,nm in [(1,'mercury-normal.png'),(4,'mars-normal.png'),(2,'venus-clouds.jpg'),(5,'jupiter.jpg'),(6,'saturn.jpg')]}
body.set(secondary=4)
moonmap=texture('moon.jpg')
empty=np.zeros((4,4),'f4')
d=shoot()
if os.environ.get('MINUET_SOLVE')!='1':
    data=np.load(os.environ.get('MINUET_CAMERA') or DATA_DIR/'camera.npz',allow_pickle=False)
    for name in ('axes','eye','fov','xyz','width','spin','refAxes','refWidth','refFov','refEye'):d[name]=data[name]
# The editable heliocentric scene stays linear underneath the final graphic dissolve.
d['xyz'][:,1:,:]+=WANDER[:,1:,:]-XYZ[:,1:,:]
arr=lambda a,b:np.concatenate((a,b),axis=0)
axes=arr(d['axes'],d['refAxes'])
width=arr(d['width'],d['refWidth'])
normscale=10./width
focal=W*.5/np.tan(.5*np.deg2rad(arr(d['fov'],d['refFov'])))
# Physical solids remain linear. A single per-frame unit change keeps depth precision at both extremes.
local=np.einsum('fji,fik->fjk',arr(d['xyz'],d['xyz'])-arr(d['eye'],d['refEye'])[:,None,:],axes)*normscale[:,None,None]
radii=RADII[None,:]*normscale[:,None]
depth=-local[:,:,2]
size=radii*focal[:,None]/np.maximum(.00001,depth)
locations=local[:,:,:2]*focal[:,None,None]/np.maximum(.00001,depth[:,:,None])+[W/2,H/2]
size[np.flatnonzero(HAS_BOARD)]=radii[np.flatnonzero(HAS_BOARD)]*(W/10.)
locations[np.flatnonzero(HAS_BOARD)]=local[np.flatnonzero(HAS_BOARD),:,:2]*(W/10.)+[W/2,H/2]
restricted=(T>=73.)&(CLOCK<cut.SOL+16.)
special={j:np.array([INDEX[n] for n in LABELS[j]]) for j in LABELS}
arrange.align(d,local,depth,locations,focal)
d['refXY']=locations[TOTAL:]
unitRot=ROT[None,:,:,:]@rz(arr(d['spin'],d['spin']))
inv=np.einsum('fjik,fil->fjkl',unitRot,axes)
sun.set(spotBasis=inv[round(390.8*FPS),0].T)
plasma=filament13.install(Pass,gl,ctx,standard,inv,FPS)
gal=np.array([[-.05487556,-.87343709,-.48383502],[.49410943,-.44482963,.74698224],[-.86766615,-.19807637,.45598378]])
mcol=np.array([list(bytes.fromhex(LOOK.get(r['name'],(.0,'cdd8f1'))[1])) for r in ROWS])/255.
ordr=np.array([r['name'] for r in ROWS])
wirebuf=ctx.buffer(reserve=600*16*4)
shaders.wire_f=shaders.wire_f.replace('in vec3 stroke;', 'uniform float bufferLeft; uniform float scale; in vec3 stroke;').replace('frag=vec4(stroke,','''vec2 q=gl_FragCoord.xy/scale;
    float zone=1.-smoothstep(26.,112.,abs(q.y-696.));
    float left=1.-smoothstep(298.+zone*223.,515.+zone*114.,q.x);
    a*=1.-bufferLeft*left*.95;
    frag=vec4(stroke,''')
wires=Pass(shaders.wire_f,shaders.wire_v,[(wirebuf,'3f 3f 3f 3f 4f /i','pin','radial','along','ink','info')])
dotbuf=ctx.buffer(reserve=1100*8*4)
dots=Pass(shaders.spark_f,shaders.spark_v,[(dotbuf,'3f 3f 2f','coords','sparkColor','st')])
import lens10
close=lens10.install(Pass,shaders.globe,scale,mid,ctx,gl,(d,axes,local,moontextures,moonmap))
def paths(k,p,abc,E,colors,opacities,thick):
    if len(p)==0:return
    u=abc[:,1]@axes[k]*normscale[k]
    v=abc[:,2]@axes[k]*normscale[k]
    a=norm(u)
    X=u*np.cos(E[:,None])+v*np.sin(E[:,None])
    Y=v*np.cos(E[:,None])-u*np.sin(E[:,None])
    factor=np.maximum(6.,norm(p-X))
    span=np.ones(len(a))*pi
    idx=(norm(p)<a*0.14)&(norm(p)<90.)
    span[idx]=np.minimum(pi,5.*norm(p[idx])/a[idx])
    data=np.column_stack((p,X,Y,colors,span,opacities,thick,np.clip(factor,6.,150.)))
    wirebuf.write(data.astype('f4').tobytes())
    wires.set(focal=focal[k]*scale)
    wires.va.render(gl.TRIANGLE_STRIP,vertices=1026,instances=len(a))
# Separate temporal stroke with a soft cubic fade into its own actual path.
wake_v=shaders.wire_v.replace('float ang=info.x*(float(gl_VertexID/2)/256.-1.);',
    'float tau=float(gl_VertexID/2)/32.; float ang=info.x*(tau-1.);')
assert 'float tau=' in wake_v
wake_v=wake_v.replace('opacity=info.y*clamp(', 'opacity=info.y*smoothstep(0.,1.,tau)*clamp(')
wakepass=Pass(shaders.wire_f,wake_v,[(wirebuf,'3f 3f 3f 3f 4f /i','pin','radial','along','ink','info')])
def wakes(k,p,abc,E,gap,colors,opacities,thick):
    u=abc[:,1]@axes[k]*normscale[k];v=abc[:,2]@axes[k]*normscale[k]
    co=np.cos(E[:,None]);si=np.sin(E[:,None])
    X=u*co+v*si;Y=v*co-u*si
    b=np.column_stack((p,X,Y,colors,gap,opacities,thick*1.34,np.clip(norm(p-X),6.,150.)))
    wirebuf.write(b.astype('f4').tobytes())
    wakepass.set(focal=focal[k]*scale,flatScale=0.,bufferLeft=0.)
    wakepass.va.render(gl.TRIANGLE_STRIP,vertices=66,instances=len(E))
def dots_pass(k,buf):
    if buf:
        buf=np.vstack(buf).astype('f4')
        if len(buf):
            ctx.blend_func=gl.ONE,gl.ONE
            dotbuf.write(buf.tobytes())
            dots.set(focal=focal[k]*scale)
            dots.va.render(gl.POINTS,vertices=len(buf))
            ctx.blend_func=standard
def compute(k):
    # A marker is screen-space light only. No solid is scaled up to become visible.
    area=d['phase'][k]
    phi=np.where(size[k,1:]>0.,1.-ease(size[k,1:],1.9,11.0),0.)
    points=[]
    pts=(depth[k,1:]>.01)&(phi>0.)
    if restricted[k]:pts&=(np.arange(1,9)==area)
    if np.any(pts):
        col=(TONE[1:]*.55+.262)*phi[:,None]
        mood=np.array([2.1,2.4,2.6,2.26,2.95,2.64,2.53,2.42])
        mood[:4]*=(1.-.31*ease(width[k]/AU,8.,60.))
        if area>0:mood[area-1]*=1.14
        points.append(np.column_stack((local[k,1:],col,mood,np.ones(8)))[pts])
    satellites=[]
    obs={}
    for j in range(3,9):
        if restricted[k] and j!=area:continue
        if chorus.replaced[j]>.999999:continue
        if depth[k,j]<-4.0 and area!=j:continue
        idx=np.flatnonzero(MNUM==j)
        a=MA[idx]*normscale[k]
        pix=a*focal[k]/max(.012,depth[k,j])
        keep=(pix>.48)&(pix<1.e6)
        if not np.any(keep):continue
        offs,E=localmoons(DAYS[k],j)
        idx=idx[keep]
        rel=offs[keep]@axes[k]*normscale[k]
        center=local[k,j]+rel
        px=pix[keep]
        radius=MR[idx]*normscale[k]
        pr=radius*focal[k]/np.maximum(.01,-center[:,2])
        if HAS_BOARD[k]:pr=radius*(W/10.)
        isbig=MR[idx]>60.
        shade=np.where(MR[idx]>600.,.417,np.where(isbig,.245,.139))
        if j in (3,4):shade[:]=.46
        if j==5:shade=np.where(isbig,.38,.086)
        if j==6:shade=np.where(isbig,.31,.041)
        shade*=ease(px,.5,8.)*(1.-ease(px,5500.,60000.))*np.where(isbig,1.16,1.39)
        volume=1. if j==area or j<=4 else .22
        if j>4:
            volume*=float(.05+.95*ease(np.max(px),40.,209.))
        shade*=volume*.86*(1.-ease(pr,12.,66.))*(1.-ease(px,1650.,4300.))
        if j in HOLD:
            for ta,tb in (HOLD[j],ECHO[j]):
                shade*=1.+(.86 if j==6 else .66 if j==5 else 1.82)*gate(T[k],ta-1.5,tb+1.5,1.5)*(~isbig)
        trk=np.where(isbig,.97,.76)
        if j in (3,4):trk[:]=1.14
        if j in (7,8):trk*=1.+.12*(1.-GUIDE[k])
        ink=(.52*mcol[idx]+np.array([.175,.256,.393]))*np.array([.9,.98,1.08])
        here=GUIDE[k] if j in special else 0.
        if here>0:
            featured=np.isin(idx,special[j])
            focus=(idx==pair_idx[k])*FOCUS[k]
            # Different ink weights distinguish the current orbit from the whole family.
            shade*=1.-here*.63
            shade[featured]=shade[featured]*(1.-here)+here*(.47+.22*focus[featured])
            trk[featured]+=here*(.14+.28*focus[featured])
            ink=ink*(1.-focus[:,None])+np.array([1.,.77,.44])*focus[:,None]
        shade*=1.-chorus.replaced[j]
        satellites.append((j,idx,center,rel,radius,pr,E[keep],shade,trk,ink))
        a=ease(px,1.,13.)*(1.-ease(pr,1.,4.8))*np.where(isbig,1.49,.94)
        a*=volume*.82
        if j in (5,6,7,8):a*=.33+.67*ease(px,5.,30.)
        if here>0:
            a*=1.-.61*here
            a[featured]=a[featured]*(1.-here)+here*(.92+.26*focus[featured])
        a*=1.-chorus.replaced[j]
        boost=0.
        if j in HOLD and area==j and not HAS_BOARD[k]:
            boost=max(gate(T[k],ta-1.2,tb+1.1,1.14) for ta,tb in (HOLD[j],ECHO[j]))
            a*=1.+boost*np.where(isbig,.032,.16 if j!=6 else .11)
        region=(a>.007)&(-center[:,2]>.007)
        if np.any(region):
            dotr=np.where(isbig,3.49,1.36+boost*(.26 if j!=6 else .19))
            if j in (3,4):dotr[:]=4.05
            if here>0:dotr[featured]=dotr[featured]*(1.-here)+here*(3.82+focus[featured]*.91)
            points.append(np.column_stack((center,a[:,None]*mcol[idx],dotr,.33*isbig))[region])
        if size[k,j]>5.:
            vec=unit(local[k,0]-local[k,j])
            along=rel@vec
            sh=norm(rel-vec*along[:,None])
            hits=np.flatnonzero((along>0.)&(sh<radii[k,j]+radius)&(pr>1.))
            a=np.zeros((8,4))
            for ix,m in enumerate(sorted(hits,key=lambda i:-pr[i])[:8]):
                a[ix,:3]=rel[m]/radii[k,j]
                a[ix,3]=radius[m]/radii[k,j]
            obs[j]=a
    return satellites,points,obs
# Each miniature system is centred on the host, without moving any ascending nodes.
# At a fixed overview scale the nearest orbits would be smaller than a pixel.
GROUPS=[]
for gid,extent,base,weight,color in [
    (3,.84,20000.,.265,(.78,.85,1.)),(4,.93,7100.,.206,(1.,.71,.59)),
    (5,3.94,1230000.,.041,(.83,.78,.69)),(6,4.67,1410000.,.022,(.92,.8,.69)),
    (7,4.61,970000.,.082,(.49,.82,.86)),(8,5.48,1650000.,.091,(.56,.69,1.))]:
    ids=np.flatnonzero(MNUM==gid)
    semi=MA[ids]
    ratio=extent*AU*np.log1p(semi/base)/(np.log1p(semi.max()/base)*semi)
    if gid>4:
        # A continuous core gives the regular inner moons enough room to resolve.
        rmin=.43*AU*np.log1p(semi/65000.)/np.log1p(semi.max()/65000.)
        ratio+=rmin/semi
    GROUPS.append((gid,ids,ratio,weight,np.array(color)))
chorus=arrange.Companions(globals(),style)
def smoothcoords(p,sub):
    delta=np.gradient(p,axis=0)
    a=np.arange(sub,dtype=float)[None,:,None]/sub
    d=(1.-a)
    res=d*d*((1.+2*a)*p[:-1,None,:]+a*delta[:-1,None,:])+a*a*((3.-2.*a)*p[1:,None,:]-d*delta[1:,None,:])
    return np.vstack([res.reshape(-1,3),p[-1]])

ribbons={}
for sec,beg,end in [(0,43.5,61.1),(1,405.5,GALAXY+3.)]:
    i,l=round(beg*FPS),round(end*FPS)
    for j in range(5 if sec==0 else 9):
        div=3 if 0<j<5 else 1
        pt=smoothcoords((WANDER[i:l,j]+SUN[i:l])/AU,div)
        z=np.arange(len(pt))/div+i
        buff=ctx.buffer(np.repeat(np.column_stack([pt,np.gradient(pt,axis=0),z]),2,axis=0).astype('f4').tobytes())
        ribbons[sec,j]=[i,div,buff,Pass(shaders.ribbon_frag,shaders.ribbon_vert,[(buff,'3f 3f f','point','velocity','frame')])]
def tracking(k,t):
    if 51.35<t<61.1:sec=0
    elif ESC<t<GALAXY+2.4:sec=1
    else:return
    fade=gate(t,51.35,61.1,1.65) if sec==0 else gate(t,ESC,GALAXY+2.4,1.36)
    if fade<.0004:return
    if sec==1:fade*=.26+.19*ease(t,421.4,424.16)
    ctx.blend_func=gl.ONE,gl.ONE
    for j in range(5 if not sec else 9):
        start,div,buf,strip=ribbons[sec,j]
        span=([7.4,4.55,6.05,7.4,8.4] if sec==0 else [8.,.22,.31,.6,1.17,9.5,11.6,12.5,13.7])[j]*FPS
        first=max(start,k-int(span)-1)
        if first>=k:continue
        line=(1.04 if sec==0 else 1.07)*scale
        light=([.36,.58,.72,.84,.63] if sec==0 else [.35,.06,.08,.11,.22,.84,.89,.92,.91])[j]
        color=TONE[j].copy()
        if j==1:color=np.array([.97,.68,.49])
        eye=(d['eye'][k]+d['target'][k]+SUN[k])/AU
        strip.set(view=axes[k].T,eye=eye,focal=focal[k]*scale,thickness=float(line),now=float(k),history=float(span),
                  dist=norm(eye-SUN[k]/AU),color=color,opacity=float(fade*light*.92))
        strip.va.render(gl.TRIANGLE_STRIP,first=2*(first-start)*div,vertices=2*((k-first)*div+1))
    ctx.blend_func=standard
def exposure(k,sk):
    t=sk/FPS
    layer.use()
    layer.depth_mask=True
    mist=float(1.-ease(t,GALAXY-.4,GALAXY+2.6))
    layer.clear(.0075*mist,.009*mist,.022*mist,1.,depth=1.)
    ctx.disable(gl.DEPTH_TEST)
    s=EQ@d['sky'][sk]
    # The far star sphere is a separate exposure, with a wider field in telescope shots.
    fs=scale*d['skyF'][sk]
    f=scale*focal[k]
    flat=k<TOTAL and bool(HAS_BOARD[k])
    flatScale=float(W*scale/10.) if flat else 0.
    dots.set(flatScale=flatScale);wires.set(flatScale=flatScale,bufferLeft=float(BOARD[sk]))
    if flat:f=flatScale
    chorus.prepare(k,sk)
    j0=0 if k>=TOTAL else int(d['phase'][k])
    crowded=(1.-ease(width[k]/1e6,125.,620.)) if j0 in (5,6,7,8) else 0.
    level=float((1.03-.13*ease(width[k]/AU,.07,3.48))*(1.-crowded*(.74-.23*GUIDE[sk]))*(1.-.95*ease(t,GALAXY,GALAXY+4.)))

    ctx.blend_func=gl.ONE,gl.ONE
    level*=1.-.054*max(arrange.WIDE[sk],PASS[sk])
    dust(s,fs,.69*level)
    olda=(EQ@d['sky'][max(sk-1,0)]).T
    if sk>0 and pair_idx[sk]!=pair_idx[sk-1]:olda=s.T
    stars.set(basis=s.T,oldbasis=olda,focal=fs,level=level*float(1.54-.38*crowded-.3*ease(t,ESC-2.,ESC+4.)))
    stars.va.render(gl.POINTS)
    vis=.037*ease(width[k]/AU,1.,14.)*(1.-ease(t,ESC,GALAXY))+.047*gate(t,40.,58.,3.)
    if vis>.002:
        threads.set(basis=s.T,focal=fs,opacity=float(vis))
        threads.va.render(gl.TRIANGLES)
    ctx.blend_func=standard
    ctx.enable(gl.DEPTH_TEST)
    if k>=TOTAL:
        ids=HOST[sk][HOST[sk]>0]
        sats=[];obs={}
        points=[np.column_stack((local[k,ids], TONE[ids]*.48+.32, np.full(len(ids),3.65),np.ones(len(ids))))]
    else:sats,points,obs=compute(k)
    body.set(shadowsA=empty,shadowsB=empty)
    for j,idx,center,rel,radius,pr,E,shade,trk,ink in sats:
        for ix in np.flatnonzero((pr>.52)&(-center[:,2]>.01)):
            pix=pr[ix]*scale
            p=mid+center[ix,:2]*f/(1. if flat else -center[ix,2])
            side=1.57*pix+3.
            if np.any((p<-side)|(p>screen+side)):continue
            i=idx[ix]
            u=-unit(rel[ix])
            z=UZ[i]@axes[k]
            lv=np.stack([u,np.cross(z,u),z])
            if j==3:lv=rz(-.17)@lv
            if j in (7,8) and ordr[i] in SHEETS:
                a0={'Ariel':.92,'Umbriel':1.0,'Titania':.74,'Oberon':1.02,'Proteus':.16,'Triton':.47}[ordr[i]]
                # Point the illuminated view at the mapped hemisphere; surface registration is illustrative.
                lv=np.array([[np.cos(a0),0.,np.sin(a0)],[0.,1.,0.],[-np.sin(a0),0.,np.cos(a0)]])@lv
            light=unit(local[k,0]-center[ix])
            along=light@rel[ix]
            lit=1.
            if along<0.:
                lit=.145+.855*ease(norm(rel[ix]-light*along)/radii[k,j],.95,1.05)
            mt=moontextures.get(i,moonmap)
            mt.use(0)
            body.set(satellite=int(ROWS[i]['code']) if i in moontextures else 0)
            moonmap.use(4)
            code=10 if j==3 else 11 if ordr[i]=='Titan' else 13 if j==4 else 12
            body.quad(p,(side,side),focal=f,center=center[ix],light=light,tint=mcol[i]*lit,invRot=lv,
                      planet=code,R=radius[ix],pixelRad=pix,texWidth=float(mt.width),ortho=flat,time=t)
    for j in (np.argsort(-depth[k]) if t<GALAXY+2.7 else []):
        j=int(j)
        if k>=TOTAL and j not in (0,*HOST[sk]):continue
        if k<TOTAL and restricted[k] and j!=j0:continue
        if depth[k,j]<.01 or (j and size[k,j]<.24):continue
        p=locations[k,j]*scale
        r=size[k,j]*scale
        side=r*(3.86 if j==6 else 2.72 if j==7 else 1.57)+6*scale
        if j==0:
            r=max(.08,r)
            side=r+max(r,scale*23)*12.
        if np.any((p<-side)|(p>screen+side)):continue
        maps[j].use(0)
        body.set(satellite=0)
        surface2.get(j,maps[j]).use(4)
        if j==0:
            ctx.blend_func=gl.ONE,gl.ONE_MINUS_SRC_ALPHA
            layer.depth_mask=False
            sun.quad(p,(side,side),pr=r,time=float(src[sk]),depth=depth[k,0],invRot=inv[k,0],hot=float((5.5+2.*ease(width[k]/AU,.42,2.65)-2.*ease(width[k]/AU,7.,38.))*scale))
            ctx.blend_func=standard
            plasma(float(t),k,p,r)
            layer.depth_mask=True
        else:
            light=unit(local[k,0]-local[k,j])
            if j in obs:body.set(shadowsA=obs[j][:4].T,shadowsB=obs[j][4:].T)
            else:body.set(shadowsA=empty,shadowsB=empty)
            body.quad(p,(side,side),focal=f,center=local[k,j],light=light,tint=TONE[j],invRot=inv[k,j],planet=j,R=radii[k,j],
                      pixelRad=r,texWidth=float(maps[j].width),ortho=flat,time=t)
    layer.depth_mask=False
    if t<GALAXY+2.7:
        fade=(1.-.60*gate(t,51.,61.,2.)-.72*ease(t,ESC,ESC+4.))
        # Preserve a faint moving ecliptic reference in the two travelling shots.
        if k<TOTAL:fade=max(fade,.91*float(gate(t,409.9,423.44,1.37)))
        mag=MULTIPLIER[sk]
        mask=PA*mag*AU/width[k]
        op=(.328-.023*max(arrange.WIDE[sk],PASS[sk]))*fade*(.6+.4*ease(mask,.01,.07))*(1.-ease(np.maximum(0,size[k,1:]),21.,112.))
        op*=ease(width[k]/AU,.00063,.024)
        draw=(op>.003)&(mask<12.)
        if k>=TOTAL:
            draw=np.isin(np.arange(1,9),HOST[sk])
            op[:]=.443
        elif restricted[k]:draw[:]=False
        if np.any(draw):
            cm=TONE[1:]*.35+np.array([.31,.345,.407])
            paths(k,local[k,1:][draw],PLANES[draw]*mag[draw,None,None],EA[sk,draw],cm[draw],op[draw],.89*np.ones(draw.sum()))
        for j,idx,center,rel,radius,pr,E,shade,trk,ink in sats:
            draw=shade>.001
            if np.any(draw):paths(k,center[draw],SAT[idx[draw]],E[draw],ink[draw],shade[draw],trk[draw])
        chorus.draw(k,sk,points)
        tracking(k,t)
        dots_pass(k,points)
        if flat:close(k)
    layer.depth_mask=True
    ctx.disable(gl.DEPTH_TEST)
    if t>GALAXY-.76 and t<CREDITS+.6:
        galaxy_frame(k,t)
    result.use()
    tex.build_mipmaps(0,7)
    tex.use(0)
    finish.quad(mid,mid)
# Each portrait has its own motion, phase angle and focal length.
PORTRAITS=(
 (3,8.,1480.,524.,487.,-71.,46.,-.19,[-1.,.39,-.41],.031),
 (6,220.,472.,540.,226.,56.,-38.,.13,[.97,.56,.18],.037),
 (5,161.,1488.,524.,482.,-46.,54.,.18,[-.9,.38,-.09],.029),
 (7,276.,442.,530.,294.,27.,-24.,-.42,[.85,.44,.28],-.027),
 (8,336.2,1484.,494.,405.,-49.,53.,.25,[-.97,.28,.48],.047),
 (4,120.,418.,550.,435.,37.,-51.,-.33,[.99,.39,-.32],.037),
 (10,24.,518.,546.,288.,61.,-39.,.05,[.95,.24,.54],.009))
def coda(k):
    t=k/FPS
    if t<PORTRAIT:
        s=starfield10.farewell_view(gal,t-CREDITS)
        fs=1158.*scale
        layer.use();layer.depth_mask=True
        layer.clear(.006,.005,.008,1.,depth=1.)
        ctx.disable(gl.DEPTH_TEST);ctx.blend_func=gl.ONE,gl.ONE
        dust(s,fs,.61,True)
        stars.set(basis=s.T,oldbasis=s.T,focal=fs,level=1.87)
        stars.va.render(gl.POINTS);ctx.blend_func=standard
        result.use();tex.build_mipmaps(0,7);tex.use(0);finish.quad(mid,mid)
        return
    if t>CLEAN_END:
        result.use();result.clear(0.,0.,0.,1.);return
    index=np.searchsorted(JUNCTIONS,t,side='right')-1
    beg=JUNCTIONS[index];end=(JUNCTIONS+(CLEAN_END,))[index+1]
    j,base,x,y,rad,dx,dy,tilt,light,omega=PORTRAITS[index]
    u=(t-beg)/(end-beg)
    a=round(base*FPS)
    layer.use();layer.depth_mask=True
    layer.clear(0.,0.,0.,1.,depth=1.)
    ctx.disable(gl.DEPTH_TEST)
    stars.prog["halos"].write(chorus.zero.tobytes())
    s=EQ@d['sky'][a]@rz((t-beg)*.0016)
    fs=scale*2460.
    ctx.blend_func=gl.ONE,gl.ONE
    dust(s,fs,.53)
    stars.set(basis=s.T,oldbasis=s.T,focal=fs,level=.53)
    stars.va.render(gl.POINTS);ctx.blend_func=standard
    p=np.array([x+u*dx,H-(y+u*dy)])*scale
    pix=rad*(1.+(.5-u)*.072)*scale
    side=(2.9 if j in (6,7) else 1.3)*pix
    mt=moonmap if j==10 else maps[j]
    mt.use(0);surface2.get(j,mt).use(4)
    body.set(satellite=0,shadowsA=empty,shadowsB=empty)
    mat=(rz(-1.58)@np.array([[1.,0.,0.],[0.,0.,-1.],[0.,1.,0.]]) if j==10 else inv[a,j])
    rot=rz((t-beg)*omega)@mat@rz(tilt)
    body.quad(p,(side,side),focal=float(pix),center=np.r_[(p-mid)/pix,-12.],
              light=unit(np.array(light)),tint=TONE[j] if j<10 else np.array([1.,.986,.979]),invRot=rot,
              planet=j,R=1.,pixelRad=float(pix),texWidth=float(mt.width),ortho=True,time=t)
    result.use();tex.build_mipmaps(0,7);tex.use(0);finish.quad(mid,mid)
def render(k):
    if T[k]>=CREDITS:coda(k)
    elif 0.<PASS[k]<1.:
        exposure(k,k)
        ctx.copy_framebuffer(bridgeF,result)
        exposure(k+TOTAL,k)
        bridge.use(0)
        blendpass.quad(mid,mid,opacity=float(1.-PASS[k]))
    elif PASS[k]>=1.:exposure(k+TOTAL,k)
    else:exposure(k,k)
    if 'titles' in globals():titles(k)
from galactic10 import install
galaxy_frame=install(ctx,Pass,gl,mid,scale,standard)
from plates10 import cuts
# Hairlines join numbered names to projected centres without colliding with the type.
leads=Pass(shaders.preamble+"""
uniform vec2 fromP,toP;
uniform float energy,weight,scale;
out vec4 frag;
void main(){
 vec2 v=toP-fromP;
 float s=clamp(dot(gl_FragCoord.xy-fromP,v)/max(.001,dot(v,v)),0.,1.);
 float r=length(gl_FragCoord.xy-fromP-s*v)/scale;
 frag=vec4(mix(vec3(.63,.76,.9),vec3(1.,.83,.55),weight),energy*exp(-r*r*2.5));
}
""")
def leader(pt,target,fade,m):
    direction=target-pt
    length=np.linalg.norm(direction)
    q=direction/max(.001,length)
    safe=min(45./max(.01,abs(q[0])),20./max(.01,abs(q[1])))
    if length<safe+14.:return
    point1=(pt+q*(9.+5.*m))*scale;point2=(target-q*safe)*scale
    point1[1]=dims[1]-point1[1];point2[1]=dims[1]-point2[1]
    extent=np.abs(point2-point1)*.5+scale*3.
    leads.quad((point1+point2)*.5,extent,fromP=point1,toP=point2,energy=float((.42+.46*m)*fade),weight=float(m))
d['leader']=leader
titles=cuts(upload,textpass,scale,d)
