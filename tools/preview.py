"""Blender 5.x --background --factory-startup --python tools/preview.py
Read the shipped DIGM, not the modeller scene. Also exports a reusable .blend source.
"""
from math import radians
from pathlib import Path
from struct import unpack_from
from mathutils import Quaternion, Vector
import bpy, numpy as np, tomllib

root = Path(__file__).resolve().parents[1]
folder = root / 'dq_g350d_45'
out = Path(globals().get('output_dir', root / 'preview'))
out.mkdir(exist_ok=True)
# Read each exported model independently; preview poses never enter game files.
variant = globals().get('variant')
if variant is None:
    import runpy
    for item in tomllib.loads((folder / 'mod.toml').read_text('utf8'))['item']:
        runpy.run_path(__file__, init_globals={'variant': Path(item['file']).stem})
    raise SystemExit(0)

PAINT_STYLES = {
    'bodywork': ((0.345, 0.390, 0.261), 0.23, 0.39),
    'fenders': ((0.145, 0.160, 0.170), 0.06, 0.58),
    'bumpers': ((0.155, 0.172, 0.184), 0.45, 0.44),
    'rack': ((0.125, 0.140, 0.152), 0.55, 0.42),
    'rims': ((0.210, 0.230, 0.245), 0.78, 0.30),
}
DIAL_PARTS = {'cab_dial', 'cab_needle_speed', 'cab_needle_rev', 'cab_grade', 'cab_grade_rev'}
RISE_BY_VARIANT = {
    'g350d': 0.08, 'tracks': 0.235, 'lift': 0.25, 'six': 0.17,
    'crane': 0.17, 'tipper': 0.17, 'plow': 0.17, 'trailer': 0.0,
}


def parse_digm_v4(blob: bytes):
    """Parse DIGM v4 header, nodes, draw calls, vertices, indices and optional paint tail."""
    magic, version, nn, nd, nv, ni = unpack_from('<4s5I', blob)
    assert magic == b'DIGM' and version == 4, f'Expected DIGM v4, got {magic!r} v{version}'
    po = 24 + 64 * nn
    vo = po + 20 * nd
    io = vo + 28 * nv
    to = io + 4 * ni
    if len(blob) >= to + 4:
        paint_count = unpack_from('<I', blob, to)[0]
        names_end = to + 4 + 32 * paint_count
        if len(blob) >= names_end + 4 * nd:
            paint_names = [
                unpack_from('<32s', blob, to + 4 + 32 * k)[0].rstrip(b'\0').decode('ascii')
                for k in range(paint_count)
            ]
            prim_paint_area = unpack_from(f'<{nd}i', blob, names_end)
        else:
            paint_names = ['bodywork']
            prim_paint_area = (-1,) * nd
    else:
        paint_names = ['bodywork']
        prim_paint_area = (0,) * nd
    return nn, nd, nv, ni, po, vo, io, paint_names, prim_paint_area


def linear(rgb):
    a = np.asarray(rgb, dtype=np.float64)
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def conv(v):
    """Dirt Town (X left, Y up, Z forward) -> Blender (X left, -Z back, Y up); det = +1."""
    return np.asarray(v)[..., [0, 2, 1]] * [1, -1, 1]


def set_emission(mat, rgb, strength: float):
    bs = mat.node_tree.nodes['Principled BSDF']
    if 'Emission Color' in bs.inputs:
        bs.inputs['Emission Color'].default_value = (*linear(rgb), 1.0)
    elif 'Emission' in bs.inputs:
        bs.inputs['Emission'].default_value = (*linear(rgb), 1.0)
    if 'Emission Strength' in bs.inputs:
        bs.inputs['Emission Strength'].default_value = strength


def material(name, rgb, metal=0.0, rough=0.45, window=False, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bs = nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value = rough
    lin = tuple(float(x) for x in linear(rgb))
    bs.inputs['Base Color'].default_value = (*lin, 1.0)
    mat.diffuse_color = (*lin, 1.0)
    bs.inputs['Metallic'].default_value = metal
    if emission > 0.0:
        set_emission(mat, rgb, emission)
    if window:
        cut = nodes.new('ShaderNodeBsdfTransparent')
        cut.inputs[0].default_value = (0.74, 0.86, 0.90, 1.0)
        mix = nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = 0.62
        links.new(bs.outputs[0], mix.inputs[1])
        links.new(cut.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], nodes['Material Output'].inputs[0])
    return mat


