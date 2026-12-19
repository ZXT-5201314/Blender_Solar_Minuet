"""Solar Minuet 14, based on V11. Host-locked companion layers, units in kilometres and 1920-wide logical pixels."""
import numpy as np

from tenth import (solve, T, FPS, MNUM, MA, ME, MR, MP, SAT, TOTAL, HOST, PASS, GUIDE, DAYS,
                   W,H, AU, INDEX, LABELS, ease, gate, localmoons, HAS_BOARD)
IDS={j:np.flatnonzero(MNUM==j) for j in range(3,9)}
NAMES={j:np.isin(ix,([INDEX[n] for n in LABELS[j]] if j in LABELS else ix)) for j,ix in IDS.items()}
assert sum(map(len,IDS.values()))==456 and sum(map(np.sum,NAMES.values()))==16
SPEED=np.abs(np.gradient(DAYS))
# Frozen time windows for unchanged lenses. Corridors are read from the original frame clock.
WIDE=gate(T,36.7,68.8,1.55)+gate(T,406.0,428.65,1.75)
FAMILY=gate(T,410.85,423.23,1.39)
# A soft stellar exposure mask. Only stellar light behind the family is affected.
def dim_stars(sh):
    key='frag=vec4(col*a,1.);'
    assert key in sh.star_frag
    sh.star_frag=sh.star_frag.replace('in vec3 col;', 'uniform vec4 halos[6]; in vec3 col;').replace(key,'''
      float attenuation=0.;
      for (int i=0;i<6;i++) {
        vec4 h=halos[i];
        if (h.w>0.) {
          vec2 d=(gl_FragCoord.xy-h.xy)/max(h.z,1.);
          attenuation=max(attenuation,h.w*(1.-smoothstep(.14,1.7,dot(d,d))));
        }
      }
      frag=vec4(col*a*(1.-attenuation),1.);''')

def motion(p):
    # Match the two native ellipses, then start turning after the handoff.
    return p*float(ease(p,.05,.18))

def rigid_poses(A,B):
    """Track a continuous quaternion branch even when cameras face exactly opposite ways."""
    def polar(M):
        u,_,v=np.linalg.svd(M.astype('f8'))
        return u@v
    ids=np.flatnonzero((PASS>0.)&(PASS<1.))
    out={}
    prev=-5
    for k in ids:
        a=polar(A[k]); b=polar(B[k]); m=a.T@b
        # Davenport matrix (vector, scalar). Its principal eigenvector is a unit quaternion.
        v=np.array([m[2,1]-m[1,2],m[0,2]-m[2,0],m[1,0]-m[0,1]])
        mat=np.zeros((4,4)); tr=m.trace()
        mat[:3,:3]=m+m.T-tr*np.eye(3)
        mat[:3,3]=mat[3,:3]=v;mat[3,3]=tr
        q=np.linalg.eigh(mat)[1][:,-1]
        if (q@last<0 if k==prev+1 else q[3]<0):q=-q
        last=q;prev=k
        length=np.linalg.norm(q[:3])
        if length<1e-10:
            out[k]=a;continue
        x,y,z=q[:3]/length
        J=np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
        theta=2*np.arctan2(length,q[3])
        def spin(x):return a@(np.eye(3)+np.sin(x)*J+(1.-np.cos(x))*(J@J))
        assert np.abs(spin(theta)-b).max()<2.e-8
        out[k]=spin(theta*motion(PASS[k]))
        assert np.abs(out[k].T@out[k]-np.eye(3)).max()<1.e-9
    return out

def align(d,local,depth,locations,focal):
    # Match both cameras on the SAME parent during the short crossfade. Use a true camera pan
    # at the parent's depth, applied to all nine bodies, rather than moving individual satellites.
    sel=np.flatnonzero((PASS>0.)&(PASS<1.))
    for k in sel:
        j=int(d['phase'][k])
        if j<3 or j not in HOST[k]:continue
        a,b=k,k+TOTAL
        if min(depth[a,j],depth[b,j])<.1:continue
        p=PASS[k]
        v=locations[b,j]-locations[a,j]
        if np.linalg.norm(v)>270.:continue
        for row,q in ((a,p),(b,p-1.)):
            local[row,:,:2]+=v*q*depth[row,j]/focal[row]
            locations[row]=local[row,:,:2]*focal[row]/np.maximum(.00001,depth[row,:,None])+[W/2,H/2]

