"""Independent offline integration tests on the files loaded by Dirt Town."""
import copy
import math
import re
import struct
import sys
import wave
from pathlib import Path
import numpy as np

if sys.version_info >= (3, 11):
    import tomllib
else:
    from pip._vendor import tomli as tomllib

from geometry import PAINTS, fnv1a_64

MOD = Path(__file__).resolve().parents[1] / 'dq_g350d_45'
VALID_SLOTS = {0, 5, 6, 7, 10, 11}


def table(name):
    assert Path(name).name == name
    return tomllib.loads((MOD / name).read_text('utf8'))


def decode(buf, expected_slots=VALID_SLOTS, require_mirrors=True, body_paint=None):
    assert len(buf) <= 16 * 1024 * 1024, f'DIGM exceeds 16 MB limit: {len(buf)}'
    tag, ver, nparts, ndraw, nv, ni = struct.unpack_from('<4s5I', buf)
    assert (tag, ver) == (b'DIGM', 4) and 0 < nparts <= 1024 and 0 < ndraw <= 2048
    po = 24 + 64 * nparts
    vo = po + 20 * ndraw
    io = vo + 28 * nv
    tail = io + 4 * ni
    ncolors = struct.unpack_from('<I', buf, tail)[0]
    assert 1 <= ncolors <= 32
    assert tail + 4 + 32 * ncolors + 4 * ndraw == len(buf)

    def name(raw):
        assert 0 in raw
        return raw.split(b'\0')[0].decode('ascii')

    colors = [name(buf[tail + 4 + 32 * j:tail + 36 + 32 * j]) for j in range(ncolors)]
    paint = struct.unpack_from(f'<{ndraw}i', buf, tail + 4 + 32 * ncolors)
    pos = {}
    nodes = []
    geo = {}
    slots = set()
    mirror_tris = 0
    for j in range(nparts):
        label, parent, *xf = struct.unpack_from('<32si7f', buf, 24 + 64 * j)
        label = name(label)
        assert label and label not in pos and -1 <= parent < j
        assert xf[3:] == [0, 0, 0, 1] and np.max(np.abs(xf[:3])) < 20
        pos[label] = np.array(xf[:3]) + (pos[nodes[parent]] if parent >= 0 else 0)
        nodes.append(label)
    raw = np.frombuffer(buf, '<f4', nv * 7, vo).reshape(nv, 7)
    assert np.all(np.isfinite(raw[:, :6])) and np.abs(raw[:, :3]).max() < 20
    assert np.allclose(np.linalg.norm(raw[:, 3:6], axis=1), 1, atol=1e-5)
    draws = [struct.unpack_from('<5I', buf, po + 20 * i) for i in range(ndraw)]
    used = 0
    for j, (node, slot, first, count, base) in enumerate(draws):
        label = nodes[node]
        slots.add(slot)
        assert slot in VALID_SLOTS, f'Invalid DIGM slot {slot} on {label}'
        assert first == used and count > 0 and count % 3 == 0
        used += count
        if slot == 11:
            mirror_tris += count // 3
        stop = draws[j + 1][4] if j + 1 < ndraw else nv
        assert 0 <= base < stop <= nv
        assert (slot == 0 and 0 <= paint[j] < ncolors) or (slot != 0 and paint[j] == -1)
        idx = np.frombuffer(buf, '<u4', count, io + 4 * first).reshape(-1, 3)
        assert idx.max() < stop - base
        v = raw[base:stop, :6]
        tri = v[idx]
        a, b, c = tri[:, :, :3].transpose(1, 0, 2)
        cross = np.cross(b - a, c - a)
        assert (np.sum(cross * tri[:, :, 3:].mean(1), axis=1) > 0).all(), (label, 'bad winding')
        if body_paint is not None and label == 'body' and slot == 0:
            body_paint.append(tri[:, :, :3] + pos[label])
        geo.setdefault(label, []).append(v[:, :3] + pos[label])
    assert used == ni and slots == expected_slots, f'Expected slots {expected_slots}, got {slots}'
    if require_mirrors:
        assert 0 < mirror_tris <= 4096, f'Bad mirror triangle count: {mirror_tris}'
    else:
        assert mirror_tris == 0
    print(f'PASS DIGM v4: {nparts} nodes, {ndraw} draws, {nv} vertices, {ni // 3} valid triangles, {mirror_tris} mirror tris')
    return pos, {key: np.concatenate(val) for key, val in geo.items()}, colors


def check_wav(path: Path):
    assert path.is_file(), f'Missing WAV: {path}'
    with wave.open(str(path), 'rb') as wf:
        assert wf.getcomptype() == 'NONE', f'Non-PCM WAV: {path}'
        assert wf.getnchannels() == 1, f'WAV must be mono: {path}'
        assert wf.getsampwidth() == 2, f'WAV must be 16-bit PCM: {path}'
        rate = wf.getframerate()
        assert 8000 <= rate <= 96000, f'WAV rate out of range: {rate}'
        frames = wf.getnframes()
        dur = frames / rate
        assert dur >= 0.05, f'WAV too short: {dur:.4f}s'
        samples = np.frombuffer(wf.readframes(frames), dtype='<i2')
        assert int(np.max(np.abs(samples))) > 500, f'WAV nearly silent: {path}'
    print(f'PASS WAV {path.name}: {rate} Hz mono 16-bit PCM, {dur:.2f} s, {path.stat().st_size} bytes')


