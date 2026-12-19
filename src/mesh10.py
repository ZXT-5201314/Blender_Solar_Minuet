from tenth import *
import bpy, math
from mathutils import Matrix
S=1/100000.
maps=BASE / 'textures'
images={}
filmdata=shoot()

def texture(name):
    if name not in images:
        im=bpy.data.images.load(str(maps/name))
        im.pack()
        images[name]=im
    return images[name]


def create(name,data,collection):
    ob=bpy.data.objects.new(name,data)
    collection.objects.link(ob)
    return ob

def group(sc,name):
    g=bpy.data.collections.new(name)
    sc.collection.children.link(g)
    return g

def key(owner,path,values,start=1,at=None):
    """Bake sampled coordinates to linear native F-curves for script-free playback."""
    a=np.asarray(values,dtype='f4')
    if a.ndim==1:
        a=a[:,None]
    if not owner.animation_data:
        owner.animation_data_create()
    ad=owner.animation_data
    if ad.action is None:
        act=bpy.data.actions.new(owner.name+' · 动画')
        ad.action=act
        slot=act.slots.new(owner.id_type,owner.name)
        ad.action_slot=slot
        layer=act.layers.new('Animation')
        strip=layer.strips.new(type='KEYFRAME')
        bag=strip.channelbag(slot,ensure=True)
    else:
        bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    frames=np.arange(len(a),dtype='f4')+start
    if at is not None:frames=np.asarray(at,dtype='f4')+1
    for axis,seq in enumerate(a.T):
        fc=bag.fcurves.new(data_path=path,index=axis)
        fc.keyframe_points.add(len(a))
        fc.keyframe_points.foreach_set('co',np.column_stack((frames,seq)).ravel())
        fc.keyframe_points.foreach_set('interpolation',np.full(len(a),1,dtype=np.int32))
        fc.update()
    if a.shape[1]==1:
        setattr(owner,path,float(a[0,0]))
    else:
        setattr(owner,path,a[0])

def quat_series(axes):
    result=np.array([tuple(Matrix(m).to_quaternion()) for m in axes])
    negative=(result[1:]*result[:-1]).sum(axis=1)<0
    result[1:]*=np.cumprod(np.where(negative,-1,1))[:,None]
    return result

def sphere_mesh(name,segments=144,rings=72):
    verts=[]
    for i in range(rings+1):
        phi=pi*(i/rings-.5)
        for j in range(segments):
            az=2*pi*(j/segments-.5)
            verts.append((math.cos(az)*math.cos(phi),math.sin(az)*math.cos(phi),math.sin(phi)))
    faces=[]
    uv=[]
    for i in range(rings):
        for j in range(segments):
            a,b=i*segments+j,i*segments+(j+1)%segments
            faces.append((a,b,b+segments,a+segments))
            uv.extend([(j/segments,i/rings),((j+1)/segments,i/rings),((j+1)/segments,(i+1)/rings),(j/segments,(i+1)/rings)])
    return mesh(name,verts,faces,uv,True)

def mesh(name,verts,faces,uv,smooth=False):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    layer=data.uv_layers.new(name='Equirectangular')
    layer.data.foreach_set('uv',np.asarray(uv,dtype=np.float32).ravel())
    if smooth:
        data.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    return data

def ring_mesh():
    seg=640
    v=[]; faces=[]; uv=[]
    for j in range(seg):
        a=2*pi*j/seg
        v.extend([(r*math.cos(a),r*math.sin(a),0) for r in (1.16,2.43)])
    for j in range(seg):
        a=2*j; b=(2*j+2)%(seg*2)
        faces.append((a,a+1,b+1,b))
        uv.extend([(0.,.5),(1.,.5),(1.,.5),(0.,.5)])
    return mesh('土星环 · 径向密度',v,faces,uv)