def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()


def make_area_light(pos, power, size, color, target=(0, 0, 1)):
    bpy.ops.object.light_add(type='AREA', location=pos)
    obj = bpy.context.object
    obj.data.shape = 'DISK'
    obj.data.size = size
    obj.data.energy = power
    obj.data.color = color
    aim(obj, target)
    return obj


def _snapshot_objects(objs):
    snap = {}
    for o in objs:
        if o is None:
            continue
        snap[o] = (
            o.location.copy(),
            o.rotation_mode,
            o.rotation_euler.copy(),
            o.rotation_quaternion.copy(),
            o.scale.copy(),
        )
    return snap


def _restore_objects(snap):
    for o, (loc, mode, eul, quat, scale) in snap.items():
        o.location = loc
        o.rotation_mode = mode
        o.rotation_euler = eul
        o.rotation_quaternion = quat
        o.scale = scale


def _rotate_about_axis(part_map, name: str, deg: float):
    part_obj = part_map.get(name)
    axis_obj = part_map.get(name + '_axis')
    if part_obj is None or axis_obj is None or axis_obj.location.length < 1e-6:
        return
    part_obj.rotation_mode = 'QUATERNION'
    part_obj.rotation_quaternion = Quaternion(axis_obj.location.normalized(), radians(deg))


def _aim_dt_z(child_obj, world_target: Vector, base_length: float):
    """Orient a child object drawn along DT +Z (Blender local -Y) toward world_target."""
    if child_obj is None or child_obj.parent is None:
        return
    bpy.context.view_layer.update()
    parent_mw = child_obj.parent.matrix_world
    origin_w = parent_mw @ child_obj.location
    delta_w = world_target - origin_w
    dist = delta_w.length
    if dist < 1e-4:
        return
    dir_local = (parent_mw.to_3x3().inverted() @ delta_w).normalized()
    child_obj.rotation_mode = 'QUATERNION'
    child_obj.rotation_quaternion = Vector((0.0, -1.0, 0.0)).rotation_difference(dir_local)
    if base_length > 1e-4:
        child_obj.scale = (1.0, dist / base_length, 1.0)


