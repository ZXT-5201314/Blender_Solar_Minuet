"""Solar Minuet · 10 / map earlier edits to the longer outer satellite tracks."""
from ninth import *
import ninth as prev
V10=DATA_DIR
DEL=OUT/'V10'
DURATION=549.5
TOTAL=round(DURATION*FPS)
T=np.arange(TOTAL)/FPS
extra=17.8
def edit(t):
    a=float(t)
    for j,inc in [(7,13.2),(8,4.6)]:
        l,r=prev.FAMILIES[j]
        a+=inc*min(1.,max(0.,(t-l)/(r-l)))
    return round(a,6)
def shift(t):return edit(prev.shift(t))
SHEETS=dict(prev.SHEETS)
for name in ['Ariel','Umbriel','Oberon','Proteus']:SHEETS[name]=''+name.lower()+'.jpg'
FAMILIES={j:(edit(a),edit(b)) for j,(a,b) in prev.FAMILIES.items()}
PAIRS=[row for row in prev.PAIRS if row[0]<7]
for j in (7,8):
    boundaries=np.linspace(*FAMILIES[j],len(LABELS[j])+1)
    PAIRS.extend((j,n,round(float(a),5),round(float(b),5)) for n,a,b in zip(LABELS[j],boundaries,boundaries[1:]))
assert [(j,n) for j,n,a,b in PAIRS]==[(j,n) for j in LABELS for n in LABELS[j]]
assert len(PAIRS)==len(SHEETS)==15
SOL,ESC,GALAXY,CREDITS,PORTRAIT=map(edit,(prev.SOL,prev.ESC,prev.GALAXY,prev.CREDITS,prev.PORTRAIT))
TRACKS=[(j,edit(a),edit(b)) for j,a,b in prev.TRACKS]
CUTS=[(edit(a),b) for a,b in prev.CUTS]
HOLD={j:(edit(a),edit(b)) for j,(a,b) in prev.HOLD.items()}
ECHO={j:(edit(a),edit(b)) for j,(a,b) in prev.ECHO.items()}
JUNCTIONS=(PORTRAIT,470.7,482.3,492.3,502.2,511.4,520.1)
ENDPAGE=531.6
CLEAN_END=533.4
WINDOWS=[(a+1.04,b-1.01,.91) for a,b in zip(JUNCTIONS,JUNCTIONS[1:]+(ENDPAGE,))]
BYE=(CREDITS+.22,PORTRAIT-.29,.72)
BOOK=[(edit(t),s) for t,s in prev.BOOK if t<prev.PORTRAIT and t not in (280.73,327.73)]
BOOK+=[(a,ZH[n]+' · '+n) for j,n,a,b in PAIRS if j in (7,8)]+list(zip(JUNCTIONS,PAGES))+[(ENDPAGE,'制作与来源')]
oldmarks=np.array([0.,*prev.FAMILIES[7],*prev.FAMILIES[8],prev.DURATION])
src=np.interp(T,[edit(x) for x in oldmarks],oldmarks)
frame=np.round(src*FPS,7)
near10=np.rint(frame).astype(int)
l10=np.floor(frame).astype(int)
r10=l10+1
def retime(x):
    if x.dtype.kind!='f':return x[near10]
    weight=(frame-l10).reshape((-1,)+(1,)*(x.ndim-1))
    return x[l10]+weight*(x[r10]-x[l10])
CLOCK,DAYS,PASS,HOST,BRIDGE,MULTIPLIER=[retime(getattr(prev,s)) for s in ('CLOCK','DAYS','PASS','HOST','BRIDGE','MULTIPLIER')]
XYZ,EA=planets(DAYS)
SUN=(DAYS-DAYS[0])[:,None]*(1.77*AU/365.25)*DIR
WANDER=XYZ.copy()
WANDER[:,1:]*=MULTIPLIER[:,:,None]
pair_idx=np.full(TOTAL,-1,'i4')
FOCUS=np.zeros(TOTAL);BOARD=FOCUS.copy();GUIDE=FOCUS.copy()
for j,n,a,b in PAIRS:
    pair_idx[(T>=a)&(T<b)]=INDEX[n]
    FOCUS+=gate(T,a,b,.38)
HAS_BOARD=pair_idx>=0
for j,(a,b) in FAMILIES.items():
    BOARD+=gate(T,a-.02,b+.02,.45)
    GUIDE+=gate(T,a-1.12,b+1.20,1.10)
def shoot():
    old=prev.shoot()
    d={s:retime(x) for s,x in old.items()}
    d.update(t=T,days=DAYS)
    for name in ('axes','sky','refAxes'):d[name]=axes_unit(d[name])
    for j,n,a,b in PAIRS:
        if j not in (7,8):continue
        k=np.flatnonzero((T>=a)&(T<b))
        p=T[k]
        # Fixed host reference, low-amplitude gestures between siblings.
        e=gate(p,a,b,(b-a)*.475)
        pos=localmoons(DAYS[k],j)[0][:,np.searchsorted(np.flatnonzero(MNUM==j),INDEX[n])]
        axes=d['axes'][k]
        r=np.einsum('ij,ijk->ik',pos,axes)
        push={'Ariel':.132,'Umbriel':.111,'Titania':.093,'Oberon':.050,'Proteus':.166,'Triton':.136}[n]
        w=SYSTEM[j][0]*(1.-push*e)
        sx=.071-.123*e*r[:,0]/w
        sy=-.011-.113*e*r[:,1]/w
        dist=w/(2.*np.tan(np.deg2rad(d['fov'][k])*.5))
        d['eye'][k]=axes[:,:,2]*dist[:,None]-w[:,None]*(sx[:,None]*axes[:,:,0]+sy[:,None]*axes[:,:,1])
        d['dist'][k]=dist;d['width'][k]=w;d['target'][k]=XYZ[k,j]
    d['xyz']=XYZ-d['target'][:,None,:]
    return d
if __name__=='__main__':
 print(PAIRS,HOLD,ECHO,SOL,ESC,CREDITS,PORTRAIT,BOOK[-12:])
 d=shoot()
 print('camera',d['axes'].shape,'plate changes',np.sum(np.diff(pair_idx)!=0))
 assert np.isfinite(d['eye']).all()