class Companions:
    def __init__(self,env,style):
        self.e=env
        self.style=style
        self.poses=rigid_poses(env["axes"][:TOTAL],env["axes"][TOTAL:])
        self.factor={'whisper':.62,'clear':1.,'final':.86}[style]
        self.zero=np.zeros((6,4),'f4')
        self.ranges={j:(ratio,gain,ink) for j,ids,ratio,gain,ink in env['GROUPS']}
        self.frames=0
        self.total=0
        self.largest=0
        self.error=0.
        self.finale=0
        self.points_only=0
        self.expanding=0
        self.profile=[]
        self.presence=np.zeros(9,dtype='i8')
    def prepare(self,k,sk):
        e=self.e; ref=k>=TOTAL
        self.replaced=np.zeros(9)
        self.groups=[]
        masks=self.zero.copy()
        phase=int(e['d']['phase'][sk])
        p=float(PASS[sk])
        at=T[sk]
        if not HAS_BOARD[sk] and (p>0. or WIDE[sk]>0.):
            eligible=HOST[sk] if p>0 else IDS.keys()
            for j in eligible:
                j=int(j)
                if j<3 or (not ref and p and j!=phase): continue
                if e['depth'][k,j]<=.05:continue
                pxkm=e['normscale'][k]*e['focal'][k]/e['depth'][k,j]
                ix=IDS[j]
                pix=MA[ix]*pxkm
                xy=e['locations'][k,j]
                close=(0.<p<1. and j==phase and j in HOST[sk])
                if p>0.:
                    active=1. if ref else float(ease(p,.0,.05))
                    if active<1.e-6:continue
                    wide=1.
                else:
                    active=float(WIDE[sk])*(1.-float(ease(pix.max(),126.,235.)))
                    if active<1.e-6:continue
                    wide=float(ease(1./max(.001,pix.max()),1./166.,1./31.))
                self.replaced[j]=active
                # Host-relative angular offsets keep the actual node, pole, eccentricity and anomaly.
                # Scale each ellipse as a whole. At a measured view every factor is one.
                a=MA[ix]
                if j<=4:
                    aim=(31. if j==3 else 34.)*(a/a.max())**.78
                else:
                    knee={5:460000.,6:530000.,7:185000.,8:163000.}[j]
                    r=np.log1p(a/knee)/np.log1p(a.max()/knee)
                    aim={5:92.,6:102.,7:79.,8:84.}[j]*(.64*r+.36*r**.43)
                ori=e['axes'][k]
                peak=float(FAMILY[sk])
                if p:
                    if close and e['depth'][sk,j]>.05:
                        refrow=sk+TOTAL
                        near=e['normscale'][sk]*e['focal'][sk]/e['depth'][sk,j]*a
                        far=e['normscale'][refrow]*e['focal'][refrow]/e['depth'][refrow,j]*a
                        target=np.maximum(far,aim)
                        # Interpolate the observer, never the phase of the moon.
                        ori=self.poses[sk]
                        u=motion(p)
                        display=np.exp(np.log(near)*(1.-u)+np.log(target)*u)
                        wide=u
                    else: display=np.maximum(aim,pix)
                    volume=1.
                else:
                    # Keep the opening small. Reserve the broadest sweep for the last tableau.
                    air=e['width'][k]/AU
                    base=.34+.34*(1.-ease(air,6.,60.))
                    if j<5:base*=.86
                    target=aim*base*(.89 if j<5 else 1.08)
                    if j>=5:target*=.72+.28*ease(air,3.,8.)
                    display=pix+(np.maximum(pix,target)-pix)*wide
                    volume=.49+.18*(1.-ease(air,8.,44.))
                    if peak:
                        zoom=(.24+.76*ease(at,410.6,412.33))*(1.-.89*ease(at,421.1,423.7))
                        finale=pix*self.ranges[j][0]*zoom
                        display=(1.-peak)*display+peak*finale
                    volume*=1.-ease(at,424.75,428.65)
                R=display.max()
                if not (-2.1*R<xy[0]<W+2.1*R and -2.1*R<xy[1]<H+2.1*R):continue
                val=active*volume
                if val<=1.e-6:continue
                n=len(ix)
                # Dimming follows screen coverage. No new stars, glints or black circular discs.
                masks[j-3]=[*xy*e['scale'],max(22.,R*1.02)*e['scale'],min(.35,.088+.061*np.log1p(n))*val*(1.-.62*peak)*(.27+.73*wide)]
                self.groups.append((j,ix,display,xy,ori,wide,val,peak))
        e['stars'].prog['halos'].write(masks.tobytes())
        self.frames+=bool(self.groups)
        self.largest=max(self.largest,sum(len(g[1]) for g in self.groups))
        if .999<FAMILY[sk] and k<TOTAL:
            assert sum(len(g[1]) for g in self.groups)==456
            self.finale+=1
    def draw(self,k,sk,points):
        e=self.e
        for j,ix,r,xy,ori,w,val,peak in self.groups:
            self.total+=len(ix);self.presence[j]+=1
            x,E=localmoons(DAYS[sk],j)
            R=float(r.max()); n=len(ix)
            a=MA[ix];f=e['focal'][k];z=e['depth'][k,j]
            fac=r/a*z/f
            rel=(x@ori)*fac[:,None]
            origin=e['local'][k,j]
            pos=origin+rel
            # paths() uses camera k, undo that transform before applying the blended basis.
            orbit=(SAT[ix]@ori@e['axes'][k].T)*(fac/e['normscale'][k])[:,None,None]
            self.error=max(self.error,float(np.abs(np.linalg.norm(orbit[:,1],axis=1)*e['normscale'][k]*f/z-r).max()))
            if self.error>.01:raise ArithmeticError((sk,j,self.error))
            top=NAMES[j]
            big=(MR[ix]>275.)|top
            near=1.-w
            # Directly estimated projected line density and foreshortening by orbital plane.
            normals=np.cross(SAT[ix,1],SAT[ix,2])
            cos=np.abs(normals@ori[:,2])/np.maximum(1.,np.linalg.norm(normals,axis=1))
            density=(1.+.55*n/max(12.,R))**-.64
            inclination=.66+.34*np.sqrt(cos)
            ratio,gain,tint=self.ranges[j]
            color=.60*tint+.4*e['mcol'][ix]
            color[top]=.56*color[top]+.44*np.array([.90,.88,.80])
            # A temporal low pass: avoid backwards strobing when the clock advances a large fraction
            # of an orbit per frame. The fixed ellipse remains visible when the dot becomes unresolved.
            step=SPEED[sk]/np.abs(MP[ix])
            moving=(1.-ease(step,.085,.41))*(1.-.58*ease(step*r*2*np.pi,4.,25.))
            # A projected knot in the cloud should never saturate to white.
            uv=pos[:,:2]*f/np.maximum(-pos[:,2:3],1.e-6)-(xy-[W/2,H/2])
            sep=np.linalg.norm(uv,axis=1)
            # Use a smooth count without grid boundaries.
            dx,dy=uv.T
            dsq=(dx[:,None]-dx[None,:])**2+(dy[:,None]-dy[None,:])**2
            counts=np.sum(np.maximum(0.,1.-dsq/20.)**2,axis=1)
            localfade=np.where(top,1.,np.maximum(1.,counts)**-.57)
            # V11's linear clock and geometry. Only the display responds to the field of view.
            mapview=bool(PASS[sk]>0)
            # Both half-exposures use the same response during the camera bridge.
            zoom=float(ease(near,.015,.994)) if mapview else float(ease(R,37.,170.))
            far=1.-zoom
            far_opacity=np.where(top,.718,np.where(big,.58,.493))
            far_opacity*=localfade*(.82 if j==6 else 1.0)
            far_width=np.where(top,2.01,np.where(big,1.61,1.39))
            if j<=4:
                far_opacity[:]=.87
                far_width[:]=2.39 if j==3 else 2.12
            if j in (7,8):
                far_opacity*=1.07
                far_width*=1.10
            # Keep the primary ellipses on a map. Reveal the satellite ellipses only
            # as the lens resolves a family, leaving V11's full tracks on approach and exit.
            gate_lines=float(ease(near,.044,.852)) if mapview else 1.
            if mapview:
                resolved=MR[ix]>60.
                near_opacity=np.where(resolved,1.25,.863)*(.80+.20*localfade)
                near_width=np.where(resolved,3.49,1.72 if j==6 else 1.80)
                old=np.where(resolved,(.38 if j==5 else .31 if j==6 else .245),.086 if j==5 else .041 if j==6 else .139)
                if j<=4:
                    old[:]=.46
                    near_width[:]=4.05
                if j in (7,8):old[MR[ix]>600.]=.417
                ink=(.52*e['mcol'][ix]+np.array([.175,.256,.393]))*np.array([.9,.98,1.08])
                pen=old*gate_lines*np.where(resolved,1.,.64+.36*zoom)*ease(r,.5,8.)
                widths=np.where(resolved,.97,.76)*(.72+.28*zoom)
                if j in (3,4):widths[:]=1.14
                if j in (7,8):widths*=1.12
                # Mostly V11 native values in the last few frames of the dissolve.
                blend=ease(near,.72,.99)
                color=(1.-blend)*color+blend*e['mcol'][ix]
                track=ink*blend+(1.-blend)*color
                size=far_width*far+zoom*near_width
                lights=far_opacity*far+zoom*near_opacity
                if gate_lines==0.:
                    assert np.max(pen)==0.
                    self.points_only+=1
                else:self.expanding+=1
            else:
                # Keep the wide solar tableau, full family holds and finale strokes.
                # Their image radius and trajectory light remain close to V11.
                track=color
                pen=np.where(top,.136,np.where(big,.055,.035))*np.where(big,1.,density)*inclination
                pen*=self.factor*np.where(top,1.15,.85 if j==6 else .98)
                widths=np.where(top,.79,.56)
                lights=far_opacity*(.955+.22*zoom)
                size=far_width*(.92+.14*zoom)
                if peak>0:
                    pen=(1.-peak)*pen+peak*gain*np.where(big,1.37,1.)*(.87+.13*inclination)*.94
                    lights=(1.-peak)*lights+peak*np.where(big,1.02,.712)*localfade*(.79 if j==6 else 1.)
                    size=(1.-peak)*size+peak*np.where(big,2.16,1.31)
                    widths=(1.-peak)*widths+peak*np.where(big,.82,.59)
                    val=(1.-peak)*val+peak
            pen*=val
            lights*=val*moving*ease(sep,1.,4.2)
            if sk%12==0 and j>=3:
                self.profile.append([int(sk),j,round(R,3),round(float(zoom),4),round(float(lights.max()),4),
                                     round(float(np.median(lights)),4),round(float(size.mean()),4),
                                     round(float(pen.max()),4)])
            if np.max(pen)>.00001:
                e['paths'](k,pos,orbit,E,track,pen,widths)
            # Use the previous eccentric anomaly as the wake endpoint. Bound the history even
            # on the sped-up approach, never extrapolate a second trail the wrong way around.
            history=max(0.,float(DAYS[sk]-DAYS[max(0,sk-9)]))
            frac=np.minimum(.063,history/np.abs(MP[ix]))
            back=solve(E-ME[ix]*np.sin(E)-2*np.pi*frac,ME[ix])
            gap=np.minimum(.56,(E-back)%(2*np.pi))
            wake=val*gate_lines*np.where(top,.024,.012*density)*moving*ease(r*gap,.7,4.2)*(w*(1.-peak)+peak)
            sel=wake>.0005
            if np.any(sel):
                e['wakes'](k,pos[sel],orbit[sel],E[sel],gap[sel],color[sel],wake[sel],widths[sel])
            points.append(np.column_stack((pos,color*lights[:,None],size,np.zeros(n))))
    def report(self):
        return dict(point_exposures=self.points_only,approach_exposures=self.expanding,exposures=self.frames,orbits=self.total,maximum_simultaneous=self.largest,
                    groups=self.presence.tolist(),full_ensemble_frames=self.finale,max_axis_error_px=self.error)
