"""Native 4K Blender project for the perspective edition."""
from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mesh10 import *
from mathutils import Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
base=bpy.context.scene
base.name='01  Milla · 等比连续摄影'
exact=bpy.data.scenes.new('02  太阳巡航 · 空间轨迹')
OUT.mkdir(exist_ok=True)
time=np.arange(TOTAL)/FPS
world=bpy.data.worlds.new('银河 · 深空')
world.use_nodes=True
wt=world.node_tree
bg=wt.nodes.get('Background')
bg.inputs['Color'].default_value=(.0015,.002,.004,1.)
bg.inputs['Strength'].default_value=.4
world['星空']='XHIP 星位及 Gaia EDR3 分区计数由合成层投影。'
def reshape_proteus(geometry):
    for v in geometry.vertices:
        x,y,z=v.co
        F=1.0/(abs(x)**2.4+abs(y)**2.4+abs(z)**2.4)**(1/2.4)
        k=F*(1.+.019*math.sin(x*7.+z*3.)*math.cos(y*5.-z))
        v.co=(x*k*1.025,y*k*.975,z*k*.933)
def settings(sc,stop):
    sc.world=world
    sc.render.resolution_x=W4
    sc.render.resolution_y=H4
    sc.render.resolution_percentage=100
    sc.render.fps=FPS
    sc.render.fps_base=1
    sc.frame_start=1
    sc.frame_end=stop
    sc.sync_mode='FRAME_DROP'
    sc.render.engine='CYCLES'
    sc.cycles.samples=24
    sc.cycles.use_denoising=False
    sc.cycles.max_bounces=1
    sc.cycles.transparent_max_bounces=5
    sc.render.use_persistent_data=True
    sc.view_settings.view_transform='Standard'
    sc.render.image_settings.media_type='VIDEO'
    sc.render.image_settings.file_format='FFMPEG'
    sc.render.ffmpeg.format='MPEG4'
    sc.render.ffmpeg.codec='H264'
    sc.render.ffmpeg.constant_rate_factor='HIGH'
    sc.render.ffmpeg.audio_codec='AAC'
    sc.render.ffmpeg.audio_bitrate=320
    sc.render.filepath='//renders/'+sc.name[:2]+'_'
    for t,label in BOOK:
        if round(t*FPS)<stop:
            sc.timeline_markers.new(label,frame=1+round(t*FPS))
import mesh10
d=filmdata
settings(base,TOTAL)
settings(exact,round(CREDITS*FPS))
def path_material(name,c,opacity):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*c,1.)
    mat.use_nodes=True
    nt=mat.node_tree
    nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    mix=nt.nodes.new('ShaderNodeMixShader')
    tr=nt.nodes.new('ShaderNodeBsdfTransparent')
    em=nt.nodes.new('ShaderNodeEmission')
    out.location=(330,0);mix.location=(90,0);tr.location=(-170,60);em.location=(-170,-80)
    em.inputs[0].default_value=(*c,1.)
    mix.inputs[0].default_value=opacity
    nt.links.new(tr.outputs[0],mix.inputs[1])
    nt.links.new(em.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],out.inputs[0])
    return mat
def track(g,name,pts,r,mat,parent=None,closed=True):
    co=bpy.data.curves.new(name,'CURVE')
    co.dimensions='3D'
    co.bevel_depth=r*S
    co.bevel_resolution=0
    sp=co.splines.new('POLY')
    sp.points.add(len(pts)-1)
    sp.points.foreach_set('co',np.column_stack((pts*S,np.ones(len(pts)))).astype('f4').ravel())
    sp.use_cyclic_u=closed
    co.materials.append(mat)
    obj=create(name,co,g)
    if parent is not None:obj.parent=parent
    return obj
def ellipse(abc,count):
    x=np.arange(count)[:,None]*(2*pi/count)
    return abc[0]+np.cos(x)*abc[1]+np.sin(x)*abc[2]
