"""Blender 5.x --background --factory-startup --python tools/preview.py
Read the shipped DIGM, not the modeller scene. Also exports a reusable .blend source.
"""
from pathlib import Path
from mathutils import Vector
from struct import unpack_from
import bpy, numpy as np, tomllib

root=Path(__file__).resolve().parents[1]
folder=root/'dq_g350d_45'
out=root/'preview'; out.mkdir(exist_ok=True)
# Read each exported model independently; preview poses never enter game files.
variant=globals().get('variant')
if variant is None:
    import runpy
    for item in tomllib.loads((folder/'mod.toml').read_text('utf8'))['item']:
        runpy.run_path(__file__,init_globals={'variant':Path(item['file']).stem})
    raise SystemExit(0)
conf=tomllib.loads((folder/(variant+'.toml')).read_text('utf8'))['model']
blob=(folder/conf['file']).read_bytes()
magic,version,nn,nd,nv,ni=unpack_from('<4s5I',blob)
assert magic==b'DIGM' and version==4
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=44
scene.cycles.max_bounces=4
scene.cycles.use_denoising=True
scene.cycles.transparent_max_bounces=8
scene.render.resolution_x=1600;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('North light')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.57,.647,.77,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
try:
    settings=bpy.context.preferences.addons['cycles'].preferences
    settings.compute_device_type='OPTIX'; settings.get_devices()
    use_gpu=False
    for d in settings.devices:
        d.use=d.type=='OPTIX' and '5090' in d.name
        use_gpu |= d.use
    if use_gpu:scene.cycles.device='GPU'
except Exception as e:print('CPU render:',e)


def linear(rgb):
    a=np.array(rgb);return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)


def material(name,rgb,metal=.0,rough=.45,window=False):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    bs=nodes['Principled BSDF']; bs.inputs['Roughness'].default_value=rough
    bs.inputs['Base Color'].default_value=(*linear(rgb),1);mat.diffuse_color=(*linear(rgb),1)
    bs.inputs['Metallic'].default_value=metal
    if window:
        cut=nodes.new('ShaderNodeBsdfTransparent'); cut.inputs[0].default_value=(.74,.86,.9,1)
        mix=nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.62
        links.new(bs.outputs[0],mix.inputs[1]);links.new(cut.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],nodes['Material Output'].inputs[0])
    return mat

paint=material('Olive | factory',conf['paint']['bodywork'],.23,.39)
window=material('Laminated glass',(.18,.29,.35),.4,.12,True)
materials={}

def by_rgb(rgb):
    if rgb not in materials:
        val=max(rgb)
        metal=.66 if val>=72 and (max(rgb)-min(rgb))<32 else .19
        rough=.31 if val>=72 else .53
        if rgb in [(25,28,32),(32,36,40)]:metal,rough=0,.81
        materials[rgb]=material('#%02x%02x%02x'%rgb,np.array(rgb)/255,metal,rough)
    return materials[rgb]


def conv(v):return np.asarray(v)[...,[0,2,1]]*[1,-1,1]

parts=[]
for i in range(nn):
    name,parent,*xf=unpack_from('<32si7f',blob,24+64*i)
    assert xf[3:]==[0,0,0,1]
    obj=bpy.data.objects.new(name.rstrip(b'\0').decode(),None);scene.collection.objects.link(obj)
    if parent>=0:obj.parent=parts[parent]
    obj.location=conv(xf[:3]);obj.empty_display_size=.04;parts.append(obj)
po=24+64*nn;vo=po+20*nd;io=vo+28*nv
vertex=np.frombuffer(blob,'<f4',nv*7,vo).reshape(nv,7)
rgba=vertex.view(np.uint8)[:,24:28]
for i in range(nd):
    part,slot,first,count,base=unpack_from('<5I',blob,po+i*20)
    ids=np.frombuffer(blob,'<u4',count,io+first*4).reshape(-1,3)
    end=base+1+int(ids.max()); verts=vertex[base:end]
    mesh=bpy.data.meshes.new(parts[part].name+' geometry')
    mesh.from_pydata(conv(verts[:,:3]).tolist(),[],ids.tolist());mesh.update()
    obj=bpy.data.objects.new(mesh.name,mesh);scene.collection.objects.link(obj);obj.parent=parts[part]
    if slot==0:mesh.materials.append(paint)
    elif slot==5:mesh.materials.append(window)
    else:
        colors,ix=np.unique(rgba[base:end,:3][ids[:,0]],axis=0,return_inverse=True)
        for c in colors:mesh.materials.append(by_rgb(tuple(map(int,c))))
        mesh.polygons.foreach_set('material_index',ix.astype(np.int32))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(ids),dtype=bool))
    mesh.normals_split_custom_set_from_vertices(conv(verts[:,3:6]).tolist())

bpy.ops.mesh.primitive_plane_add(size=1000, location=(0,0,.003))
bpy.context.object.data.materials.append(material('Studio floor',(.59,.623,.63),.04,.62))

def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()

def light(pos,power,size,color):
    bpy.ops.object.light_add(type='AREA',location=pos);obj=bpy.context.object
    obj.data.shape='DISK';obj.data.size=size;obj.data.energy=power;obj.data.color=color;aim(obj,(0,0,1))

light((3,-4,7),720,4.7,(1,.946,.842));light((-4,-1,4.8),570,4.3,(.78,.89,1))
light((1.1,4.3,5.3),1000,3.0,(.99,.98,.92));light((6,.5,2.65),245,4,(.75,.88,1))
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.lens=56
length=1.18 if variant=='six' else 0
rise={'g350d':.08,'tracks':.235,'lift':.25,'six':.17}[variant]
views=[('front',(5.95,-8.4,3.17)),('rear',(-6.8,7.9,3.35))]
if variant=='g350d':
    views += [('grille',(0,-4.72,1.02)),('low',(1.45,-4.37,.429)),('lamps',(0,6.28,1.18))]
else:
    views.append(('side',(10.7,.1,2.56)))
for name,pos in views:
    cam.data.lens=56
    cam.location=pos
    if name in ('grille','low'):
        cam.data.lens=48
        aim(cam,(0,-2.205,.91+rise))
    elif name=='lamps':
        cam.data.lens=59
        aim(cam,(0,2.3,1.16))
    else:
        ctr=Vector((0,.08+length/2,1.074+rise*.66))
        cam.location=ctr+(Vector(pos)-Vector((0,.08,1.074)))*(1+length*.157+(.045 if variant=='tracks' else 0))
        aim(cam,ctr)
    scene.render.filepath=str(out/(('' if variant=='g350d' else variant+'-')+name+'.png'))
    if name=='front' and variant=='g350d':
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'StationWagon45.blend'),compress=True)
    bpy.ops.render.render(write_still=True)