def _pose_crane_work(part_map, dy: float):
    """Temporarily pose the 6x6 recovery crane in working configuration for presentation."""
    names = [
        'outrigger_l', 'outrigger_r', 'jack_l', 'jack_r',
        'crane_turret', 'crane_boom', 'crane_tele',
        'crane_hang_x', 'crane_hang_z', 'crane_hook',
        'crane_cyl_barrel', 'crane_cyl_rod',
        'crane_cable_base', 'crane_cable_barrel', 'crane_cable_shaft', 'crane_cable_end',
    ]
    snap = _snapshot_objects(part_map.get(n) for n in names)

    out_ext = 0.80
    # Lower stabilizer pads from Y = 0.598 + dy (= 0.768 m) down onto floor at Z = 0.003 m.
    jack_drop = max(0.0, 0.598 + dy - 0.003)
    for side, s in (('l', 1.0), ('r', -1.0)):
        ob = part_map.get(f'outrigger_{side}')
        if ob is not None:
            ob.location = ob.location + Vector((s * out_ext, 0.0, 0.0))
        jk = part_map.get(f'jack_{side}')
        if jk is not None:
            jk.location = jk.location + Vector((s * out_ext, 0.0, -jack_drop))

    slew_deg = -28.0
    boom_deg = 35.0
    tele_ext = 1.05
    hoist_drop = 0.85

    q_slew = Quaternion((0.0, 0.0, 1.0), radians(slew_deg))
    q_boom = Quaternion((1.0, 0.0, 0.0), radians(boom_deg))
    q_upper = q_slew @ q_boom

    turret = part_map.get('crane_turret')
    boom = part_map.get('crane_boom')
    tele = part_map.get('crane_tele')
    if turret is not None:
        turret.rotation_mode = 'QUATERNION'
        turret.rotation_quaternion = q_slew
    if boom is not None:
        boom_piv = boom.location.copy()
        boom.rotation_mode = 'QUATERNION'
        boom.rotation_quaternion = q_upper
    else:
        boom_piv = Vector(conv((0.0, 2.02 + dy, -0.72)))

    if tele is not None:
        tele_rest = tele.location.copy()
        tele_local = (tele_rest - boom_piv) + Vector((0.0, tele_ext, 0.0))
        tele.location = boom_piv + q_upper @ tele_local
        tele.rotation_mode = 'QUATERNION'
        tele.rotation_quaternion = q_upper

    tip_local = Vector(conv((0.0, 1.96 + dy, -3.25 - tele_ext))) - boom_piv
    tip_world = boom_piv + q_upper @ tip_local
    for hname in ('crane_hang_x', 'crane_hang_z'):
        hobj = part_map.get(hname)
        if hobj is not None:
            hobj.location = tip_world.copy()
    hook = part_map.get('crane_hook')
    hook_pos = tip_world + Vector((0.0, 0.0, -0.34 - hoist_drop))
    if hook is not None:
        hook.location = hook_pos.copy()

    # Keep hydraulic lift cylinder & hoist cable visually joined between moving pivots.
    bpy.context.view_layer.update()
    cyl_barrel = part_map.get('crane_cyl_barrel')
    cyl_rod = part_map.get('crane_cyl_rod')
    if cyl_barrel is not None and cyl_rod is not None:
        p_base = cyl_barrel.matrix_world @ Vector((0.0, 0.0, 0.0))
        p_rod = cyl_rod.matrix_world @ Vector((0.0, 0.0, 0.0))
        cyl_len = (p_rod - p_base).length
        _aim_dt_z(cyl_barrel, p_rod, max(cyl_len, 0.78))
        _aim_dt_z(cyl_rod, p_base, max(cyl_len, 0.76))

    cable_barrel = part_map.get('crane_cable_barrel')
    cable_shaft = part_map.get('crane_cable_shaft')
    if cable_barrel is not None and cable_shaft is not None:
        p_bot = hook_pos + Vector((0.0, 0.0, 0.12))
        _aim_dt_z(cable_barrel, p_bot, 0.0)
        _aim_dt_z(cable_shaft, p_bot, 1.0)

    bpy.context.view_layer.update()
    return snap


def _pose_tipper_work(part_map, dy: float):
    """Pose 6x6 Heavy Tipper dumping at 44 deg with open tailgate & extended 4-stage telescope."""
    names = ['bed', 'tailgate', 'tip_barrel', 'tip_stage2', 'tip_stage1', 'tip_plunger']
    snap = _snapshot_objects(part_map.get(n) for n in names)

    tip_deg = 44.0
    q_bed = Quaternion((1.0, 0.0, 0.0), radians(-tip_deg))
    bed = part_map.get('bed')
    bed_piv = bed.location.copy() if bed is not None else Vector(conv((0.0, 1.18 + dy, -3.40)))
    if bed is not None:
        bed.rotation_mode = 'QUATERNION'
        bed.rotation_quaternion = q_bed

    tg = part_map.get('tailgate')
    if tg is not None:
        tg_rest = tg.location.copy()
        tg.location = bed_piv + q_bed @ (tg_rest - bed_piv)
        tg.rotation_mode = 'QUATERNION'
        # Gravity keeps the hinged tailgate nearly vertical while the bed tips to 44 deg.
        tg.rotation_quaternion = Quaternion((1.0, 0.0, 0.0), radians(-4.0))

    p_base = Vector(conv((0.0, 0.70 + dy, -0.48)))
    p_top_rest = Vector(conv((0.0, 1.56 + dy, -0.52)))
    p_top = bed_piv + q_bed @ (p_top_rest - bed_piv)
    delta = p_top - p_base
    dist = delta.length
    dir_v = delta.normalized()
    q_cyl = Vector((0.0, -1.0, 0.0)).rotation_difference(dir_v)
    stage_names = ('tip_barrel', 'tip_stage2', 'tip_stage1', 'tip_plunger')
    step = max(0.0, (dist - 0.84) / 3.0)
    for i, sname in enumerate(stage_names):
        sob = part_map.get(sname)
        if sob is not None:
            sob.location = p_base + dir_v * (i * step)
            sob.rotation_mode = 'QUATERNION'
            sob.rotation_quaternion = q_cyl

    bpy.context.view_layer.update()
    return snap