def lens(sc,grp,name,eye,rot,F):
    cd=bpy.data.cameras.new(name)
    cd.type='PERSP';cd.sensor_fit='HORIZONTAL';cd.sensor_width=36.
    cd.clip_start=.000001;cd.clip_end=10000000.
    cd.passepartout_alpha=1.
    o=create(name,cd,grp)
    o.rotation_mode='QUATERNION'
    key(o,'location',eye*S)
    key(o,'rotation_quaternion',quat_series(rot))
    key(cd,'lens',18./np.tan(np.deg2rad(F)*.5))
    sc.camera=o
    return o
g=group(base,'01 · 行星与日心轨道')
cent=group(base,'00 · 参考系')
def center(j):
    ref=create('中心  '+NAMES[j],None,cent)
    ref.empty_display_size=.002
    key(ref,'location',d['xyz'][:,j]*S)
    return ref
heads=[center(j) for j in range(9)]
mesh10.sun_tracker=heads[0]
camera=lens(base,cent,'连续摄影 · 等比几何',d['eye'],d['axes'],d['fov'])
# Separate linked camera, same optical axis. The five system shots are genuinely orthographic.
ortho_data=bpy.data.cameras.new('卫星群 · 正交')
ortho_data.type='ORTHO';ortho_data.sensor_fit='HORIZONTAL'
ortho_data.clip_start=.000001;ortho_data.clip_end=10000000.
ortho_cam=create('同尺 · 卫星群',ortho_data,cent)
ortho_cam.parent=camera
key(ortho_data,'ortho_scale',d['width']*S)
base.timeline_markers.new('主镜头',frame=1).camera=camera
for j,(a,b) in FAMILIES.items():
    base.timeline_markers.new(NAMES[j]+' · 同尺',frame=1+int(np.ceil(a*FPS-1.e-6))).camera=ortho_cam
    base.timeline_markers.new(NAMES[j]+' · 离开轨道',frame=1+int(np.ceil(b*FPS-1.e-6))).camera=camera
reference=lens(base,cent,'日心 · 换轨',d['refEye'],d['refAxes'],d['refFov'])
for c,j in CUTS:
    base.timeline_markers.new('日心 · '+NAMES[j],frame=1+round((c-2.92)*FPS)).camera=reference
    base.timeline_markers.new('靠近 · '+NAMES[j],frame=1+round((c+1.76)*FPS)).camera=camera
base.camera=camera
satRing=ring_mesh()
satRing.materials.append(shader('土星 · 冰环','8k_saturn_ring_alpha.png',6,rings=True))
line_mats=[path_material('日心 · '+n,tuple(TONE[i]**1.36),.21) for i,n in enumerate(NAMES)]
oblist=[]
for j,n in enumerate(NAMES):
    body=sphere_mesh(n,288,144)
    body.materials.append(shader('阳照 · '+n,FILES[j],j))
    ob=create('%02d  '%j+n,body,g)
    ob.parent=heads[j];ob.scale=(RADII[j]*S,)*3
    ob['平均半径 km']=float(RADII[j])
    ob.rotation_mode='QUATERNION'
    key(ob,'rotation_quaternion',quat_series(ROT[j]@rz(d['spin'][:,j])))
    if j==6:
        o=create('土星环',satRing,g)
        o.parent=ob
    if j==7:
        for ri in [41837,42235,42571,44719,45661,47176,47627,48300,50026,51149]:
            c=ellipse(np.array([[0,0,0],[ri,0,0],[0,ri,0]]),720)
            o=track(g,'天王星环 · '+str(ri),c@ROT[7].T,21 if ri!=51149 else 54,line_mats[7],heads[j])
    if j:
        orbit=track(g,'公转 · '+n,ellipse(PLANES[j-1],4096),PA[j-1]*AU*.00023,line_mats[j],heads[0])
        orbit['轨道倾角 °']=float(PI[j-1])
        orbit['升交点黄经 °']=float(PN[j-1])
        orbit['半长轴 km']=float(PA[j-1]*AU)
        w=d['width']
        ii=np.unique(np.r_[np.arange(0,TOTAL,6),TOTAL-1])
        key(orbit.data,'bevel_depth',S*.00025*np.minimum(w[ii],PA[j-1]*AU*5.)*ease(w[ii]/AU,.00063,.024),at=ii)
    oblist.append(ob)