def check_walk(walk_name: str, mesh_bytes: bytes, spec):
    w = table(walk_name)
    assert w['mesh_hash'] == f'{fnv1a_64(mesh_bytes):016x}'
    hulls = w['hull']
    assert len(hulls) >= 6
    for h in hulls:
        assert h['body'] == 0 and h['part'] == 'body'
        pts = np.asarray(h['points'], dtype=float).reshape(-1, 3)
        assert len(pts) == 8
        spans = pts.max(axis=0) - pts.min(axis=0)
        assert np.all(spans >= 0.05 - 1e-6), f'Thin walk hull in {walk_name}: {spans}'
    print(f'PASS {walk_name}: {len(hulls)} hulls, hash {w["mesh_hash"]}')


def check_coarse(coarse_name: str, mesh_bytes: bytes):
    cbuf = (MOD / coarse_name).read_bytes()
    tag, ver, mhash, nlevels, nprims, total_idx, t0, t1 = struct.unpack_from('<4sIQIIIff', cbuf, 0)
    _, _, nparts, ndraw, nv, _ = struct.unpack_from('<4s5I', mesh_bytes, 0)
    assert (tag, ver) == (b'DIGC', 1)
    assert mhash == fnv1a_64(mesh_bytes)
    assert nlevels == 2 and nprims == ndraw
    assert math.isclose(t0, 0.01, rel_tol=1e-5) and math.isclose(t1, 0.05, rel_tol=1e-5)
    runs_off = 36
    idx_off = runs_off + 8 * nlevels * nprims
    assert idx_off + 4 * total_idx == len(cbuf)
    po = 24 + 64 * nparts
    draws = [struct.unpack_from('<5I', mesh_bytes, po + 20 * i) for i in range(ndraw)]
    max_locals = [(draws[j + 1][4] if j + 1 < ndraw else nv) - draws[j][4] for j in range(ndraw)]
    cursor = 0
    for lvl in range(nlevels):
        for j in range(nprims):
            first, count = struct.unpack_from('<II', cbuf, runs_off + 8 * (lvl * nprims + j))
            assert first == cursor and count > 0 and count % 3 == 0
            idx = np.frombuffer(cbuf, '<u4', count, idx_off + 4 * first)
            assert int(idx.max()) < max_locals[j]
            node, _, start, full_count, _ = draws[j]
            name = struct.unpack_from('<32s', mesh_bytes, 24 + node * 64)[0].rstrip(b'\0')
            if name.startswith(b'cab_dial_'):
                full = np.frombuffer(mesh_bytes, '<u4', full_count, po + 20 * ndraw + 28 * nv + 4 * start)
                assert np.array_equal(idx, full), (coarse_name, lvl, name, 'lost display strokes')
            cursor += count
    assert cursor == total_idx
    print(f'PASS {coarse_name}: DIGC v1, {nlevels} levels, {nprims} prims, {total_idx // 3} total LOD tris')


def approach(car, compression=0.0):
    """Max slope of a plane tangent to the front tyre before a hull corner hits it."""
    r = car['wheels']['radius']
    front = car['axle'][0]['z']
    corners = []
    for box in car['body'][0]['shape']:
        _, h, l = box['box']
        _, y, z = box['at']
        angle = math.radians(box.get('rot_deg', [0])[0])
        for dh in (-h, h):
            for dl in (-l, l):
                u = z + math.sin(angle) * dh + math.cos(angle) * dl - front
                v = y + math.cos(angle) * dh - math.sin(angle) * dl - compression
                if u > 0:
                    corners.append((u, v))

    def clear(a):
        return min((v - r) * math.cos(a) - u * math.sin(a) + r for u, v in corners) > 0

    low, high = 0.0, math.pi / 2
    for _ in range(50):
        mid = (low + high) * 0.5
        if clear(mid):
            low = mid
        else:
            high = mid
    return math.degrees(low)


def check_bindings(spec, car):
    """Validate the exported tables without rebuilding or writing any assets."""
    from fleet import rig_rows, text_table, vehicle
    from taillights import lamp_points

    axes = set()
    bodies = {b['name'] for b in car['body']}
    for joint in car.get('joint', []):
        assert {joint['parent'], joint['child']} <= bodies, (spec.id, joint['name'])
        if joint['kind'] == 'gimbal':
            axes.update(joint['name'] + '.' + a['name'] for a in joint['axes'])
        else:
            axes.add(joint['name'])
    rams = car.get('ram', [])
    assert len({r['name'] for r in rams}) == len(rams), (spec.id, 'duplicate ram')
    assert len(axes) == len(rams) and {r['joint'] for r in rams} == axes, (spec.id, 'ram targets')
    demands = {r['name']: r['ask'] for r in rams if 'ask' in r}
    expected = {}
    if spec.plow:
        expected = {f'blade_{a}_ram': f'blade_{a}.value' for a in ('lift', 'angle', 'tilt')}
    elif spec.tipper:
        expected = {'tip_ram': 'tip.value'}
    elif spec.trailer:
        expected = {'jack_ram': 'leg.value'}
    assert demands == expected, (spec.id, 'native demands', demands)
    assert set(demands.values()) <= {c['name'] + '.value' for c in car['control'] if c['kind'] == 'axis'}, spec.id
    assert car == tomllib.loads(text_table(vehicle(spec, lamp_points()))), (spec.id, 'stale vehicle table')
    assert table(spec.rig) == tomllib.loads(text_table(rig_rows(spec))), (spec.id, 'stale rig')