def _pose_plow_work(part_map, dy: float):
    """Pose 4x4 Utility Plow lowered onto grade and angled 22 deg left with live cylinders."""
    names = [
        'push', 'blade_swivel', 'blade',
        'plow_lift_barrel', 'plow_lift_rod',
        'plow_ang_l_barrel', 'plow_ang_l_rod',
        'plow_ang_r_barrel', 'plow_ang_r_rod',
    ]
    snap = _snapshot_objects(part_map.get(n) for n in names)

    lift_deg = -8.5
    ang_deg = 22.0
    q_lift = Quaternion((1.0, 0.0, 0.0), radians(-lift_deg))
    q_ang = Quaternion((0.0, 0.0, 1.0), radians(ang_deg))

    push = part_map.get('push')
    push_piv = push.location.copy() if push is not None else Vector(conv((0.0, 0.48 + dy, 1.82)))
    if push is not None:
        push.rotation_mode = 'QUATERNION'
        push.rotation_quaternion = q_lift

    swiv = part_map.get('blade_swivel')
    if swiv is not None:
        swiv.rotation_mode = 'QUATERNION'
        swiv.rotation_quaternion = q_ang

    blade = part_map.get('blade')
    if blade is not None:
        b_rest = blade.location.copy()
        blade.location = push_piv + q_lift @ (b_rest - push_piv)
        blade.rotation_mode = 'QUATERNION'
        blade.rotation_quaternion = q_lift @ q_ang

    bpy.context.view_layer.update()
    for b_nm, r_nm, ln in (
        ('plow_lift_barrel', 'plow_lift_rod', 0.44),
        ('plow_ang_l_barrel', 'plow_ang_l_rod', 0.45),
        ('plow_ang_r_barrel', 'plow_ang_r_rod', 0.45),
    ):
        ob_b, ob_r = part_map.get(b_nm), part_map.get(r_nm)
        if ob_b is not None and ob_r is not None:
            pb = ob_b.matrix_world @ Vector((0.0, 0.0, 0.0))
            pr = ob_r.matrix_world @ Vector((0.0, 0.0, 0.0))
            _aim_dt_z(ob_b, pr, 0.0)
            _aim_dt_z(ob_r, pb, 0.0)

    bpy.context.view_layer.update()
    return snap


def _pose_trailer_work(part_map):
    """Pose Expedition Ramp Trailer with hydraulic loading ramps lowered and landing jack down."""
    names = [
        'ramps', 'jack_leg',
        'ramp_cyl_l_barrel', 'ramp_cyl_l_rod',
        'ramp_cyl_r_barrel', 'ramp_cyl_r_rod',
    ]
    snap = _snapshot_objects(part_map.get(n) for n in names)

    ramps = part_map.get('ramps')
    if ramps is not None:
        ramps.rotation_mode = 'QUATERNION'
        ramps.rotation_quaternion = Quaternion((1.0, 0.0, 0.0), radians(-115.0))
    jk = part_map.get('jack_leg')
    if jk is not None:
        jk.location = jk.location + Vector((0.0, 0.0, -0.340))

    bpy.context.view_layer.update()
    for side in ('l', 'r'):
        ob_b = part_map.get(f'ramp_cyl_{side}_barrel')
        ob_r = part_map.get(f'ramp_cyl_{side}_rod')
        if ob_b is not None and ob_r is not None:
            pb = ob_b.matrix_world @ Vector((0.0, 0.0, 0.0))
            pr = ob_r.matrix_world @ Vector((0.0, 0.0, 0.0))
            _aim_dt_z(ob_b, pr, 0.0)
            _aim_dt_z(ob_r, pb, 0.0)

    bpy.context.view_layer.update()
    return snap


conf = tomllib.loads((folder / (variant + '.toml')).read_text('utf8'))['model']
blob = (folder / conf['file']).read_bytes()
nn, nd, nv, ni, po, vo, io, paint_names, prim_paint_area = parse_digm_v4(blob)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 44
scene.cycles.max_bounces = 6
scene.cycles.use_denoising = True
scene.cycles.transparent_max_bounces = 8
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new('North light')
scene.world.use_nodes = True
world_bg = scene.world.node_tree.nodes['Background']
DAY_WORLD_COL = (0.57, 0.647, 0.77, 1.0)
DAY_WORLD_STR = 0.45
NIGHT_WORLD_COL = (0.032, 0.062, 0.145, 1.0)
NIGHT_WORLD_STR = 0.14
world_bg.inputs[0].default_value = DAY_WORLD_COL
world_bg.inputs[1].default_value = DAY_WORLD_STR