print('Planets, rig, rings complete',flush=True)
lunar=sphere_mesh('月面',160,80)
lunar.materials.append(shader('月岩','moon.jpg',1))
ice=sphere_mesh('天然卫星',48,24)
ice.materials.append(shader('卫星 · 岩石','moon.jpg',1))
dim=sphere_mesh('测位标记',8,4)
dim.materials.append(path_material('星点',(.75,.87,1.),.87))
all_sat=[]
for j,a,b in TRACKS:
    if j<3:continue
    g=group(base,NAMES[j]+' · 卫星 '+str(BODIES[j]))
    trails=group(base,NAMES[j]+' · 卫星轨道 '+str(BODIES[j]))
    mainlines=path_material(NAMES[j]+' · 主卫星',(.39,.55,.77),.32)
    outer=path_material(NAMES[j]+' · 外围轨道',(.34,.49,.72),.04 if j==6 else .072 if j==5 else .155)
    for i in np.flatnonzero(MNUM==j):
        r=ROWS[i];tag=LATIN[j]+'  '+r['name']
        major=MR[i]>0
        orbit=track(trails,'轨道 · '+tag,ellipse(SAT[i],720 if major else 256),MA[i]*(.00049 if major else .00054),mainlines if major else outer,heads[j])
        for name,value in [('半长轴 km',MA[i]),('倾角 °',MI[i]),('升交点 °',MN[i]),('偏心率',ME[i]),('周期 d',MP[i])]:
            orbit[name]=float(value)
        orbit['参考面']=r['plane']
        orbit['极方向 ICRF']=r['ref_ra']+' / '+r['ref_dec']
        geometry=lunar if j==3 else ice if major else dim
        if r['name'] in SHEETS:
            geometry=sphere_mesh(r['name'],224,112)
            if r['name']=='Proteus':reshape_proteus(geometry)
            geometry.materials.append(shader(r['name'],SHEETS[r['name']],1))
        o=create(tag,geometry,g)
        o.parent=heads[j]
        o['母星']=NAMES[j]
        o['编号']=r['code']
        o['轨道半长轴 km']=float(MA[i])
        if major:o['平均半径 km']=float(MR[i])
        else:o['显示方式']='仅作测位标记，直径未知'
        o.scale=((MR[i] if major else MA[i]*.00125)*S,)*3
        step=1 if major else 5 if MP[i]<50 else 28
        ii=np.unique(np.r_[np.arange(0,TOTAL,1 if j==3 else 15 if major else 85),np.arange(round(a*FPS),round(b*FPS),step),TOTAL-1])
        E=solve(np.deg2rad(MM[i])+(DAYS[ii]-M0[i])*2*pi/MP[i],ME[i])
        p=SAT[i,0]+SAT[i,1]*np.cos(E[:,None])+SAT[i,2]*np.sin(E[:,None])
        key(o,'location',p*S,at=ii)
        if major:
            u=-unit(p)
            z=np.broadcast_to(UZ[i],u.shape)
            mat=np.stack((u,np.cross(z,u),z),axis=2)
            o.rotation_mode='QUATERNION'
            key(o,'rotation_quaternion',quat_series(mat),at=ii)
        all_sat.append(o)
    print('Satellites',j,len(g.objects),len(trails.objects),flush=True)