def check():
    import audio_synth
    from fleet import FLEET, TEMPLATE, manifest, payload

    pack = table('mod.toml')
    assert pack == manifest() and pack['format'] == 2
    assert {p.name for p in MOD.iterdir()} == set(payload())
    assert len(pack['item']) == len({item['id'] for item in pack['item']}) == 8
    assert [i['id'] for i in pack['item']] == [
        'dq_station_wagon45',
        'dq_g350d_lift',
        'dq_g350d_tracks',
        'dq_g350d_6x6',
        'dq_g350d_crane',
        'dq_g350d_tipper',
        'dq_g350d_plow',
        'dq_g350d_trailer',
    ]
    assert pack['id'] == 'dq_g350d_sw45'
    assert not (MOD / 'g350d_park.wav').exists(), 'Removed parking brake WAV must not be shipped'
    for wav_name in audio_synth.AUDIO_FILES:
        check_wav(MOD / wav_name)

    old = tomllib.loads(TEMPLATE.read_text('utf8'))
    baseline = approach(old)
    assert 28.5 < baseline < 28.7

    for item, spec in zip(pack['item'], FLEET):
        print('Checking', item['id'])
        for key in (pack['id'], item['id']):
            assert re.fullmatch('[a-z][a-z0-9_]+', key) and not re.search('_[0-9]+$', key)
        car = table(item['file'])
        check_bindings(spec, car)
        # Live Dirt Town 0.2.0 validator invariants (all vehicles & trailers)
        has_wheel_drive = bool(car.get('wheel_drive'))
        for ram in car.get('ram', []):
            if 'revs' in ram:
                assert has_wheel_drive, f"ram '{ram['name']}' has revs without [[wheel_drive]] on {spec.id}"
        for body in car.get('body', []):
            if 'cut' in body:
                for forbidden in ('damping', 'friction', 'solver', 'sleep'):
                    assert forbidden not in body, f"cutting body '{body['name']}' cannot state {forbidden} on {spec.id}"
            else:
                g_flags = {sh.get('ground', True) for sh in body.get('shape', [])}
                assert len(g_flags) <= 1, f"non-cutting body '{body['name']}' shapes disagree on ground on {spec.id}"
        if 'tow_eye' in car and car.get('axle'):
            mean_z = sum(a['z'] for a in car['axle']) / len(car['axle'])
            assert abs(mean_z) < 0.001, f"towed machine '{spec.id}' tyres mean z={mean_z:.4f} must be 0 within 1 mm"
        if spec.trailer:
            verify_trailer(car, spec)
            continue
        verify_vehicle(car, spec)

        # Shared engine / voice / driver contracts (modulo lift-shifted snorkel flood height)
        expected_engine = copy.deepcopy(old['engine'])
        expected_engine[0]['flood']['at'][1] = round(expected_engine[0]['flood']['at'][1] + spec.lift, 6)
        assert car['engine'] == expected_engine
        for component in ('engine_voice', 'drive_voice', 'horn', 'driver', 'wipers', 'key_fob', 'tell_tale', 'rings'):
            assert car[component] == old[component], f'{spec.id}: mismatch in {component}'
        assert car['control'][-1] == dict(name='close_panels', label='Close all panels', kind='press', key='Home')
        driver_panel, = [p for p in car['panel'] if p['name'] == 'panel_door_l']
        assert driver_panel['controls'] == ['door_l_open', 'close_panels']
        if not (spec.crane or spec.tipper or spec.plow):
            assert car['control'][:-1] == old['control']

        angle = approach(car)
        compressed = approach(car, 0.075)
        assert angle > baseline + 10 and compressed > approach(old, 0.075) + 10
        w = car['wheels']
        d = car['road_drive'][0]
        old_drive = old['road_drive'][0]

        def crawl(tire, drive):
            return drive['engine_torque'] * drive['differential_ratio'] * drive['gear_ratios'][0] / tire['radius']

        assert crawl(w, d) > crawl(old['wheels'], old_drive) * 1.15
        print(f'PASS geometric approach {baseline:.1f} -> {angle:.1f} deg, with 75 mm compression: {compressed:.1f} deg')


def check_rear_mounts(spec, car, paint, main):
    """Probe the actual fixed sheet metal, not just proximity to lens flutes."""
    # Rays from behind along +Z. The nearest paint face must intersect the
    # gasket within its depth: an air gap AND a buried lens are both failures.
    faces = np.concatenate(paint) - [0, spec.lift, -spec.extension]
    faces = faces[faces[:, :, 2].min(axis=1) < -2.24]
    a, b, c = faces.transpose(1, 0, 2)
    u, v = b - a, c - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    det[abs(det) < 1e-10] = np.inf
    lamps = [l for l in car['lamp'] if l.get('kind') == 'tail']
    assert len(lamps) == 2
    body = main - [0, spec.lift, -spec.extension]
    for s in (-1, 1):
        # Independent measurements in the rear assembly frame (metres).
        upper = (0.660, 0.640, 2.345) if spec.trailer else (0.704, 0.840, 2.270)
        lower = (0.320, 0.640, 2.345) if spec.trailer else (0.585, 0.621, 2.359)
        for (x, y, seal), width, height, depth in [(upper, .114, .037, .016), (lower, .045, .022, .0065)]:
            for dx, dy in ((0, 0), (-width, height), (width, -height), (-width, -height), (width, height)):
                px, py = s * (x + dx) - a[:, 0], y + dy - a[:, 1]
                i = (px * v[:, 1] - py * v[:, 0]) / det
                j = (py * u[:, 0] - px * u[:, 1]) / det
                hits = (i >= -1e-6) & (j >= -1e-6) & (i + j <= 1.000001) & np.isfinite(det)
                z = (a[:, 2] + i * u[:, 2] + j * v[:, 2])[hits]
                assert len(z) and .001 < -z.min() - seal < depth, (spec.id, x, y, s, 'unseated or buried lens')
            # The rear seal itself must be in this pocket, including the passive red fog lamp.
            gasket = body[(abs(body[:, 2] + seal) < 1e-5) & (abs(body[:, 0] - s*x) < width + .04)
                          & (abs(body[:, 1] - y) < height + .03)]
            assert len(gasket) >= 16 and np.ptp(gasket[:, 0]) > width * 2, (spec.id, 'missing gasket')
        lamp, = [l for l in lamps if s * l['at'][0] > 0]
        assert lamp['part'] == 'body' and lamp['aim'][2] == -1
        delta = main - lamp['at']
        near = (abs(delta[:, 0]) < .018) & (abs(delta[:, 1]) < .023)
        assert np.count_nonzero(near & (delta[:, 2] > .001) & (delta[:, 2] < .006)) >= 20
    print('PASS four rear seals backed by fixed panels, both tail emitters on lenses')