try:
    settings = bpy.context.preferences.addons['cycles'].preferences
    settings.compute_device_type = 'OPTIX'
    settings.get_devices()
    use_gpu = False
    for d in settings.devices:
        d.use = d.type == 'OPTIX' and '5090' in d.name
        use_gpu |= d.use
    if use_gpu:
        scene.cycles.device = 'GPU'
except Exception as e:
    print('CPU render:', e)

paint_conf = conf.get('paint', {})
paint_mats = {}
for pname, (fallback_rgb, metal, rough) in PAINT_STYLES.items():
    rgb = paint_conf.get(pname, fallback_rgb)
    paint_mats[pname] = material(f'Paint | {pname}', rgb, metal, rough)


def get_paint_mat(area_name: str):
    if area_name not in paint_mats:
        rgb = paint_conf.get(area_name, paint_conf.get('bodywork', (0.345, 0.390, 0.261)))
        paint_mats[area_name] = material(f'Paint | {area_name}', rgb, 0.23, 0.42)
    return paint_mats[area_name]


window = material('Laminated glass', (0.18, 0.29, 0.35), 0.4, 0.12, window=True)
mirror_mat = material('Chrome mirror', (0.88, 0.92, 0.95), metal=1.0, rough=0.02)

materials = {}
lamp_mats = []     # (mat, rgb_01)
beacon_mats = []   # (mat, rgb_01)
dial_mats = []     # (mat, rgb_01)


def by_rgb(rgb, role='solid'):
    key = (role, rgb)
    if key in materials:
        return materials[key]
    rgb01 = tuple(float(c) / 255.0 for c in rgb)
    val = max(rgb)
    if role == 'lamp':
        mat = material('#%02x%02x%02x_lamp' % rgb, rgb01, metal=0.05, rough=0.14, emission=1.8)
        lamp_mats.append((mat, rgb01))
    elif role == 'beacon':
        mat = material('#%02x%02x%02x_beacon' % rgb, rgb01, metal=0.05, rough=0.12, emission=2.0)
        beacon_mats.append((mat, rgb01))
    elif role == 'dial':
        mat = material('#%02x%02x%02x_dial' % rgb, rgb01, metal=0.18, rough=0.35, emission=0.0)
        if val >= 90:
            dial_mats.append((mat, rgb01))
    else:
        metal = 0.66 if val >= 72 and (val - min(rgb)) < 32 else 0.19
        rough = 0.31 if val >= 72 else 0.53
        if rgb in [(25, 28, 32), (32, 36, 40)]:
            metal, rough = 0.0, 0.81
        mat = material('#%02x%02x%02x' % rgb, rgb01, metal, rough)
    materials[key] = mat
    return mat


parts = []
part_map = {}
for i in range(nn):
    raw_name, parent, *xf = unpack_from('<32si7f', blob, 24 + 64 * i)
    assert xf[3:] == [0, 0, 0, 1]
    pname = raw_name.rstrip(b'\0').decode()
    obj = bpy.data.objects.new(pname, None)
    scene.collection.objects.link(obj)
    if parent >= 0:
        obj.parent = parts[parent]
    obj.location = conv(xf[:3])
    obj.empty_display_size = 0.04
    parts.append(obj)
    part_map[pname] = obj