sweep=group(exact,'太阳系 · 随行轨迹')
mesh10.sun_tracker=create('太阳 · 银河运动参考点',None,sweep)
key(mesh10.sun_tracker,'location',SUN*S)
for j,n in enumerate(NAMES):
    m=oblist[j].data.copy()
    m.materials.clear()
    m.materials.append(shader('空间飞行 · '+n,FILES[j],j))
    ob=create('飞行 · '+n,m,sweep)
    ob.rotation_mode='QUATERNION'
    key(ob,'location',(XYZ[:,j]+SUN)*S)
    ob.scale=(RADII[j]*S,)*3
    key(ob,'rotation_quaternion',quat_series(ROT[j]@rz(d['spin'][:,j])))
    if j==6:
        sr=create('飞行 · 土星环',satRing,sweep)
        sr.parent=ob
    if j:
        track(sweep,'参照 · '+n,ellipse(PLANES[j-1],2048),PA[j-1]*AU*.00024,line_mats[j],mesh10.sun_tracker)
    for seg,(ta,tb) in enumerate([(43.5,61.1),(405.5,GALAXY+2.5)]):
        if not seg and j>4:continue
        ia,ib=round(ta*FPS),round(tb*FPS)
        o=track(sweep,'尾迹 · '+n,(XYZ[ia:ib+1,j]+SUN[ia:ib+1]),AU*(.00114 if not seg else .014),line_mats[j],closed=False)
        co=o.data
        co.bevel_factor_mapping_end='SPLINE';co.bevel_factor_mapping_start='SPLINE'
        ramp=np.arange(ib-ia+1)/(ib-ia)
        key(co,'bevel_factor_end',ramp,ia+1)
        key(co,'bevel_factor_start',np.maximum(0,ramp-.5),ia+1)
        for f,b in [(1,True),(ia+1,False),(ib+1,True)]:
            for prop in ('hide_render','hide_viewport'):
                setattr(o,prop,b);o.keyframe_insert(data_path=prop,frame=f)
lens(exact,sweep,'随行镜头',SUN+d['target']+d['eye'],d['axes'],d['fov'])
exact.frame_set(3330)
base['长度单位']='1 BU = 100000 km'
base['制作者']='Milla'
def co(o,path):
    ad=o.animation_data
    curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    out=[]
    for c in curves:
        if c.data_path==path:
            v=np.empty(TOTAL*2,'f4')
            c.keyframe_points.foreach_get('co',v)
            out.append(v[1::2].astype(float))
    return np.column_stack(out)
