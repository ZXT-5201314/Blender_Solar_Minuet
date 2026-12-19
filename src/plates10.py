"""Film lettering sheets. Separate editorial timeline for visual texts."""
import plates4 as old
from plates4 import Plate,drawline,spot,star,arc,radius,amount,INK,GILT,SOFT,pale,Image,ImageDraw,ImageFont,ImageFilter,filmname
from tenth import *
from labels10 import layout
import lens10
AR=DATA_DIR/'titles'
import plates4 as old
old.AR=AR
MAIN=1
DATA=[]
COL=['d9973a','9499aa','ca9847','457ad9','be4c35','c57d36','b89868','4ca89b','556ecc']
TAG=['太阳光','极地的冰','长夜里的金星','我们的母星','干涸的河床','四点微光','冰环之内','横卧的四季','笔尖上的行星']
PEN=['Sol','Mercury','Venus','Earth','Mars','Jupiter','Saturn','Uranus','Neptune']
def rgb(c,f):return tuple(round(i*f) for i in bytes.fromhex(c))
def wash(p,side=1):
    w,h=p.im.size
    z=np.array([12,15,23],np.uint8)
    x=np.linspace(1.,0.,w//6)[None,:];y=np.linspace(0.,1.,h//6)[:,None]
    a=np.clip(1.-(1.-x)**2,0,1)*np.sin(np.pi*y)**1.33
    img=Image.new('RGBA',(w,h),(3,6,14,0))
    img.putalpha(Image.fromarray(np.uint8(a**2*side*178)).resize((w,h),Image.Resampling.BILINEAR))
    p.im=img
def disco(p,x,y,r,c,flip=1):
    # Screen-printed orbital motifs drawn at output resolution.
    draw=ImageDraw.Draw(p.im)
    for j in range(1,25):
        a=pi*2*j/24.
        drawline(p,[(x+.98*r*np.cos(a),y+.98*r*np.sin(a)),(x+1.035*r*np.cos(a),y+1.035*r*np.sin(a))],c,.72)
    for j in (1.,.967,.83,.68):
        arc(p,x,y,r*j,r*j,0.,c,.75 if j!=1 else 1.5,0,pi*2 if j in (1.,.967) else 1.52*pi)
    for i in range(-52,53):
        s=i/53.;n=np.sqrt(1.-s*s)*.947*r
        x0=x+(.63-.23*np.cos(9.*s))*n*flip
        drawline(p,[(x0,y+s*.94*r),(x+n*flip,y+s*.94*r)],c,1.4)
    arc(p,x,y,1.59*r,.23*r,flip*-28.,c,1.5,0.,pi*1.5)
    arc(p,x,y,1.68*r,.25*r,flip*-28.,c,.69,-.31*pi,pi*.9)
    star(p,x+flip*1.39*r,y-.757*r,11,c)
def title():
 p=Plate(1920,1080)
 p.im.paste((8,8,20,255),(0,0,3840,2160))
 for n in range(9):
    p.pen('Solar    Minuet     Solar    Minuet       Solar',-144-78*(n%2),36+n*145,158,'booki','#384e96',sp=5,tooth=.99,opacity=.23)
 p.pen('S',8,491,1143,'roman','#3858a0',tooth=.98,opacity=.65)
 p.pen('M',718,618,895,'roman','#624d9d',tooth=.99,opacity=.51)
 disco(p,1346,517,397,'#756797',-1)
 for rr,ang in [(944,-8),(852,-12.3),(955,-14)]:
    arc(p,968,524,rr,282,ang,'#53547f',.89,-3.6,2.88)
 p.pen('Chapter #01',148,161,68,'roman','#fff8dd',tooth=.77,sp=1)
 star(p,1714,859,13,GILT)
 p.save('opening')
 p=Plate(1920,1080)
 p.pen('太阳系',344,497,158,'xin','#fff9e8',sp=4,angle=2,tooth=.45)
 spot(p,886,501,9,GILT)
 p.pen('小步舞曲',958,495,158,'xin','#fff9e8',sp=5,angle=2,tooth=.45)
 p.pen('Solar Minuet',670,696,99,'bold','#f3dfb7',angle=4,sp=1,tooth=.21)
 p.save('main')
 p=Plate(1920,1080)
 # Black, ivory and red opening beat.
 for y in (230,830):
    p.pen('SOLAR' if y==230 else 'MINUET',-52,y,504,'roman','#f9f3dd',fit=2014,sp=18,tooth=.91)
 p.im.paste('#be3021',(0,890,3840,1250))
 p.pen('S  O  L  A  R     /     M  I  N  U  E  T',395,535,78,'roman','#090a0d',fit=1155,stroke=1.)
 p.save('ink')
def panel(i,j):
 c=COL[j]
 p=Plate(687,1080)
 p.im.paste((4,5,9,242),(0,0,1240,2160))
 d=ImageDraw.Draw(p.im)
 d.rectangle((0,1003,1239,2040),fill=rgb(c,.88))
 # Printed ephemera, large cropped letter in each block
 for q in range(4):
    p.pen((LATIN[j]+'   ')*3,-72-q*33,575+107*q,116,'ital',rgb(c,.53),tooth=.96,opacity=.72)
 p.pen(LATIN[j][0],-81,804,789,'roman','#090913',tooth=.95,opacity=.9)
 # Straight edge to the print, no lens masking in the live view.
 p.im.paste((0,0,0,0),(1240,0,1374,2160))
 disco(p,361,728,152,'#131324',1 if j%2 else -1)
 p.pen('Session  #'+f'{i:02d}',91,136,50,'roman','#f4ecdf',tooth=.68)
 p.pen(LATIN[j],84,300,95,'bold','#f9efe1',fit=455,tooth=.22,angle=3)
 p.pen(NAMES[j],94,412,54,'xin','#'+c,sp=8,angle=2,stroke=.35)
 p.save('P'+str(j))
def body(j):
 en,cn=(LATIN[j],NAMES[j]) if j>=0 else ('Moon','月球')
 p=Plate(792,434)
 wash(p,.66)
 c=COL[j] if j>=0 else '738ac6'
 if j!=-1:p.pen('Session  #'+f'{NUM[j]:02d}',108,40,36,'roman','#e6d6bb',tooth=.48)
 p.pen(en[0],-15,201,456,'roman','#'+c,opacity=.35,tooth=.99)
 p.pen(en,104,134,98,'bold',INK,angle=3,fit=464,tooth=.12)
 w=p.pen(cn,113,249,53,'xin',INK,sp=4,stroke=.11,angle=1)
 x=113+w+26
 v= '地球唯一的天然卫星' if j==-1 else '我们的恒星' if j==0 else '无天然卫星' if not BODIES[j] else str(BODIES[j])+' 颗卫星'
 p.pen(v,x,249,34,'xin','#ecd3a5',sp=1)
 p.pen('半径',116,316,30,'xin',pale,sp=2)
 amount(p,197,315,radius(1737.4 if j<0 else RADII[j]),size=29)
 p.save('B'+str(j))
# Variable position for each new session. Two independent pieces arrive on different frames.
# Each tuple is (left, top, width, height). Text is held independently of the stars.
CUT_ART={
 1:((1014,87,494,364),(1508,87,412,364)),
 2:((391,81,493,372),(0,81,391,372)),
 4:((1376,114,544,365),(1376,479,544,449)),
 5:((0,522,498,366),(0,112,498,410)),
 6:((1016,615,491,373),(1507,615,413,373)),
 7:((323,654,495,350),(0,569,357,435)),
 8:((1320,472,521,358),(1398,53,522,419)),
 0:((52,108,488,357),(0,465,540,402))}
def newpanel(j):
 tx,ty,w,h=CUT_ART[j][0];ax,ay,ww,hh=CUT_ART[j][1]
 en=LATIN[j];c=COL[j]
 p=Plate(w,h)
 p.im.paste((4,5,9,248),(0,0,w*2,h*2))
 p.pen('Session  #'+f'{NUM[j]:02d}',49,.17*h,41,'roman','#f0e6d7',tooth=.55)
 p.pen(en,38,.515*h,92,'bold','#f9efe1',fit=w-74,tooth=.23,angle=3)
 p.pen(NAMES[j],49,.82*h,49,'xin','#'+c,sp=8,angle=2,stroke=.4)
 p.save('P'+str(j))
 p=Plate(ww,hh)
 p.im.paste(rgb(c,.90),(0,0,2*ww,2*hh))
 for z in range(5):
    p.pen((en+'   ')*5,-78-32*z,hh*(.09+z*.22),.24*hh,'ital',rgb(c,.49),tooth=.93,opacity=.76)
 p.pen(en[0],-int(ww*.14),hh*.58,int(1.43*hh),'roman','#090913',tooth=.97,opacity=.93)
 flip=-1 if j in (1,4,7,0) else 1
 disco(p,.562*ww,.523*hh,.307*min(ww,hh),'#10101e',flip)
 p.save('Art'+str(j))
NOTES={
'Phobos':'正缓缓靠近火星。','Deimos':'细尘覆盖着它的表面。',
'Io':'火山不断重塑这片大地。','Europa':'冰壳下，可能藏着一片咸水海。',
'Ganymede':'它有自己的磁场和极光。','Callisto':'古老的撞击坑布满地表。',
'Enceladus':'水汽从冰层的裂隙喷出。','Rhea':'它的身躯大半是冰。','Titan':'浓雾之下，河流汇入湖泊。',
'Ariel':'冰面上，峡谷纵横。','Umbriel':'暗色地表上的一圈亮斑。',
'Oberon':'坑底藏着暗色物质。','Proteus':'约二十七小时绕行一周。',
'Titania':'裂谷横穿冰封的地表。','Triton':'它沿逆行轨道起舞。'}
def peer(j,n):
 i=INDEX[n]
 p=Plate(750,470);wash(p,.63)
 w=p.pen(n,99,144,77,'bold',INK,angle=2.5,tooth=.18,fit=341)
 p.pen(ZH[n],119+w,149,46,'xin',GILT,sp=2.5,stroke=.14)
 p.pen('半径',102,239,30,'xin',SOFT,sp=2)
 amount(p,207,239,radius(MR[i]),size=28)
 p.pen('轨道半长轴',102,298,29,'xin',pale,sp=1.7)
 amount(p,275,298,f'{round(MA[i]):,}',size=28)
 p.pen(NOTES[n],102,345 if n=='Phobos' else 388,36,'xin','#eee5d2',fit=618,sp=1.1)
 p.save('S'+n)
def signage():
 for j in range(9):
    p=Plate(161,66)
    size=31 if j>0 else 35
    word=NAMES[j]
    half=old.typeface('xin',size).getlength(word)/4
    p.pen(word,80-half,33,size,'xin','#04070d',stroke=2.2)
    p.pen(word,80-half,33,size,'xin','#d5e0ed' if j else '#ffda96',stroke=.23)
    p.save('ref'+str(j))
 for j in HOLD:
    p=Plate(572,215);wash(p,.57)
    p.pen('Session  #0'+str(NUM[j]),101,40,35,'roman','#d5cabb',tooth=.32)
    w=p.pen(NAMES[j],100,116,52,'xin',INK,sp=4)
    p.pen(str(BODIES[j]),w+135,115,36,'booki',GILT)
    p.pen('颗卫星',w+215,116,33,'xin',GILT)
    p.save('survey'+str(j))
 for j in SYSTEM:
    w,km=SYSTEM[j]
    q=Plate(603,95)
    q.pen('Session  #'+f'{NUM[j]:02d}',102,58,34,'roman','#c6c7ce',tooth=.38)
    q.pen(NAMES[j],325,59,32,'xin',SOFT,sp=5)
    q.save('key'+str(j))
    # Horizontal projected distances. No clamping, diagram planets, or symbol sizes on this ruler.
    p=Plate(543,154)
    length=km*W/w
    a=21.;y=93.
    drawline(p,[(a,y),(a+length,y)],'#ced7e3',1.23)
    for q in range(5):
        x=a+.25*q*length;h=8. if q in (0,4) else 4.
        drawline(p,[(x,y-h),(x,y+h)],'#ced7e3',1.18)
    p.save('bar'+str(j))
    p=Plate(543,154)
    amount(p,a,y-40,f'{round(km):,}',size=27,col='#e5dfcf')
    p.save('ruler'+str(j))
    for n in LABELS[j]:
        for f in (0,1):
            p=Plate(126,54)
            s=ZH[n]
            col=('#c1d3ee','#ffdaa0')[f]
            sz=(26,31)[f]
            tw=old.typeface('xin',sz).getlength(s)/2
            x=63-tw/2
            p.pen(s,x,27,sz,'xin','#06080d',stroke=2)
            p.pen(s,x,27,sz,'xin',col,stroke=.35)
            p.save('Moon'+str(f)+n)
 for h in (0,1):
    p=Plate(46,46)
    r=12. if h else 8.4
    color=('#a6c2dc','#ffcf8d')[h]
    arc(p,23,23,r,r,0,color,1.35 if h else .94,0,2*pi)
    if h:
        arc(p,23,23,16.,16.,0.,color,.97,-1.56,-.19)
        arc(p,23,23,16.,16.,0.,color,.97,1.58,2.93)
    p.save('halo'+str(h))

def farewell():
 # The end-of-chapter intertitle is held still, with the open black field above it.
 p=Plate(1920,1080)
 f=ImageFont.truetype(str(old.FONT_DIR/'timesbi.ttf'),186)
 caption='SEE YOU SPACE COWBOY . . .'
 b=f.getbbox(caption)
 grid=Image.new('L',(b[2]-b[0]+20,b[3]-b[1]+20),0)
 ImageDraw.Draw(grid).text((10-b[0],10-b[1]),caption,font=f,fill=255,stroke_width=1)
 letters=grid.crop(grid.getbbox()).resize((1736,127),Image.Resampling.LANCZOS)
 alpha=Image.new('L',(3840,2160))
 alpha.paste(letters,(1616,1843))
 local=alpha.filter(ImageFilter.GaussianBlur(1.33))
 a=np.asarray(local,dtype=np.float32)
 a+=np.asarray(alpha.filter(ImageFilter.GaussianBlur(6.2)),dtype=np.float32)*.19
 a+=np.asarray(alpha.filter(ImageFilter.GaussianBlur(17.8)),dtype=np.float32)*.092
 p.im.paste('#fafafa',(0,0,3840,2160))
 p.im.putalpha(Image.fromarray(np.minimum(255,a).astype('uint8')))
 p.save('farewell')
def credits():
 def accent(p,x,y,w):
    drawline(p,[(x,y),(x+w,y)],'#646986',.9)
    arc(p,x+w-13,y,25,7,-31,'#a18451',1.01,-.36*pi,1.51*pi)
    star(p,x+w-13,y,8,GILT)
 p=Plate(1920,1080)
 p.pen('S',-73,464,958,'roman','#355ba1',opacity=.24,tooth=.94)
 p.pen('M',159,758,558,'roman','#5858aa',opacity=.19,tooth=.92)
 filmname(p,160,322)
 accent(p,170,554,526)
 p.pen('制作者',174,626,37,'xin',GILT,sp=5)
 p.pen('Milla',167,764,124,'bold',INK,tooth=.15,angle=4)
 p.save('C0')
 p=Plate(1920,1080)
 p.pen('Music',1122,226,106,'bold',INK,angle=4,tooth=.17)
 p.pen('配乐',1588,218,42,'xin',GILT,sp=6)
 accent(p,1137,326,570)
 for y,t,n in [(412,'小步舞曲','陈绮贞'),(600,'刻在我心底的名字','卢广仲')]:
    p.pen(t,1138,y,56,'xin',INK,sp=3)
    p.pen(n,1140,y+85,36,'xin','#d6bb8d',sp=4)
 p.pen('Fly Me to the Moon',1134,790,53,'nib',INK,angle=1,fit=645,tooth=.08)
 p.pen('The Macarons Project',1140,870,35,'booki','#d6bb8d',fit=608)
 p.save('C1')
 p=Plate(1920,1080)
 p.pen('Cowboy Bebop',157,410,82,'bold',INK,fit=707,angle=3,tooth=.18)
 p.pen('美术采样',171,266,38,'xin',GILT,sp=3.5)
 p.pen('星际牛仔',171,516,44,'xin',INK,sp=5.)
 accent(p,173,623,583)
 p.pen('三维制作',170,712,37,'xin',GILT,sp=3.)
 p.pen('Blender',171,806,57,'booki',INK)
 p.save('C2')
 p=Plate(1920,1080)
 p.pen('晚安，地球。',1128,495,82,'xin',INK,sp=5,angle=2,tooth=.14)
 p.pen('Goodnight, Earth.',1142,620,51,'nib',GILT,angle=3,tooth=.15,fit=578)
 star(p,1674,456,11,GILT)
 p.save('C3')
 p=Plate(1920,1080)
 p.pen('Moons',1099,361,111,'bold',INK,angle=3,tooth=.16)
 p.pen('卫星与轨道',1111,474,46,'xin',GILT,sp=5)
 accent(p,1118,556,576)
 p.pen('456',1110,658,60,'booki',INK)
 p.pen('条卫星轨道',1256,660,41,'xin',INK,sp=3)
 p.pen('NASA   /   JPL   /   NAIF',1117,751,39,'roman','#ded2bd')
 p.save('C4')
 p=Plate(1920,1080)
 p.pen('Starlight',142,275,104,'bold',INK,angle=3,tooth=.16)
 p.pen('星图',161,381,42,'xin',GILT,sp=4)
 p.pen('XHIP   /   D3-Celestial (Olaf Frohn)',161,449,40,'booki',INK,fit=700)
 p.pen('Gaia EDR3   /   ESA   /   DPAC   /   CDS',161,505,33,'booki','#d6bb8d',fit=690)
 accent(p,163,551,616)
 p.pen('天体纹理',161,646,42,'xin',GILT,sp=4.)
 p.pen('Solar System Scope',162,730,43,'booki',INK)
 p.pen('Celestia Project',162,799,43,'booki',INK)
 p.save('C5')
 p=Plate(1920,1080)
 p.pen('Solar Minuet',1039,361,79,'nib',GILT,angle=3,fit=684,tooth=.14)
 accent(p,1051,471,618)
 p.pen('抬头时，我们看见点点星光。',1051,578,50,'xin',INK,sp=2,fit=746)
 p.pen('把时间画进去，便有了这支舞。',1051,676,50,'xin',INK,sp=2,fit=751)
 p.save('C6')
def end():
 p=Plate(1920,1080)
 p.im.paste('#050714',(0,0,3840,2160))
 p.pen('S',-111,358,847,'roman','#4059ae',opacity=.49,tooth=.98)
 p.pen('M',108,720,674,'roman','#453e88',opacity=.64,tooth=.98)
 for r in range(3):arc(p,410,565,829+111*r,224+r*32,-21.-r*6,'#202b45',.86)
 import json
 record=json.loads((DATA_DIR/'credits.json').read_text(encoding='utf8'))
 filmname(p,109,189)
 p.pen('制作者',127,480,48,'xin',GILT,sp=4)
 p.pen('Milla',112,604,141,'bold',INK,angle=5,tooth=.17)
 p.pen('Space Cowboy',410,697,34,'nib','#b5b4df',angle=2)
 star(p,712,680,12,GILT)
 drawline(p,[(124,777),(703,777)],'#52628a',.77)
 p.pen('净制作时长',123,830,35,'xin',GILT,sp=1)
 p.pen(f"{record['hours']} h  {record['minutes']:02d} min",382,829,38,'booki',INK)
 p.pen('模型工时，不包含构思',124,883,27,'xin','#bfcae1',sp=1)
 p.pen('消耗',124,955,35,'xin',GILT,sp=1)
 p.pen('Token',217,954,34,'booki',GILT)
 p.pen('约',383,956,32,'xin',INK)
 width=p.pen(f"{record['total']/10000:,.0f}",427,953,37,'booki',INK)
 p.pen('万',442+width,955,34,'xin',INK)
 p.pen('含缓存',500+width,956,26,'xin','#bfcae1')
 rows=[
  ('制作模型','gpt-6.3 Astra Max','booki'),('美术采样','星际牛仔','xin'),('配乐','陈绮贞《小步舞曲》','xin'),('','卢广仲《刻在我心底的名字》','xin'),
  ('片尾曲','The Macarons Project   /   Fly Me to the Moon','booki'),
  ('三维制作','Blender 5.3.1','roman'),('图形渲染','NVIDIA GeForce RTX 5060 Laptop GPU','roman'),
  ('天文数据','NASA   /   JPL   /   NAIF','roman'),('','science.nasa.gov      ssd.jpl.nasa.gov      naif.jpl.nasa.gov','ital'),
  ('恒星星表','XHIP   /   D3-Celestial (Olaf Frohn)','roman'),
  ('银河星带','Gaia EDR3   /   ESA   /   DPAC   /   CDS','roman'),
  ('天体纹理','Solar System Scope   /   Celestia Project','roman'),
  ('','solarsystemscope.com    /    github.com/CelestiaProject','ital'),
  ('人口数据','United Nations    /    World Population Prospects','roman')]
 for a,(label,val,f) in enumerate(rows):
    y=[87,162,233,294,363,443,507,589,642,710,776,851,899,971][a]
    if label:p.pen(label,829,y,35,'xin','#bbcdeb',sp=2)
    w=p.pen(val,1041,y,(44 if f=='xin' else 35 if label else 28),f,INK if label or f=='xin' else '#b3bdda',fit=776)
    if a==1:p.pen('Cowboy Bebop',1060+w,y,36,'nib',GILT)
 p.save('End')
# Spoken-in-the-head captions. Keep dates and distances beneath the lead lines.
TEXT=[
 ('home',1.13,6.37,'我们的母星，生命的摇篮。','',''),
 ('grain',6.95,11.48,'丰沛的水，滋养着生命。','',''),
 ('tide',18.54,23.77,'月亮牵着海水，一涨，一落。','',''),
 ('altar',25.,29.63,'月亮，也是信仰与团圆的象征。','',''),
 ('midautumn',31.16,35.78,'农历八月十五，正是中秋。','',''),
 ('question',52.67,59.26,'把它们走过的路都画下来，','会是什么样？',''),
 ('minuet',400.37,406.71,'你看，它们跟着太阳往前走，','多像一支小步舞曲。','Solar Minuet'),
 ('ours',67.1,73.87,'八十多亿人，随它一起绕着太阳。','',''),
 ('mer',85.35,90.8,'两极的阴影里，藏着水冰。','',''),
 ('ven',101.34,107.22,'启明与长庚，是同一颗星。','',''),
 ('mars',118.16,123.96,'这里，是否曾有过生命？','',''),
 ('jup',149.03,155.16,'木卫一绕四圈，木卫二绕两圈，','木卫三，刚好一圈。',''),
 ('sat',191.04,196.28,'光环里，无数冰粒各自绕行。','',''),
 ('ura',226.23,231.87,'自转轴近乎横卧，四季格外漫长。','',''),
 ('nep',253.28,258.94,'人们靠计算，找到了这颗行星。','',''),
 ('sunenergy',355.25,361.45,'太阳是地球最重要的能量来源。','',''),
 ('fusion',361.9,369.34,'在它的核心，氢聚变成氦，','持续释放巨大的能量。',''),
 ('spots',369.8,376.1,'黑子聚散，耀斑在近旁亮起。','',''),
 ('source',376.5,382.28,'滋养万物的阳光，是生命之源。','',''),
 ('age',382.86,389.6,'太阳还能像今天这样，','稳定发光约五十亿年。',''),
 ('spur',316.83,322.86,'太阳系位于银河系的猎户支臂。','','The Orion Spur'),
 ('milky',324.01,331.1,'绕银河系中心一周，约两亿三千万年。','','The Milky Way'),
 ('there',335.2,339.09,'我们就住在这里。','','Home'),
 ('wide5',145.75,152.41,'同绕一颗木星，各有各的节拍。','',''),
 ('wide6',205.98,212.16,'光环之外，群月也在起舞。','',''),
 ('wide7',261.47,268.27,'它侧过身，身边的月亮也跟着倾斜。','',''),
 ('wide8',308.35,315.32,'海卫一，偏偏反着跳。','','')
]
def words(tag,u,v,en,where):
    wide=where=='wide'
    w=1110 if wide else 850
    p=Plate(w,299)
    wash(p,.8)
    col='#f6eee1'
    if en:p.pen(en,105,57,32,'nib','#e6cc9c',angle=1,fit=w-167)
    for i,s in enumerate([u,v]):
        if s:p.pen(s,103,(139 if en else 87)+i*65,47 if wide else 43,'xin',col,stroke=.23,fit=w-157,sp=.7)
    p.save('line'+tag)
def prep():
 lens10.make((Plate,arc,spot,drawline,INK,GILT),lens10.info(shoot()))
 title()
 panel(1,3)
 for j in CUT_ART:newpanel(j)
 signage()
 for j in range(-1,9):body(j)
 for j,n,a,b in PAIRS:
    peer(j,n)



 for tag,a,b,u,v,en in TEXT:
    words(tag,u,v,en,'wide' if tag in ['spur','milky','there','nep'] else 'narrow')
 # Wide views use a single count and a brief line.
 for j in (0,1):old.chart(j)
 old.guide('plane','黄道面','The ecliptic',3)
 old.guide('family','地月系','Earth and Moon',0)
 old.guide('Solar','太阳系','The Solar System    #01',0)
 old.guide('orbit','太阳的银河轨道','A galactic year',4)
 old.companion(3)
 credits()
 farewell()
 end()
 print('Sheets',len(list(AR.glob('*.png'))))
if __name__=='__main__':prep()

def cuts(upload,textpass,scale,d):
 def tex(im):
    if scale==1:im=im.resize((im.width//2,im.height//2),Image.Resampling.LANCZOS)
    return upload(im)
 items={p.stem[5:]:tex(Image.open(p)) for p in AR.glob('plate*.png') if not p.stem.startswith('plateline') or p.stem[9:] in {t[0] for t in TEXT}}
 black=upload(Image.new('RGBA',(2,2),'#03040a'))
 dots=[]
 for j in range(9):
    p=Plate(18,18);spot(p,9,9,5.,'#'+PALETTE[j]);dots.append(tex(p.im))
 def over(n,x,y,a,width=None,height=None):
    if a<.001:return
    item=items[n] if isinstance(n,str) else n
    w=width or item.width/scale;h=height or item.height/scale
    item.use(0)
    textpass.quad(((x+w*.5)*scale,(H-y-h*.5)*scale),(w*.5*scale,h*.5*scale),opacity=float(a))
 marks=layout(d)
 def paint(k):
    t=k/FPS
    def put(n,x,y,a,b,z=.56):
        if a<t<b:over(n,x,y,gate(t,a,b,z))
    def inset(part,a,b):
        alpha=gate(t,a,b,.8)
        if alpha<.001:return
        over('chart'+str(part),62,706,alpha)
        unit=123./((1.74 if part==0 else 31.5)*AU)
        for j in (range(1,5) if not part else range(5,9)):
            x,y=XYZ[k,j,:2]*unit
            over(dots[j],62+151+x-9,706+164-y-9,alpha)
    def session(j,t0):
        time=t-t0
        if not -.25<time<2.12:return
        tick=np.floor((time+.25)*12.+.00001)/12.
        if j==3:
            fade=gate(tick,0.,2.17,.235)
            over('P3',-641.*(1.-fade)**2,0,fade)
            return
        # A soft double strike, then a still hold. The outside edge changes with each chapter.
        for part in [1,0]:
            x,y,w,h=CUT_ART[j][part]
            offset=.08333 if (part==1) ^ (j in (2,5,8)) else 0.
            e=tick-offset
            fade=gate(e,0.,2.21,.28)
            if fade<.0001:continue
            side=1 if x>=950 else -1
            z=(1.-fade)**2
            dx,dy=side*96*z,0.
            if part==1:
                dx,dy=0.,(81 if y>500 else -81)*z
            over(('Art' if part else 'P')+str(j),x+dx,y+dy,fade)
    if t<61.1:
        put('B3',0,356,.36,11.41,.78)
        put('B-1',0,329,16.96,34.96,.66)
        put('orbit3',0,0,11.71,16.65)
        put('family',70,763,36.75,39.94)
        put('Solar',70,763,39.94,43.35)
        if 43.39<=t<48.39:
            # One ink strike, then a quiet hold.
            if t<45.14:
                over(black,0,0,1.,W,H);over('ink',0,0,1.)
            else:
                v=1.-ease(t,47.83,48.38)
                over('opening',0,0,v)
                dt=max(0.,np.floor((t-45.18)*12.)/12.)
                over('main',0,23.*(1.-ease(dt,0.,.26)),v*ease(dt,0.,.21))
        put('plane',58,824,48.47,52.18)
        inset(0,52.26,59.68)
    for tag,a,b,u,v,en in TEXT:
        wide=tag in ('origin','orbit','spur','milky','there')
        yy=765 if wide else 772
        if tag=='sat':yy=835
        if tag=='jup':yy=735
        solar=tag in ('sunenergy','fusion','spots','source','age')
        if tag=='minuet':yy=741;a,b=edit(a),edit(b)
        elif tag=='question':yy=83
        elif solar:yy=726;a,b=edit(a),edit(b)
        elif tag.startswith('wide'):yy=869;a,b=edit(a),edit(b)
        else:a,b=shift(a),shift(b)
        if tag=='there':yy=727
        put('line'+tag,0,yy,a,b,.49 if b-a<5.55 else .7)
    if BRIDGE[k]:
        for c,j in CUTS:
            if not c-2.68<t<c+1.27:continue
            weight=gate(t,c-2.68,c+1.27,.69)
            for n in sorted(set([0,*HOST[k]])):
                x,y=d['refXY'][k,n];pt=np.array([x,H-y])
                alpha=weight*ease(min(x,W-x,y,H-y),61.,161.)
                if n!=0:over('halo0',x-23,H-y-23,alpha*.89)
                over('ref'+str(n),x-80,H-y-(79 if n else -11),alpha)
    for j,a,b in TRACKS:
        if not (a-.28<t<b):continue
        session(j,a+(ART_DELAY if j!=3 else 0.))
        inset0=next((ta for m,n,ta,tb in PAIRS if j==m),b)
        off={1:4.05,2:4.05,3:4.1,4:4.52,5:3.71,6:3.71,7:3.58,8:3.58}[j]
        if j in HOLD:
            ha,hb=HOLD[j]
            put('survey'+str(j),0,45,ha+.21,hb,.74)
            put('B'+str(j),0,326,hb+.42,inset0-.35)
        else:put('B'+str(j),0,324,a+off,min(b-4.12,inset0-.11))
        if j==3:put('orbit3',0,0,a+4.79,a+13.68)
    if k in marks:
        j=int(d['phase'][k]);fade=BOARD[k]
        over('key'+str(j),0,4,fade)
        over('ruler'+str(j),81,869,fade)
        r=SYSTEM[j][0]/d['width'][k]
        over('bar'+str(j),102.-21*r,869,fade,width=543*r,height=154.)
        for n,i,point,tag in marks[k]:
            f=FOCUS[k] if i==pair_idx[k] else 0.
            if f>.001:
                over('S'+n,0,0,f)
                x,y,r,a,b,tagName,host=lens10.DETS[i]
                over('close'+n,x-153,y-154,lens10.envelope(i,t))
            ring=point-[23,23];name=tag-[63,27]
            if 'leader' in d:d['leader'](point,tag,fade,f)
            if f<1.:
                over('halo0',*ring,fade*.59*(1.-f))
                over('Moon0'+n,*name,fade*.79*(1.-f))
            if f>.001:
                over('halo1',*ring,fade*f)
                over('Moon1'+n,*name,fade*f)
    session(0,SOL+ART_DELAY)
    put('B0',0,320,372.81,407.41)
    # The last survey holds without labels or a second chart.
    put('orbit',84,798,441.62,445.23)
    if CREDITS<=t<PORTRAIT:
        put('farewell',0,0,*BYE)
        over(black,0,0,1.-gate(t,CREDITS,PORTRAIT,.82),W,H)
        return
    if t>=PORTRAIT:
        for tag,(a,b,z) in zip(CARDS,WINDOWS):
            put(tag,0,0,a,b,z)
        over('End',0,0,ease(t,ENDPAGE,ENDPAGE+1.79))
    v=max(1.-ease(t,0.,.5),ease(t,DURATION-5.78,DURATION-.31))
    if t>CREDITS-2.:
        for at in (CREDITS,*JUNCTIONS):
            v=max(v,1.-ease(abs(t-at),0.,.94))
    if v>.001:over(black,0,0,v,W,H)
 return paint