vertex = np.frombuffer(blob, '<f4', nv * 7, vo).reshape(nv, 7)
rgba = vertex.view(np.uint8)[:, 24:28]
for i in range(nd):
    part, slot, first, count, base = unpack_from('<5I', blob, po + i * 20)
    ids = np.frombuffer(blob, '<u4', count, io + first * 4).reshape(-1, 3)
    end = base + 1 + int(ids.max())
    verts = vertex[base:end]
    pname = parts[part].name
    mesh = bpy.data.meshes.new(pname + ' geometry')
    mesh.from_pydata(conv(verts[:, :3]).tolist(), [], ids.tolist())
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    scene.collection.objects.link(obj)
    obj.parent = parts[part]
    if slot == 0:
        area_idx = prim_paint_area[i] if i < len(prim_paint_area) else -1
        area_name = paint_names[area_idx] if 0 <= area_idx < len(paint_names) else 'bodywork'
        mesh.materials.append(get_paint_mat(area_name))
    elif slot == 5:
        mesh.materials.append(window)
    elif slot == 11:
        mesh.materials.append(mirror_mat)
    else:
        if slot == 6:
            role = 'lamp'
        elif slot == 7:
            role = 'beacon'
        elif pname in DIAL_PARTS or pname.startswith('cab_dial_'):
            role = 'dial'
        else:
            role = 'solid'
        colors, ix = np.unique(rgba[base:end, :3][ids[:, 0]], axis=0, return_inverse=True)
        for c in colors:
            mesh.materials.append(by_rgb(tuple(map(int, c)), role=role))
        mesh.polygons.foreach_set('material_index', ix.astype(np.int32))
    mesh.polygons.foreach_set('use_smooth', np.ones(len(ids), dtype=bool))
    mesh.normals_split_custom_set_from_vertices(conv(verts[:, 3:6]).tolist())

# Aim rig-driven parts (driveshafts, pinned rams, cables, 4-stage hoist) in rest pose just like Dirt Town.
bpy.context.view_layer.update()
for _a, _b in (
    ('shaft_f', 'shaft_f_pin'),
    ('shaft_r', 'shaft_r_pin'),
    ('shaft_inter', 'shaft_inter_pin'),
    ('crane_cyl_barrel', 'crane_cyl_rod'),
    ('plow_lift_barrel', 'plow_lift_rod'),
    ('plow_ang_l_barrel', 'plow_ang_l_rod'),
    ('plow_ang_r_barrel', 'plow_ang_r_rod'),
    ('ramp_cyl_l_barrel', 'ramp_cyl_l_rod'),
    ('ramp_cyl_r_barrel', 'ramp_cyl_r_rod'),
):
    _oa, _ob = part_map.get(_a), part_map.get(_b)
    if _oa is not None and _ob is not None:
        _pa = _oa.matrix_world @ Vector((0.0, 0.0, 0.0))
        _pb = _ob.matrix_world @ Vector((0.0, 0.0, 0.0))
        _aim_dt_z(_oa, _pb, 0.0)
        _aim_dt_z(_ob, _pa, 0.0)
if variant == 'crane':
    _hk = part_map.get('crane_hook')
    _cb, _cs = part_map.get('crane_cable_barrel'), part_map.get('crane_cable_shaft')
    if _hk is not None and _cb is not None and _cs is not None:
        _pt = (_hk.matrix_world @ Vector((0.0, 0.0, 0.0))) + Vector((0.0, 0.0, 0.12))
        _aim_dt_z(_cb, _pt, 0.0)
        _aim_dt_z(_cs, _pt, 1.0)
elif variant == 'tipper':
    _dy_t = RISE_BY_VARIANT['tipper']
    _pb = Vector(conv((0.0, 0.70 + _dy_t, -0.48)))
    _pt = Vector(conv((0.0, 1.56 + _dy_t, -0.52)))
    _dv = (_pt - _pb).normalized()
    _qt = Vector((0.0, -1.0, 0.0)).rotation_difference(_dv)
    for _sn in ('tip_barrel', 'tip_stage2', 'tip_stage1', 'tip_plunger'):
        _so = part_map.get(_sn)
        if _so is not None:
            _so.location = _pb.copy()
            _so.rotation_mode = 'QUATERNION'
            _so.rotation_quaternion = _qt
bpy.context.view_layer.update()

bpy.ops.mesh.primitive_plane_add(size=1000, location=(0, 0, 0.003))
bpy.context.object.data.materials.append(material('Studio floor', (0.59, 0.623, 0.63), 0.04, 0.62))

studio_lights = [
    (make_area_light((3.0, -4.0, 7.0), 720, 4.7, (1.0, 0.946, 0.842)), 720.0),
    (make_area_light((-4.0, -1.0, 4.8), 570, 4.3, (0.78, 0.89, 1.0)), 570.0),
    (make_area_light((1.1, 4.3, 5.3), 1000, 3.0, (0.99, 0.98, 0.92)), 1000.0),
    (make_area_light((6.0, 0.5, 2.65), 245, 4.0, (0.75, 0.88, 1.0)), 245.0),
]