def check_display(parts, geo, seat, hub, axis, angles):
    """Check the exported OFF and ON poses, not the modeller's source arrays."""
    origin = parts['cab_dial_field']
    back = np.array([0, -math.sin(math.radians(28)), math.cos(math.radians(28))])
    up = np.cross(back, [1, 0, 0])
    suffixes = ['hundred', 'reverse', 'tow', 'ajar_hood', 'ajar_left', 'ajar_right', 'ajar_rear']
    suffixes += [f'{place}{i}' for place in ('tens', 'ones') for i in range(1, 8)]
    active = []
    for suffix in suffixes:
        name = 'cab_dial_' + suffix
        pivot, rest = parts[name], geo[name]
        assert np.allclose(parts[name + '_axis'] - pivot, [.05, 0, 0], atol=1e-6), name
        assert np.allclose((rest - origin) @ back, .00115, atol=1e-6), name
        lit = (rest - pivot) * [1, -1, -1] + pivot
        assert np.allclose((lit - origin) @ back, -.00115, atol=1e-6), name
        assert abs((lit - origin) @ up).max() < .029 and abs(lit[:, 0] - origin[0]).max() < .098
        active.append(lit)
    # Check the whole rim, not just hand targets. Compare projected vertical
    # slopes against the lowest lit pixel and the top of the closed hood.
    lights = np.concatenate(active)
    delta = geo['steering'] - hub
    a = angles[:, None, :]
    sweep = hub + delta * np.cos(a) + np.cross(axis, delta) * np.sin(a) + np.outer(delta @ axis, axis) * (1 - np.cos(a))
    wheel = sweep.reshape(-1, 3)
    hood = geo['hood'][geo['hood'][:, 2] > 1.95]
    travel = seat['spring']['travel']
    gap = math.inf
    for dy in (-travel, 0, travel):
        for dz in (-travel, 0, travel):
            _, y, z = np.array(seat['eye']) + [0, dy, dz]
            def down(vertices):
                return (y - vertices[:, 1]) / (vertices[:, 2] - z)
            low, high = down(lights).max(), down(lights).min()
            gap = min(gap, math.degrees(math.atan(down(wheel).min()) - math.atan(low)))
            assert high > down(hood).min(), 'display above the bonnet silhouette'
    assert gap > 2, f'Instrument display too close to steering rim: {gap:.2f} deg'
    print(f'PASS 21 display elements; projected rim clearance >= {gap:.2f} deg (121 angles, 9 eye offsets)')


def check_steering(spec, car, parts, geo):
    """Geometry guard for Drive_Truck. Not a simulation of the game's arm IK."""
    driver, = car['driver']
    seat, = car['seat']
    eye = np.array(seat['eye'])
    root = parts[driver['on']]
    hub = parts['steering']
    assert driver['clip'] == 'Drive_Truck'
    assert np.allclose(eye - root, [0, .930, .084], atol=1e-5)
    assert np.allclose(hub - root, [0, .518, .326], atol=1e-5)
    cushion = geo['driver_seat'] - root
    mid = cushion[(abs(cushion[:, 0]) < .16) & (cushion[:, 2] > .05)]
    assert .165 < mid[:, 1].max() < .175, 'seat upholstery moved with pose root'
    rim = driver['rim']
    lock = car['road_drive'][0]['steer_max_deg']
    assert lock == spec.steer and 40 <= lock * rim['wheel_ratio'] <= 55
    lift = max(rim['hand_lift_over'], rim['hand_lift_under'])
    assert 0 <= lift <= .020
    # Sweep both exported hand targets, allowing a 90 mm hand envelope, the
    # entire regrip lift and the seat spring at its lower travel limit.
    axis = parts['steering_axis'] - hub
    axis /= np.linalg.norm(axis)
    angles = np.deg2rad(np.linspace(-lock, lock, 121) * rim['wheel_ratio'])[:, None]
    check_display(parts, geo, seat, hub, axis, angles)
    for side, ref in zip((1, -1), driver['hands']):
        assert ref['part'] == 'steering'
        grip = parts['steering_' + ref['mark']] - hub
        assert np.allclose(grip, [side * .175, 0, 0]) and abs(axis @ grip) < 1e-6
        path = hub + grip * np.cos(angles) + np.cross(axis, grip) * np.sin(angles)
        assert np.min(side * (path[:, 0] - eye[0])) > .100, 'crossed steering grip'
        top = path[:, 1] + .090 + lift + seat['spring']['travel']
        assert np.min(eye[1] - top) > .145, 'grip too high in front view'
    print(f'PASS Drive_Truck: 121 steering positions, visual lock ±{lock * rim["wheel_ratio"]:.1f}°, road lock ±{lock}°')


