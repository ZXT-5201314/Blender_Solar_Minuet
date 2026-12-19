"""Fixed phototypeset ink plates at 2x. Camera movement never participates in the text layout."""
from voyage import *
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from functools import lru_cache
AR=DATA_DIR/'titles'
import os
FONT_DIR=Path(os.environ.get('MINUET_FONTS',os.path.join(os.environ.get('WINDIR','/usr/share'),'Fonts')))
INK='#f2ece4'
SOFT='#d1d4dc'
GILT='#debf90'
@lru_cache(maxsize=64)
def typeface(ff,sz):
    path={'nib':'segoesc.ttf','bold':'segoescb.ttf','kai':'STKAITI.TTF','xin':'STXINGKA.TTF','roman':'BASKVILL.TTF','ital':'timesi.ttf','book':'georgia.ttf','booki':'georgiai.ttf','song':'simsun.ttc'}[ff]
    return ImageFont.truetype(str(FONT_DIR/path),round(sz*2))
class Plate:
    def __init__(self,w,h):
        self.im=Image.new('RGBA',(w*2,h*2))
    def pen(self,s,x,y,sz,ff='nib',color=INK,angle=0,sp=0,stroke=0,fit=None,opacity=1.,tooth=0.):
        f=typeface(ff,sz)
        a=f.getbbox(s)
        r=round(2*stroke)
        gap=round(2*sp)
        p=max(round(.15*sz),16)
        mask=Image.new('L',(a[2]-a[0]+2*p+gap*len(s),a[3]-a[1]+2*p))
        draw=ImageDraw.Draw(mask)
        if gap:
            off=0.
            for c in s:
                draw.text((p-a[0]+int(off),p-a[1]),c,font=f,fill=255,stroke_width=r)
                off+=f.getlength(c)+gap
        else:draw.text((p-a[0],p-a[1]),s,font=f,fill=255,stroke_width=r)
        mask=mask.crop(mask.getbbox())
        if fit:
            mask=mask.resize((min(round(fit*2),mask.width),mask.height),Image.Resampling.LANCZOS)
        if angle:mask=mask.rotate(angle,expand=True,resample=Image.Resampling.BICUBIC)
        if tooth:
            w,h=mask.size
            rng=np.random.default_rng(500+sum(map(ord,s)))
            def texture(n):
                noise=rng.integers(0,256,(h//n+2,w//n+2),dtype='uint8')
                return np.asarray(Image.fromarray(noise).resize((w,h),Image.Resampling.BILINEAR),dtype='f4')/255.
            m=.43*texture(3)+.28*texture(11)+.20*texture(56)+.09*texture(152)
            m=np.clip((m-.29)*4.8,.01,1.)
            val=np.asarray(mask)*(1.-tooth+tooth*m)
            mask=Image.fromarray(val.astype('uint8'))
        if opacity<1.:mask=mask.point(lambda p:p*opacity)
        fg=Image.new('RGBA',mask.size,color)
        fg.putalpha(mask)
        self.im.alpha_composite(fg,(round(x*2),round(y*2-mask.height/2)))
        return mask.width/2
    def save(self,n):
        self.im.save(AR/f'plate{n}.png',compress_level=2)


# Bilingual lettering, fixed in film coordinates. Text and figures have their own timing.
MAJOR={3:('Moon','月球'),4:('Phobos','火卫一'),5:('Io','木卫一'),6:('Titan','土卫六'),7:('Titania','天卫三'),8:('Triton','海卫一')}
pale='#b5cbe7'
def drawline(p,pts,col='#bacdec',th=.9):
    ImageDraw.Draw(p.im).line([(round(x*2),round(y*2)) for x,y in pts],fill=col,width=max(1,round(th*2)),joint='curve')
def spot(p,x,y,r,col,outline=False):
    ImageDraw.Draw(p.im).ellipse((round(2*(x-r)),round(2*(y-r)),round(2*(x+r)),round(2*(y+r))),fill=None if outline else col,outline=col,width=2)
def star(p,x,y,r,col):
    a=np.arange(8)*np.pi/4.
    z=np.array([r,.26*r]*4)
    ImageDraw.Draw(p.im).polygon(list(zip(np.int32(2*(x+np.cos(a)*z)),np.int32(2*(y+np.sin(a)*z)))),fill=col)
def arc(p,x,y,w,h,bank=0.,col='#899dc7',th=.95,begin=0,end=2*pi):
    a=np.linspace(begin,end,510)
    z=np.deg2rad(bank)
    pts=np.column_stack((w*np.cos(a),h*np.sin(a)))@np.array([[np.cos(z),np.sin(z)],[-np.sin(z),np.cos(z)]])+[x,y]
    drawline(p,pts,col,th)
def amount(p,x,y,v,unit='km',size=30,col=INK):
    width=p.pen(v,x,y,size,'booki',col)
    return p.pen(unit,x+width+10,y+1,size*.81,'ital',col)
def radius(x):return f'{x:,.0f}' if x>5000 or x==round(x) else f'{x:,.1f}'
def filmname(p,x,y):
    a=p.pen('太阳系',x,y,74,'xin',INK,angle=3,sp=3,stroke=.15,tooth=.11)
    spot(p,x+a+20,y-3,4.4,GILT)
    p.pen('小步舞曲',x+a+42,y-5,74,'xin',INK,angle=3,sp=1,stroke=.2,tooth=.14)
    p.pen('Solar Minuet',x+27,y+105,66,'bold','#e3d5c3',angle=3,fit=495,tooth=.13)
def headline():
    p=Plate(830,1080)
    p.pen('S',-107,516,754,'roman','#435aa2',opacity=.60,tooth=.99)
    p.pen('M',118,772,542,'roman','#344882',opacity=.48,tooth=.99)
    filmname(p,98,542)
    p.save('Intro')
def legend(j):
    en=LATIN[j] if j else 'Moon'
    zh=NAMES[j] if j else '月球'
    p=Plate(719,647)
    p.pen(en[0],-36,325,636,'roman','#384f98',opacity=.50,tooth=.96)
    p.pen(en,107,299,102,'bold',INK,angle=3,fit=474,tooth=.13)
    w=p.pen(zh,116,424,56,'xin',INK,sp=5,stroke=.1,angle=2)
    x=116+w+31
    if j:
        n=BODIES[j]
        if n>0:
            l=p.pen(str(n),x,422,34,'booki',GILT)
            p.pen('颗卫星',x+l+12,422,36,'xin',SOFT,sp=1)
        else:p.pen('无卫星',x,422,35,'xin',SOFT,sp=2)
    else:p.pen('地球的卫星',x,422,33,'xin',SOFT,sp=2)
    p.pen('半径',119,492,34,'xin',pale,sp=2)
    amount(p,209,491,radius(RADII[j] if j else 1737.4),size=31)
    p.save('hero'+str(j))
def companion(j):
    en,zh=MAJOR[j]
    i=next(i for i,r in enumerate(ROWS) if r['name']==en)
    a=MA[i];R=MR[i]
    p=Plate(679,390)
    w=p.pen(en,115,92,45,'nib','#f2d7ab',angle=1,tooth=.12)
    p.pen(zh,115+w+24,93,40,'xin','#eadfcc',sp=2)
    p.pen('半径',120,153,31,'xin',pale,sp=2)
    amount(p,208,154,radius(R),size=28)
    # A linear local distance segment in km with the host at the focus and the companion at a.
    x,y,l=161,229,min(329.,36.*a/RADII[j])
    r=RADII[j]/a*l
    r2=R/a*l
    drawline(p,[(x,y),(x+l,y)],'#94a4bf',1.2)
    for h in (0,.25,.5,.75,1.):
        tick=6 if h in (0.,1.) else 3
        drawline(p,[(x+h*l,y-tick),(x+h*l,y+tick)],'#9eafc8')
    spot(p,x,y,max(3.,r),'#a7bde4')
    if j==6:arc(p,x,y,r*2.24,.32*r,-24.,'#dbcbb0',1.45)
    spot(p,x+l,y,max(2.7,r2),'#f3d7a2')
    arc(p,x,y,l,.74*l,0.,'#bac4dc',1.,-.116,.116)
    p.pen('轨道半长轴',117,299,32,'xin',pale,sp=1.3)
    amount(p,301,299,f'{int(a):,}',size=28)
    p.save('orbit'+str(j))
def moons4(j):
    p=Plate(660,480)
    values=[('Io','木卫一'),('Europa','木卫二'),('Ganymede','木卫三'),('Callisto','木卫四')] if j==5 else [('Enceladus','土卫二'),('Rhea','土卫五'),('Titan','土卫六')]
    p.pen('伽利略卫星' if j==5 else '土星的卫星',100,76,43,'xin',INK,sp=2)
    x=106
    scaleA=.000192 if j==5 else .000291
    for q,(en,cn) in enumerate(values):
        i=next(i for i,r in enumerate(ROWS) if r['name']==en)
        y=152+q*84
        p.pen(cn,x,y,32,'xin',SOFT)
        p.pen(en,x+119,y,27,'nib',GILT)
        w=scaleA*MA[i]
        drawline(p,[(x+3,y+29),(x+w+3,y+29)],'#8297bf',.93)
        spot(p,x+w+3,y+29,2.8+MR[i]/845.,'#ecdbc1')
    p.save('family'+str(j))
def guide(id,zh,en,kind=0):
    p=Plate(860,194)
    x,y=96,97
    if kind==4:
        a=np.linspace(0,4.7*pi,281)
        drawline(p,np.array([x-66+9.*a,y+23.*np.sin(a)-1.5*a]).T,GILT,1.45)
        drawline(p,[(x-68,y),(x+68,y-22)],'#849cca')
        star(p,x+55,y-20,10.,GILT)
    elif kind==3:
        for i,c in [(-19.,'#deb586'),(0.,'#91bbef'),(11.,'#e4b59d')]:arc(p,x,y,68.,8.,i,c,1)
        star(p,x,y,7.,GILT)
    else:
        arc(p,x,y,63.,19.,-15.,'#899dc7',1.2)
        star(p,x,y,8.,GILT)
        u=1 if kind==1 else -1
        spot(p,x+u*59.,y-u*17.,4.3,INK)
        if kind in (1,2):
            a=x-22.*u
            drawline(p,[(a,y+45),(a+46*u,y+45)],GILT,1.2)
            drawline(p,[(a+38*u,y+39),(a+46*u,y+45),(a+38*u,y+51)],GILT,1.2)
    p.pen(zh,190,70,45,'xin',INK,sp=3,angle=1)
    p.pen(en,194,132,28,'nib','#c1ccdf')
    p.save(id)

def coda():
    p=Plate(1920,1080)
    p.im.paste((4,6,20,172),(0,0,3840,2160))
    for x,y,r,b,angle in [(398,632,996,275,-19),(552,640,1270,339,-23),(246,594,1080,295,-35)]:
        arc(p,x,y,r,b,angle,'#1e2848',1.2)
    p.pen('S',-118,395,982,'roman','#3b509c',opacity=.52,tooth=.95)
    p.pen('M',141,736,663,'roman','#344a93',opacity=.44,tooth=.97)
    filmname(p,107,281)
    p.pen('制作者',129,580,47,'xin','#ded3c1',sp=6)
    p.pen('Milla',114,706,130,'bold',INK,angle=4,tooth=.10)
    star(p,681,764,12.,GILT)
    p.pen('Space Cowboy',121,952,38,'nib','#8c9dcb',angle=2)
    rows=[('制作模型','gpt-6.3 Astra Max','booki'),('美术采样','星际牛仔','xin'),('配乐','陈绮贞《小步舞曲》','xin'),('三维制作','Blender 5.3.1','roman'),('显卡','NVIDIA GeForce RTX 5060 Laptop GPU','roman')]
    for i,(zh,val,f) in enumerate(rows):
        y=139+95*i
        p.pen(zh,878,y,37,'xin','#bfcff0',sp=3)
        w=p.pen(val,1095,y,44 if f=='xin' else 39,f,INK,fit=716)
        if i==1:p.pen('Cowboy Bebop',1095+w+29,y,34,'nib',GILT)
    p.pen('天文数据',878,664,37,'xin','#bfcff0',sp=3)
    p.pen('NASA  /  JPL Solar System Dynamics',1095,664,38,'roman',INK)
    p.pen('ssd.jpl.nasa.gov       naif.jpl.nasa.gov',1095,722,29,'ital','#c2cbe2')
    p.pen('恒星星表',878,801,37,'xin','#bfcff0',sp=3)
    p.pen('XHIP   /   D3-Celestial,  Olaf Frohn',1095,801,37,'roman',INK)
    p.pen('天体纹理',878,894,37,'xin','#bfcff0',sp=3)
    p.pen('Solar System Scope   /   CC BY 4.0',1095,894,37,'roman',INK)
    p.pen('solarsystemscope.com / textures',1095,950,27,'ital','#bdc7e2')
    p.save('End')
def chart(part):
    p=Plate(785,330)
    cx,cy=151,164
    r=133
    spot(p,cx,cy,132,'#020519ba')
    arc(p,cx,cy,r,r,0,'#465372',.8)
    for a in np.arange(0,2*pi,.2617993878):
        x=np.cos(a);y=np.sin(a)
        drawline(p,[(cx+r*x,cy+r*y),(cx+(r+4.5)*x,cy+(r+4.5)*y)],'#7180a2',.95)
    unit=123./((1.74 if part==0 else 31.5)*AU)
    for j in (range(1,5) if not part else range(5,9)):
        phase=np.linspace(.0,2.*pi,320)
        co=PLANES[j-1,0]+np.cos(phase[:,None])*PLANES[j-1,1]+np.sin(phase[:,None])*PLANES[j-1,2]
        drawline(p,co[:,:2]*[unit,-unit]+[cx,cy],'#8694b6',1.13)
    star(p,cx,cy,9.4,GILT)
    spot(p,cx,cy,3.1,INK)
    p.pen('随太阳前行',334,121,46,'xin',INK,sp=3.,angle=1)
    p.pen('Travelling with the Sun',338,185,29,'nib','#ddd6c8')
    p.pen('黄道面俯视',340,247,26,'xin','#a6bbdb',sp=3.)
    p.save('chart'+str(part))
def proof():
    chart(0);chart(1)
    headline()
    coda()
    for j in range(9):legend(j)
    for j in MAJOR:companion(j)
    for j in (5,6):moons4(j)
    for j in range(1,9):guide('in'+str(j),'飞向'+NAMES[j],'To '+LATIN[j],1)
    guide('back','回到全景','The Solar System',2)
    guide('pair','地月之间','Earth and Moon')
    guide('away','从地月系到太阳系','Beyond the Moon',2)
    guide('plane','轨道各有倾角','Across the ecliptic',3)
    guide('flight','随太阳一起前行','Travelling with the Sun',4)
    guide('above','俯瞰太阳系','The Solar System')
def cuts(upload,textpass,scale,d):
    def tx(im):
        if scale==1:im=im.resize((im.width//2,im.height//2),Image.Resampling.LANCZOS)
        return upload(im)
    items={p.stem[5:]:tx(Image.open(p)) for p in AR.glob('plate*.png')}
    black=upload(Image.new('RGBA',(2,2),'#01020a'))
    dots=[]
    for j in range(9):
        art=Plate(18,18)
        spot(art,9,9,7,'#'+PALETTE[j]+'56')
        spot(art,9,9,4.5,'#'+PALETTE[j])
        dots.append(tx(art.im))
    def overlay(t,x,y,a,width=None,height=None):
        if a<.001:return
        tex=items[t] if isinstance(t,str) else t
        w=width or tex.width/scale
        h=height or tex.height/scale
        tex.use(0)
        textpass.quad(((x+w*.5)*scale,(H-y-h*.5)*scale),(w*.5*scale,h*.5*scale),opacity=float(a))
    def paint(k):
        t=k/FPS
        def fig(n,a,b):
            if a<t<b:overlay(n,63,813,gate(t,a,b,.55))
        def inset(part,a,b):
            v=gate(t,a,b,.8)
            if v<.001:return
            overlay('chart'+str(part),62,706,v)
            unit=123./((1.74 if part==0 else 31.5)*AU)
            for j in (range(1,5) if not part else range(5,9)):
                x,y=XYZ[k,j,:2]*unit
                overlay(dots[j],62+151+x-9,706+164-y-9,v)
        if t<40.3:
            if t<6.68:overlay('Intro',0,0,gate(t,.05,6.68,.95))
            fig('pair',6.61,10.89)
            overlay('hero0',0,435,gate(t,11.14,17.45,.83))
            fig('away',17.56,22.54)
            fig('plane',22.8,28.62)
            inset(0,28.72,36.15)
            fig('above',36.2,40.28)
        for j,ta,tb in TRACKS:
            if t<ta or t>=tb:continue
            a,b=[None,(4.18,11.86),(4.18,11.86),(4.1,14.91),(4.65,14.51),(3.,19.58),(3.,19.58),(2.86,16.69),(2.86,16.69)][j]
            fig('in'+str(j),ta,ta+a)
            overlay('hero'+str(j),0,432,gate(t,ta+a,tb-(tb-ta-b),.70))
            if j in MAJOR:
                x1,x2={3:(5.4,13.49),4:(5.98,13.87),5:(7.13,14.59),6:(7.13,14.59),7:(6.25,14.2),8:(5.77,14.52)}[j]
                overlay('orbit'+str(j),0,18,gate(t,ta+x1,ta+x2,.64))
            if j in (5,6):
                overlay('family'+str(j),12,37,gate(t,ta+14.71,ta+19.4,.68))
            fig('back',ta+b,tb)
        inset(1,194.12,201.8)
        if t>=CREDITS:
            overlay('End',0,0,ease(t,CREDITS,CREDITS+.81))
        v=max(ease(t,CREDITS-.84,CREDITS)*(1.-ease(t,CREDITS,CREDITS+.7)),ease(t,DURATION-1.51,DURATION-.02))
        if v>0.:overlay(black,0,0,v,W,H)
    return paint
if __name__=='__main__':proof()