# Extra soft rigs used only for cabin / open showcase shots (hidden during normal shots).
cabin_lights = [
    make_area_light(conv((0.05, 1.84 + RISE_BY_VARIANT[variant], 0.24)), 22.0, 0.55,
                    (1.0, 0.95, 0.86), target=conv((0.28, 1.24 + RISE_BY_VARIANT[variant], 0.52))),
    make_area_light(conv((-0.34, 1.56 + RISE_BY_VARIANT[variant], 0.16)), 14.0, 0.45,
                    (0.84, 0.92, 1.0), target=conv((0.36, 1.24 + RISE_BY_VARIANT[variant], 0.48))),
]
open_fill_light = make_area_light(
    (2.35, -3.35, 2.35 + RISE_BY_VARIANT[variant]), 165.0, 1.8,
    (1.0, 0.97, 0.92), target=conv((0.08, 1.08 + RISE_BY_VARIANT[variant], 1.38)),
)
night_headlights = []
for _sx in (-0.683, 0.683):
    bpy.ops.object.light_add(type='SPOT', location=(_sx, -2.22, 1.03 + RISE_BY_VARIANT[variant]))
    _sp = bpy.context.object
    _sp.data.energy = 3600.0
    _sp.data.spot_size = radians(38.0)
    _sp.data.spot_blend = 0.35
    _sp.data.color = (0.94, 0.97, 1.0)
    aim(_sp, (_sx * 0.95, -6.2, 0.0))
    _sp.hide_render = True
    night_headlights.append(_sp)
bpy.ops.object.light_add(type='POINT', location=conv((0.0, 1.56 + RISE_BY_VARIANT[variant], 0.26)))
_night_cab = bpy.context.object
_night_cab.data.energy = 95.0
_night_cab.data.shadow_soft_size = 0.18
_night_cab.data.color = (1.0, 0.68, 0.32)
_night_cab.hide_render = True
night_headlights.append(_night_cab)
for _l in (*cabin_lights, open_fill_light):
    _l.hide_render = True

bpy.ops.object.camera_add()
cam = bpy.context.object
scene.camera = cam
cam.data.lens = 56

length = 1.18 if variant in ('six', 'crane', 'tipper') else 0.0
rise = RISE_BY_VARIANT[variant]
views = [('front', (5.95, -8.4, 3.17)), ('rear', (-6.8, 7.9, 3.35))]
if variant == 'g350d':
    views += [
        ('grille', (0.0, -4.72, 1.02)),
        ('low', (1.45, -4.37, 0.429)),
        ('lamps', (0.0, 6.28, 1.18)),
        ('cabin', tuple(float(v) for v in conv((0.434, 1.656 + rise, 0.14)))),
        ('open', (6.50, -7.75, 4.05)),
        ('night', (5.95, -8.4, 3.10)),
    ]
else:
    views.append(('side', (12.4, -0.45, 2.56) if variant == 'trailer' else (10.7, 0.1, 2.56)))
    if variant == 'crane':
        views.append(('work', (8.40, 6.40, 3.60)))
    elif variant == 'tipper':
        views.append(('work', (-8.10, 8.60, 2.55)))
    elif variant == 'plow':
        views.append(('work', (6.90, -9.20, 2.05)))
    elif variant == 'trailer':
        views.append(('work', (-7.40, 7.80, 2.15)))


def set_day_night(night: bool):
    if night:
        world_bg.inputs[0].default_value = NIGHT_WORLD_COL
        world_bg.inputs[1].default_value = NIGHT_WORLD_STR
        for lobj, power in studio_lights:
            lobj.data.energy = power * 0.08
        for sp in night_headlights:
            sp.hide_render = False
        for mat, rgb01 in lamp_mats:
            set_emission(mat, rgb01, 8.5)
        for mat, rgb01 in beacon_mats:
            set_emission(mat, rgb01, 8.5)
        for mat, rgb01 in dial_mats:
            set_emission(mat, rgb01, 4.5)
    else:
        world_bg.inputs[0].default_value = DAY_WORLD_COL
        world_bg.inputs[1].default_value = DAY_WORLD_STR
        for lobj, power in studio_lights:
            lobj.data.energy = power
        for sp in night_headlights:
            sp.hide_render = True
        for mat, rgb01 in lamp_mats:
            set_emission(mat, rgb01, 1.8)
        for mat, rgb01 in beacon_mats:
            set_emission(mat, rgb01, 2.0)
        for mat, rgb01 in dial_mats:
            set_emission(mat, rgb01, 0.0)