def verify_trailer(car, spec):
    model = car['model']
    rig = table(model['rig'])
    assert car['scripts'] == {'step': 'trailer_step.luau'}
    assert (MOD / 'trailer_step.luau').is_file()
    assert model['file'] == spec.file + '.mesh' and model['rig'] == spec.rig
    assert model['walk'] == spec.file + '.walk.toml' and model['coarse'] == spec.file + '.coarse'
    assert model['walk_bodies'] == ['frame'] and model['axes'] == ['left', 'up', 'forward']
    assert 'seat' not in car and 'engine' not in car and 'road_drive' not in car

    mesh_bytes = (MOD / model['file']).read_bytes()
    paint = []
    parts, geo, paints = decode(mesh_bytes, expected_slots={0, 6, 7, 10}, require_mirrors=False, body_paint=paint)
    check_rear_mounts(spec, car, paint, geo['body'])
    assert paints == list(PAINTS) == list(model['paint'])
    check_walk(model['walk'], mesh_bytes, spec)
    check_coarse(model['coarse'], mesh_bytes)

    eye = car['tow_eye']
    assert eye['like'] == 'trailer' and eye['jack'] == 'jack'
    assert np.allclose(eye['eye'], [0.0, 0.595, 3.55])
    assert car['deck'] == {'body': 'frame'}

    bodies = {b['name']: b for b in car['body']}
    assert set(bodies) == {'frame', 'jack_leg', 'ramps'}
    assert 'mass' not in bodies['jack_leg']
    joints = {j['name']: j for j in car['joint']}
    assert joints['jack']['posed'] is True and joints['jack']['kind'] == 'slider'
    assert joints['ramps']['kind'] == 'hinge' and joints['ramps']['min_deg'] <= -115.0 and joints['ramps']['max_deg'] == 0.0
    rams = {r['name']: r for r in car['ram']}
    assert rams['ramps_ram']['pump'] == 'outlets' and rams['jack_ram']['pump'] == 'hand'

    state_slots = len(car['joint']) + len(car.get('value', [])) + 2 * len(car.get('bogie', []))
    assert state_slots <= 32

    assert len(rig['road_wheel']) == 4 and len(rig['rigid_axle']) == 2
    assert len(rig['beam']) == 2 and len(rig['pinned_ram']) == 2
    for row in rig['rigid_axle']:
        assert row['part'] in geo
    for row in rig['beam']:
        assert row['part'] in geo
    for row in rig['pinned_ram']:
        assert row['barrel'] in geo and row['rod'] in geo

    # 6 swinging side tie-down shackles with _face pointing INTO the side rails
    assert len(car['recovery']) == 6
    for rec in car['recovery']:
        rname = rec['ring']
        assert rname in geo
        for suf in ('_tip', '_hinge', '_face'):
            assert rname + suf in parts
        face_dx = parts[rname + '_face'][0] - parts[rname][0]
        if rec['side'] == 'left':
            assert face_dx < -0.05
        else:
            assert face_dx > 0.05
    print(f'PASS trailer tow_eye 0.595 m, outlets ramps, auto-jack, 6 rings and {state_slots}/32 state slots')