def shader(name,file=None,index=None,display=False,rings=False,orbit=False):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.diffuse_color=tuple(RGB[index]**2.2 if index is not None else [.005,.009,.017])+(1.,)
    nodes=mat.node_tree.nodes
    nodes.clear()
    link=mat.node_tree.links.new
    def node(type,x,y):
        n=nodes.new('ShaderNode'+type)
        n.location=(x,y)
        return n
    def connect(value,target):
        if isinstance(value,bpy.types.NodeSocket):
            link(value,target)
        else:
            target.default_value=value
    def vec(op,x,y,a,b=None):
        n=node('VectorMath',x,y)
        n.operation=op
        connect(a,n.inputs[0])
        if b is not None:
            connect(b,n.inputs[3 if op=='SCALE' else 1])
        return n.outputs[1 if op=='DOT_PRODUCT' else 0]
    def mathnode(op,x,y,a,b,clamp=False):
        n=node('Math',x,y)
        n.operation=op
        connect(a,n.inputs[0]); connect(b,n.inputs[1])
        n.use_clamp=clamp
        return n.outputs[0]
    out=node('OutputMaterial',1080,40)
    em=node('Emission',660,80)
    final=em.outputs[0]
    if file:
        tx=node('TexImage',-840,490)
        tx.image=texture(file)
        color=tx.outputs[0]
    if orbit:
        color=tuple(.27*TONE[index]**1.6)+(1.,)
    elif rings:
        em.inputs[1].default_value=2.7
        transparent=node('BsdfTransparent',600,-140)
        mix=node('MixShader',880,60)
        link(tx.outputs[1],mix.inputs[0])
        link(transparent.outputs[0],mix.inputs[1])
        link(final,mix.inputs[2])
        final=mix.outputs[0]
    elif index is None:
        em.inputs[1].default_value=1.
    elif index==0:
        color=vec('MULTIPLY',100,230,color,(1.,.87,.55))
        em.inputs[1].default_value=2.65
    else:
        if index==3:
            clouds=node('TexImage',-840,200)
            clouds.image=texture('8k_earth_clouds.jpg')
            color=vec('ADD',-440,390,color,vec('SCALE',-620,190,clouds.outputs[0],.86))
        geom=node('NewGeometry',-870,-80)
        normal=geom.outputs['Normal']
        if display:
            light=(-.64,.57,.51)
        elif '原比' not in name:
            info=node('TexCoord',-1280,-240)
            info.object=sun_tracker
            unit=vec('NORMALIZE',-1080,-260,info.outputs['Object'])
            light=vec('SCALE',-880,-420,unit,-1.)
        else:
            info=node('ObjectInfo',-1280,-240)
            unit=vec('NORMALIZE',-1080,-260,info.outputs['Location'])
            light=vec('SCALE',-880,-420,unit,-1.)
        cosine=vec('DOT_PRODUCT',-640,-90,normal,light)
        ndl=mathnode('ADD',-460,-110,cosine,.085,True)
        lum=mathnode('POWER',-280,-110,ndl,.65)
        lum=mathnode('MULTIPLY',-100,-110,lum,1.37)
        lum=mathnode('ADD',80,-110,lum,.013)
        lit=vec('SCALE',260,250,color,lum)
        facing=node('LayerWeight',-480,-400)
        facing.inputs[0].default_value=.5
        mask=mathnode('POWER',-260,-420,facing.outputs['Facing'],3.4)
        rim=vec('SCALE',80,-370,tuple(RGB[index]**2*(.67 if index==3 else .26)),mask)
        color=vec('ADD',460,160,lit,rim)
        if index==3:
            night=node('TexImage',-410,700)
            night.image=texture('8k_earth_nightmap.jpg')
            darkness=mathnode('MULTIPLY',-200,620,cosine,-6.,True)
            lamps=vec('SCALE',30,620,night.outputs[0],darkness)
            color=vec('ADD',480,490,color,lamps)
    connect(color,em.inputs[0])
    link(final,out.inputs[0])
    if file:
        nodes.active=tx
    return mat