for name, pos in views:
    if globals().get('only_views') is not None and name not in globals()['only_views']:
        continue
    pose_snap = None
    cam.data.lens = 56
    cam.location = pos
    set_day_night(night=(name == 'night'))
    for lobj in cabin_lights:
        lobj.hide_render = name not in ('cabin', 'night')
        lobj.data.energy = (22.0 if lobj == cabin_lights[0] else 14.0) * (0.65 if name == 'night' else 1.0)
    open_fill_light.hide_render = (name != 'open')

    if name in ('grille', 'low'):
        cam.data.lens = 48
        aim(cam, (0.0, -2.205, 0.91 + rise))
    elif name == 'lamps':
        cam.data.lens = 59
        aim(cam, (0.0, 2.3, 1.16))
    elif name == 'cabin':
        # Demonstration pose: 36 km/h, 1800 rpm, hitched, all panels closed.
        pose = {'cab_needle_speed': 270 * 36 / 140, 'cab_needle_rev': 108, 'cab_dial_tow': 180}
        for place, indices in (('tens', '12347'), ('ones', '134567')):
            for index in indices:
                pose[f'cab_dial_{place}{index}'] = 180
        pose_snap = _snapshot_objects(part_map[n] for n in pose)
        for part, angle in pose.items():
            _rotate_about_axis(part_map, part, angle)
        bpy.context.view_layer.update()
        cam.data.lens = 24
        cam.location = conv((0.434, 1.656 + rise, 0.14))
        aim(cam, conv((0.26, 1.35 + rise, 0.62)))
        for mat, rgb01 in dial_mats:
            set_emission(mat, rgb01, 0.45)
    elif name == 'open':
        pose_snap = _snapshot_objects(
            part_map.get(n) for n in ('hood', 'door_fl', 'door_rear')
        )
        _rotate_about_axis(part_map, 'hood', 46.0)
        _rotate_about_axis(part_map, 'door_fl', 58.0)
        _rotate_about_axis(part_map, 'door_rear', 68.0)
        bpy.context.view_layer.update()
        cam.data.lens = 50
        ctr = Vector((0.05, -0.05, 1.06 + rise * 0.66))
        cam.location = ctr + (Vector(pos) - Vector((0.0, 0.08, 1.074)))
        aim(cam, ctr)
    elif name == 'work':
        if variant == 'crane':
            pose_snap = _pose_crane_work(part_map, rise)
            cam.data.lens = 42
            ctr = Vector((0.15, 0.72 + length * 0.5, 1.92 + rise * 0.66))
        elif variant == 'tipper':
            pose_snap = _pose_tipper_work(part_map, rise)
            cam.data.lens = 40
            ctr = Vector((0.0, 0.55 + length * 0.5, 1.85 + rise * 0.66))
        elif variant == 'plow':
            pose_snap = _pose_plow_work(part_map, rise)
            cam.data.lens = 46
            ctr = Vector((0.0, -0.55, 1.06 + rise * 0.66))
        else:
            pose_snap = _pose_trailer_work(part_map)
            cam.data.lens = 43
            ctr = Vector((0.0, 0.35, 0.85))
        cam.location = ctr + Vector(pos)
        aim(cam, ctr)
    else:
        ctr = Vector((0.0, (-0.38 if variant == 'plow' else -0.25 if variant == 'trailer' else 0.08) + length / 2.0, 1.074 + rise * 0.66))
        scale_dist = 1.0 + length * 0.157 + (0.045 if variant == 'tracks' else 0.11 if variant == 'plow' else 0.06 if variant == 'trailer' else 0.0)
        cam.location = ctr + (Vector(pos) - Vector((0.0, 0.08, 1.074))) * scale_dist
        aim(cam, ctr)

    scene.render.filepath = str(out / (('' if variant == 'g350d' else variant + '-') + name + '.png'))
    if name == 'front' and variant == 'g350d':
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out / 'StationWagon45.blend'), compress=True)
    bpy.ops.render.render(write_still=True)

    if pose_snap is not None:
        _restore_objects(pose_snap)
        bpy.context.view_layer.update()
    if name in ('night', 'cabin'):
        set_day_night(night=False)