def verify_vehicle(car, spec):
    model = car['model']
    rig = table(model['rig'])
    expected_step = 'crane_step.luau' if spec.crane else 'plow_step.luau' if spec.plow else 'doors_step.luau'
    expected_scripts = {
        'step': expected_step,
        'render': 'snowcat.luau' if spec.pods else 'engine_load.luau',
        'cab': 'cab.luau',
    }
    assert car['scripts'] == expected_scripts
    for script_file in expected_scripts.values():
        assert (MOD / script_file).is_file()
    assert model['file'] == spec.file + '.mesh' and model['rig'] == spec.rig
    assert model['walk'] == spec.file + '.walk.toml' and model['coarse'] == spec.file + '.coarse'
    assert model['walk_bodies'] == ['frame']

    if spec.pods:
        from crawler import render_script
        assert (MOD / 'snowcat.luau').read_text('utf8') == render_script(
            spec.centers, (MOD / 'engine_load.luau').read_text('utf8')
        )
        assert model['frames'] == [{'body': 'frame'}]
        assert rig['rigid_axle'] == [
            dict(part='carrier_f', wheels=[0, 1], frame=0),
            dict(part='carrier_r', wheels=[2, 3], frame=0),
        ]

    voice, = car['engine_voice']
    transmission, = car['drive_voice']
    horn, = car['horn']
    assert horn['file'] == 'g350d_horn.wav'
    assert 'park_brake' not in transmission and 'park_brake_gain' not in transmission
    assert voice['engine'] == car['engine'][0]['name'] and voice['name'] == 'six'
    assert voice['cylinders'] == 6 and voice['firing_order'] == [1, 5, 3, 6, 2, 4]
    assert len(voice['runners_m']) == 6 and len(voice['block_modes_hz']) == 5
    assert voice['gain'] == 0.8 and voice['load_lift'] == 0.4 and 0 < voice['intake'] < 0.5
    assert all(0 < voice[key] < 1 for key in ('fan', 'cab_fan', 'knock', 'valves', 'turbo'))
    assert 0 < transmission['driveline_whine'] < transmission['driveline_hiss'] < 0.03
    assert 'samples' not in voice and 'start' not in voice
    print(f"PASS native diesel mix: {20 * math.log10(voice['gain']):.2f} dB gain, horn WAV (no park brake sound)")

    mesh_bytes = (MOD / model['file']).read_bytes()
    paint = []
    parts, geo, paints = decode(mesh_bytes, body_paint=paint)
    check_rear_mounts(spec, car, paint, geo['body'])
    assert model['axes'] == ['left', 'up', 'forward']
    assert paints == list(PAINTS) == list(model['paint'])
    check_walk(model['walk'], mesh_bytes, spec)
    check_coarse(model['coarse'], mesh_bytes)

    frame = car['body'][0]
    main = geo[frame['part']]
    assert frame['name'] == 'frame'
    cab_only = spec.crane or spec.tipper
    if spec.crane:
        assert len(car['body']) == 11 and len(car['joint']) == 10 and len(car['ram']) == 10
        assert car['deck'] == {'body': 'frame'}
        assert len(rig['pinned_ram']) == 1
        assert len(rig['cylinder']) == 1 and math.isclose(rig['cylinder'][0]['barrel_length_m'], 0.04, abs_tol=1e-6)
        assert len(car['hose']) == 4 and sum(h['length'] for h in car['hose']) < 64.0
        assert len(car['pump_voice']) == 1 and len(car['ram_voice']) == 1 and len(car['jolt_voice']) == 1
    elif spec.tipper:
        assert len(car['body']) == 2 and len(car['joint']) == 1 and len(car['ram']) == 1
        assert car['container'][0]['sells'] is True and car['container'][0]['tip'] == 'tip'
        assert car['tailgate'][0]['part'] == 'tailgate' and 'tailgate' in geo
        assert len(rig['telescope']) == 1 and len(rig['telescope'][0]['parts']) == 4
        assert len(rig['posed']) == 1 and rig['posed'][0]['part'] == 'tailgate'
        assert len(car['hose']) == 2 and sum(h['length'] for h in car['hose']) < 64.0
        assert len(car['bed_voice']) == 1 and len(car['pump_voice']) == 1 and len(car['jolt_voice']) == 1
        assert 'ram_voice' not in car
        for shared_k in ('klonk_pitch', 'bang_from', 'bang_hard'):
            assert car['bed_voice'][0][shared_k] == car['jolt_voice'][0][shared_k]
    elif spec.plow:
        assert len(car['body']) == 3 and len(car['joint']) == 2 and len(car['ram']) == 3
        assert len(car['grade_hold']) == 1 and len(car['screen']) == 1 and len(car['light_bar']) == 2
        assert 'cab_grade' in geo and 'cab_grade_rev' in geo and 'cab_grade_rev_axis' in parts
        assert len(rig['pinned_ram']) == 3
        assert len(car['hose']) == 4 and sum(h['length'] for h in car['hose']) < 64.0
        assert len(car['pump_voice']) == 1 and len(car['ram_voice']) == 1 and len(car['jolt_voice']) == 1
    else:
        assert len(car['body']) == 1
        assert len(car['jolt_voice']) == 1

    # Verify live solid axles, spinning driveshafts & tandem walking beams on all wheeled vehicles
    if not spec.pods:
        assert len(rig['rigid_axle']) == len(spec.axles)
        for row in rig['rigid_axle']:
            assert row['part'] in geo
        expected_shafts = 3 if spec.extension else 2
        assert len(rig['driveshaft']) == expected_shafts
        for row in rig['driveshaft']:
            assert row['tube'] in geo and row['slip'] in geo
            for st in row.get('stubs', []):
                assert st in geo
        if spec.extension:
            assert len(rig['beam']) == 2
            for row in rig['beam']:
                assert row['part'] in geo
        else:
            assert 'beam' not in rig

    # Verify all [[hose]] part names exist in DIGM
    for h in car.get('hose', []):
        assert h['from'] in parts and h['to'] in parts

    # State slot cap check (Dirt Town hard limit: <= 32 slots).
    joints = car.get('joint', [])
    joint_axes = sum(len(j['axes']) if j['kind'] == 'gimbal' else 1 for j in joints)
    values = car.get('value', [])
    bogies = car.get('bogie', [])
    state_slots = joint_axes + len(values) + len(car['road_drive']) + 2 * len(bogies)
    assert state_slots <= 32, f'State slot overflow ({state_slots} > 32) on {spec.id}'

    driver, = car['driver']
    seat, = car['seat']
    assert driver['seat'] == seat['name'] and driver['on'] == seat['part']
    assert len(car['passenger_seat']) == (1 if cab_only else 3)
    assert seat['part'] in parts and seat['body'] == frame['name']
    for ref in driver['hands'] + driver['feet']:
        assert ref['part'] in geo and ref['part'] + '_' + ref['mark'] in parts
    shift = driver['hands'][1]['shift']
    assert shift['part'] == 'cab_shifter' and shift['part'] in geo
    for suffix in ('_axis', '_axis2', '_grip', '_grip_back', '_grip_up'):
        assert shift['part'] + suffix in parts
    assert all(any(g.startswith(pref) for g in geo) for pref in model['inside'])
    assert all(any(g.startswith(pref) for g in geo) for pref in model['lit'])
    # Opening panels + wipers + key fobs + telltales + tow rings must exist and not collide with inside prefixes.
    rear_panel_part = 'tool_box' if cab_only else 'door_rear'
    for panel_part in ('hood', 'door_fl', 'door_fr', rear_panel_part):
        assert panel_part in geo and panel_part + '_axis' in parts
        assert not any(panel_part.startswith(pref) for pref in model['inside'])
    for wname in ('wiper_l', 'wiper_r'):
        assert wname in geo and wname + '_axis' in parts
    for kf in car['key_fob']:
        assert kf['part'] in geo and kf['part'] + '_tip' in parts
    for tt in car['tell_tale']:
        assert tt['part'] in geo and tt['when'] in ('park_brake', 'warning_light')
    for rname in ('tow_ring_front_l', 'tow_ring_front_r', 'tow_ring_back_l', 'tow_ring_back_r'):
        assert rname in geo
        for suf in ('_tip', '_hinge', '_face'):
            assert rname + suf in parts
        # _face must point INTO the bumper (-Z on front, +Z on rear) per Dirt Town [rings].
        face_dz = parts[rname + '_face'][2] - parts[rname][2]
        if 'front' in rname:
            assert face_dz < -0.05, f'{rname}_face must point -Z into front bumper, got dz={face_dz}'
        else:
            assert face_dz > 0.05, f'{rname}_face must point +Z into rear bumper, got dz={face_dz}'
    # Top-hung pedals must hinge around -X so positive turn presses forward-down.
    assert parts['cab_pedal_brake_axis'][0] < parts['cab_pedal_brake'][0] - 0.05
    assert parts['cab_pedal_throttle_axis'][0] < parts['cab_pedal_throttle'][0] - 0.05
    print('PASS cabin, mirrors, wipers, key fobs, telltales, opening panels and tow rings')

    controls = {ctrl['name']: ctrl for ctrl in car['control']}
    assert len(controls) == len(car['control'])
    keyed_controls = [c for c in controls.values() if 'key' in c]
    assert len(keyed_controls) == len({c['key'] for c in keyed_controls}), f'Duplicate key binding on {spec.id}'
    seen_key_tokens = {}
    for c in keyed_controls:
        for tok in (t.strip().lower() for t in c['key'].split('/')):
            assert tok not in seen_key_tokens, f'Key token {tok!r} collides between {seen_key_tokens[tok]} and {c["name"]} on {spec.id}'
            seen_key_tokens[tok] = c['name']
    assert controls['range']['kind'] == 'select' and controls['range']['positions'] == [0.18, 0.38, 0.68, 1.0]

    # Verify panels: max 4 panels per machine, no control referenced twice, <= 1 axis/hold per panel.
    assert len(car['panel']) <= 4, f'Too many [[panel]] tables ({len(car["panel"])} > 4) on {spec.id}'
    seen_panel_ctrls = set()
    for p in car['panel']:
        assert 1 <= len(p['controls']) <= 8
        axes_or_holds = 0
        for cname in p['controls']:
            assert cname in controls and cname not in seen_panel_ctrls
            seen_panel_ctrls.add(cname)
            if controls[cname]['kind'] in ('axis', 'hold'):
                axes_or_holds += 1
        assert axes_or_holds <= 1

    def check_input(path, kind, key=None):
        ref, attr = path.split('.')
        assert attr == 'value' and controls[ref]['kind'] == kind
        if key is not None:
            assert controls[ref]['key'] == key

    drive, = car['road_drive']
    engine, = car['engine']
    assert drive['engine'] == engine['name'] and engine['seat'] == seat['name']
    assert drive['range_box'] is True
    assert np.allclose(engine['flood']['at'], [0.915, 2.09 + spec.lift, 0.77])
    for field, kind, key in [('throttle', 'axis', 'W / S'), ('steer', 'axis', 'A / D'),
                             ('brake', 'hold', 'Space'), ('park', 'toggle', 'P')]:
        check_input(drive[field], kind, key)
    assert len(drive['gear_ratios']) == 9 and drive['four_wheel_drive']
    assert drive['axles'] == [a['name'] for a in car['axle']]

    w = car['wheels']
    assert w['keyed'] == spec.keyed
    count = 6 if spec.extension else 4
    assert len(car['axle']) * 2 == len(rig['road_wheel']) == count
    assert [row['part'] for row in rig['road_wheel']] == list(spec.centers)
    assert abs(car['axle'][0]['z'] - car['axle'][-1]['z'] - spec.wheelbase) < 1e-6
    assert sorted(row['wheel'] for row in rig['road_wheel']) == list(range(count))
    assert len(car['axle']) - sum(len(b['axles']) - 1 for b in bogies) == 2
    if spec.extension:
        assert len(bogies) == 1 and bogies[0]['axles'] == drive['axles'][1:] == ['middle', 'rear']
        extra = spec.extension * 0.5 * math.sin(math.radians(bogies[0]['pitch_max_deg']))
        arch_ceiling = 1.055 if cab_only else 0.969
        assert car['axle'][1]['y'] - w['suspension_min'] + w['radius'] + extra + 0.01 < arch_ceiling + spec.lift
    for front_ax, back_ax in zip(car['axle'], car['axle'][1:]):
        assert front_ax['z'] - back_ax['z'] > w['radius'] * 2 + 0.12
    for box in frame['shape']:
        assert 0 < box['radius'] < min(box['box']) and box.get('ground', True)
    check_steering(spec, car, parts, geo)
    assert np.allclose(parts['driver_seat'], [0.434, 0.726 + spec.lift, 0.103])
    assert np.isclose(seat['eye'][1], 1.656 + spec.lift)
    assert np.allclose(car['exhaust']['at'], [-0.655, 0.388 + spec.lift, -2.349 - spec.extension])

    rear = [l for l in car['lamp'] if l.get('kind') in ('tail', 'backup')]
    assert [l['kind'] for l in rear] == ['tail', 'tail', 'backup']
    assert np.allclose([l['at'][0] for l in rear], [0.660, -0.660, -0.585])
    markers = [l for l in car['lamp'] if l.get('kind') == 'marker']
    assert len(markers) == 2
    for lamp in rear:
        assert lamp['aim'][2] == -1 and lamp['part'] == 'body'
        delta = main - lamp['at']
        prismatic = delta[(abs(delta[:, 0]) < 0.018) & (abs(delta[:, 1]) < 0.023) & (delta[:, 2] > 0.001) & (delta[:, 2] < 0.006)]
        assert len(prismatic) >= 20 and np.all(prismatic[:, :2].min(0) < -0.006)
        assert np.all(prismatic[:, :2].max(0) > 0.006), lamp
    print('PASS BA06 rear clusters, reversing lamp, fender markers and roof work lamps')

    for row in rig['road_wheel']:
        idx = row['wheel']
        name = row['part']
        axle = car['axle'][idx // 2]
        assert axle['body'] == frame['name']
        assert np.allclose(parts[name], [(1 if idx % 2 else -1) * axle['track'] / 2, w['radius'], axle['z']])
        if spec.pods:
            assert w['tyre_pressure'] == 70 and w['width'] == 0.415 and 'flat_length' not in w
            assert np.allclose(parts['pod_' + name], parts[name])
            visible = np.vstack([v for k, v in geo.items() if k.startswith('pod_' + name)])
            assert abs(visible[:, 1].min()) < 0.001 and visible[:, 1].max() < 0.77
            assert abs(np.ptp(visible[:, 0]) - w['width']) < 0.002
            assert np.ptp(visible[:, 2]) > 1.36
        else:
            relative = geo[name] - parts[name]
            r = np.linalg.norm(relative[:, 1:], axis=1).max()
            assert abs(r - w['radius']) < 0.003 and abs(np.ptp(relative[:, 0]) - w['width']) < 0.01
            ceiling = 1.055 if (cab_only and axle['z'] < 0) else 0.969
            assert axle['y'] - w['suspension_min'] + r < ceiling + spec.lift
        static = axle['y'] - w['suspension_max'] + 9.81 / (2 * math.pi * w['suspension_freq']) ** 2
        assert abs(static - w['radius']) < 0.01
    print(f'PASS {spec.wheelbase:.3f} m wheelbase, {count} driven hubs, suspension and {state_slots}/32 state slots')

    pin, = car['hitch']
    assert 'forward_station' in pin['takes'] and pin['body'] == frame['name']
    if spec.extension:
        assert 'screener' in pin['takes'] and 'wheeled_crusher' in pin['takes']
    assert pin['brake'] == drive['name'] + '.brake' and 0 < pin['ask_reach'] <= pin['keep_reach']
    assert pin['outlet'] == 'outlet.value'
    check_input(pin['outlet'], 'axis')
    check_input(pin['couple'], 'press', 'T')
    x, y, z = pin['at']
    assert x == 0 and np.allclose(pin['at'], spec.pin) and y == 0.595
    assert np.linalg.norm(main - [x, y + 0.101, z], axis=1).min() < 0.005
    for box in frame['shape']:
        bot = np.subtract(box['at'], box['box'])
        if bot[2] < z + 0.21:
            assert bot[1] > y + 0.21
    print('PASS physical hitch, HQ drawbar, trailer hydraulic outlet and clearance')

    if not spec.plow:
        winch = car['winch']
        check_input(winch['lever'], 'axis', 'R / F')
        assert controls['reel']['ends'] == ['pay out', 'reel in']
        assert 5000 <= winch['rated'] <= 200000 and 3 <= winch['max_length'] <= 60
        assert 0.02 <= winch['rate'] <= 1 and winch['rate'] < winch['free_rate'] <= 3
        assert winch['mount'][2] > main[:, 2].max() and abs(winch['mount'][0]) < 1e-6
        assert np.allclose(parts['fairlead'], winch['mount'])
        assert winch['mount'][1] - winch['home_m'] > 0.30
        gap = geo['fairlead'] - winch['mount']
        guide = gap[(abs(gap[:, 0]) < 0.136) & (gap[:, 2] > -0.04)]
        assert len(guide) > 0 and guide[:, 1].min() < -0.05 and guide[:, 1].max() > 0.05
        assert np.linalg.norm(guide[:, :2], axis=1).min() > winch['rope_radius'] * 3
        for sign in (-1, 1):
            ends = gap[
                np.isclose(abs(gap[:, 0]), 0.1335)
                & (abs(gap[:, 1] - sign * 0.047) < 0.018)
                & (abs(gap[:, 2] + 0.032) < 0.018)
            ]
            assert ends[:, 0].min() < -0.13 and ends[:, 0].max() > 0.13
            assert np.allclose(ends.mean(axis=0), [0, sign * 0.047, -0.032], atol=0.001)
        assert np.linalg.norm(main - winch['remote_mount'], axis=1).min() < 0.09
    else:
        assert 'winch' not in car and 'reel' not in controls and 'fairlead' not in parts
    assert {r['side'] for r in car['recovery']} == {'front', 'rear'}
    print('PASS front bumper/winch/plow interface and recovery points')

    badge = geo['grille_badge'] - [0, spec.lift, 0]
    assert np.allclose(parts['grille_badge'], [0, 1.017 + spec.lift, 2.232], rtol=0, atol=1e-6)
    assert np.allclose([badge[:, 1].min(), badge[:, 1].max()], [0.896, 1.138], atol=1e-5)
    visible = badge[badge[:, 2] > 2.229]
    assert len(visible) > 400 and np.ptp(visible[:, 0]) > 0.22
    assert np.max(np.abs(visible[:, 0])) < 0.12
    if not spec.plow:
        winch = car['winch']
        assert np.allclose(winch['mount'], spec.winch) and winch['home_m'] == 0.18
        oversize_top = winch['mount'][1] - spec.lift + 0.39
        assert badge[:, 1].min() > oversize_top and geo['fairlead'][:, 1].max() < 0.75 + spec.lift
        top = 0.810
        depth = winch['mount'][2] + 0.095 - visible[:, 2]

        def projected_gap(deg):
            return np.min(visible[:, 1] - top - depth * math.tan(math.radians(deg)))

        assert projected_gap(15) > 0.035 and projected_gap(20) > 0.020
        print(f'PASS grille centre 1017 mm; estimated clearance at 20 deg: {projected_gap(20) * 1000:.1f} mm')
    if not cab_only:
        plate = geo['rear_plate'] - [0, spec.lift, -spec.extension]
        assert plate[:, 0].min() > -0.53 and plate[:, 0].max() < -0.16 and plate[:, 1].min() > 0.76
        assert np.linalg.norm(plate[:, :2] - [0.105, 1.311], axis=1).min() > 0.46


if __name__ == '__main__':
    check()