from mathutils import Quaternion
xyz=np.stack([co(o,'location')/S for o in heads],axis=1)
eye=co(camera,'location')/S
quat=co(camera,'rotation_quaternion')
axes=np.stack([np.array(Quaternion(q).to_matrix()) for q in quat])
fov=np.rad2deg(2*np.arctan(18./co(camera.data,'lens')[:,0]))
assert len(all_sat)==456
assert np.max(np.abs(axes-d['axes']))<2.e-6
assert np.max(np.abs(xyz-d['xyz'])/np.maximum(norm(d['xyz'])[:,:,None],1.))<1.e-6
assert np.max(np.abs(fov-d['fov']))<.0001
err=np.abs(eye-d['eye'])/d['width'][:,None]
print("Camera precision in screen widths",err.max(),np.argmax(err)//3,flush=True)
assert np.max(err)<2.5e-6
print('Blender coordinates verified',xyz.shape,axes.shape,flush=True)
refAxes=np.stack([np.array(Quaternion(q).to_matrix()) for q in co(reference,'rotation_quaternion')])
refEye=co(reference,'location')/S
assert np.max(np.abs(refAxes-d['refAxes']))<2.e-6
assert np.max(np.abs(refEye-d['refEye'])/d['refWidth'][:,None])<2.5e-6
np.savez(OUT/'camera.npz',xyz=xyz,eye=eye,axes=axes,fov=fov,width=d['width'],spin=d['spin'],refEye=refEye,refAxes=refAxes,refWidth=d['refWidth'],refFov=d['refFov'])
base.frame_set(1)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        v=a.spaces.active
        v.camera=camera
        v.overlay.show_overlays=False
        v.show_gizmo=False
        v.shading.type='SOLID'
        v.shading.color_type='TEXTURE'
        v.shading.light='STUDIO'
        v.shading.studio_light='paint.sl'
        v.shading.show_specular_highlight=False
        v.shading.background_type='VIEWPORT'
        v.shading.background_color=(.002,.004,.009)
        v.clip_start=.000001
        v.clip_end=10000000.
        v.region_3d.view_distance=31.
        v.region_3d.view_location=(0,0,0)
        v.region_3d.view_perspective='CAMERA'
        v.region_3d.view_camera_zoom=11.
    if a.type=='PROPERTIES':
        a.spaces.active.context='SCENE'
info=bpy.data.texts.new('说明 · 镜头与合成.txt')
info.write("""太阳系 · 小步舞曲     Solar Minuet
制作者   Milla
01  连续摄影。摄像机、太阳、行星、卫星均按同一线性坐标尺，1 BU 对应 100000 km。
为保留近景精度，世界原点随摄影机目标平移。变焦以视野宽度的对数插值。数字键盘 0 进入或退出镜头。
太阳与行星的半径采用平均值。J2000 平均轨道，固定倾角、偏心率、升交点和近日点方向，平近点角按时间推进，地球用地月质心近似。
456 条卫星轨道按母星分组。公开半径采用 JPL 物理量表。未纳入该半径表的卫星只留测位光点。成片中无法分辨的天体加了屏幕微光。十五颗主要卫星使用独立的 Celestia 贴图。没有单独贴图的微小卫星使用示意材质。
卫星倾角和升交点在各自参考面上定义。黄道面、行星赤道面、各卫星的拉普拉斯面按 ICRF 方向统一。Puck 使用较新的历元。S/2009 S 1 缺完整根数，按 B 环内约 116914 km 圆轨道近似。月球采用平均轨道。保留顺逆行方向。
镜头使用变速历时。固定平均轨道忽略进动与摄动。自转相位和自转速度为画面设计。动画不可用作指定日期的位置或食时预报。
02  太阳巡航。日心轨道整体沿近似银河旋转方向平移。为看清绕行，缩短了前进的螺距。世界尾迹在两段飞行中显现。三维天体和轨道保持线性几何。
合成参见 render.py。最终光晕、星图、轨迹笔触、字稿及影调在独立 GPU 合成中完成。01、02 是可编辑的三维底层。
天文数据
https://ssd.jpl.nasa.gov/planets/approx_pos.html
https://ssd.jpl.nasa.gov/planets/phys_par.html
https://ssd.jpl.nasa.gov/sats/discovery.html
https://ssd.jpl.nasa.gov/sats/elem/
https://ssd.jpl.nasa.gov/sats/phys_par/
https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc
https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html
https://en.wikipedia.org/wiki/S/2009_S_1
星图  ESA/Gaia/DPAC · CDS/Unistra · Gaia EDR3\nhttps://alasky.cds.unistra.fr/ancillary/GaiaEDR3/density-map/\n星图  XHIP（Anderson & Francis, 2012）及 D3-Celestial，Olaf Frohn
https://github.com/ofrohn/d3-celestial
纹理  Solar System Scope，光照、调色和投影处理，采用 CC BY 4.0
https://www.solarsystemscope.com/textures/
https://creativecommons.org/licenses/by/4.0/
""")
info.write((BASE/'licenses'/'D3-Celestial.txt').read_text(encoding='utf8'))
for fn in ('orbits.py','flight.py','choreo3.py','voyage.py','movement6.py','sixth.py','seventh.py','eighth.py','ninth.py','tenth.py'):
    tab=bpy.data.texts.new('附录 · '+fn+'.txt')
    tab.write((ROOT/fn).read_text(encoding='utf8'))
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Solar_Minuet.blend'),compress=True,relative_remap=False)
print('Saved Solar Minuet V14',flush=True)
