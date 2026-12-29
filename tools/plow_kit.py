"""7th vehicle: G 350 d 4x4 Utility Plow (dq_g350d_plow) geometry, config & rig.

Builds the front DIN hydraulic mounting plate, heavy push A-frame ('push'),
gimbal swivel ('blade_swivel'), curved 2.46 m steel snow/gravel moldboard
('blade') with soil cutting edge, three [[pinned_ram]] hydraulic cylinders,
four flexible [[hose]] lines, high-mount auxiliary LED plow lamps,
[[grade_hold]], live in-cab [[screen]] + dual [[light_bar]], and audio voices.
"""
import numpy as np
from geometry import (
    Model, X, Y, Z, O,
    PAINT, BUMPERS, LAMP, BEACON,
)

INK = '101419'
BLACK = '1a2025'
GRAPHITE = '2a3035'
STEEL = '505b62'
ZINC = '9fa9ac'
ALLOY = 'c5ccca'
CHROME = 'dde4e6'
ORANGE_HI = 'e85b12'
AMBER_HI = 'f0a418'
RUBBER = '181b1e'


def add_plow_assembly(m: Model, spec):
    """Add front DIN plow mount, push A-frame, curved cutting blade, cylinders & high lamps."""
    dy = float(spec.lift)
    b, cyl, tube, beam = m.box, m.cylinder, m.tube, m.beam
    m.offset = O
    m.active = 'body'

    # 1. Heavy DIN 76060 front hydraulic mounting plate & low-profile lift tower (clears Mercedes star Y = 0.896..1.138+dy!)
    b(BUMPERS, (0.0, 0.64 + dy, 2.26), (0.96, 0.28, 0.09), 0.014)
    b(STEEL, (0.0, 0.66 + dy, 2.31), (0.78, 0.22, 0.045), 0.008)
    # Compact angled DIN lift A-frame topping at Y = 0.84 + dy (5.6 cm below star rim)
    for s in (-1, 1):
        beam(GRAPHITE, (s * 0.24, 0.64 + dy, 2.26), (s * 0.12, 0.84 + dy, 2.26), 0.070, 0.060, side=X, r=0.010)
        beam(STEEL, (s * 0.36, 0.54 + dy, 2.20), (s * 0.14, 0.82 + dy, 2.26), 0.042, 0.042, side=X, r=0.008)
        # Under-chassis reinforced push-frame pivot lugs at [+-0.44, 0.48 + dy, 1.82]
        b(GRAPHITE, (s * 0.44, 0.48 + dy, 1.82), (0.085, 0.14, 0.18), 0.010)
        cyl(ALLOY, (s * 0.44, 0.48 + dy, 1.82), X, 0.026, 0.14, 14, 0.003)
    b(GRAPHITE, (0.0, 0.84 + dy, 2.26), (0.28, 0.085, 0.105), 0.010)
    cyl(ALLOY, (0.0, 0.84 + dy, 2.26), X, 0.022, 0.32, 14, 0.003)

    # High-mounted auxiliary LED snowplow headlights on upper grille brackets (unobstructed by raised blade!)
    for s in (-1, 1):
        lx = s * 0.60
        beam(BLACK, (lx, 1.24 + dy, 2.04), (lx, 1.40 + dy, 2.08), 0.042, 0.036, side=X, r=0.006)
        b(BLACK, (lx, 1.44 + dy, 2.08), (0.22, 0.11, 0.095), 0.014)
        b((LAMP, 'f4f9ff'), (lx, 1.44 + dy, 2.132), (0.185, 0.075, 0.012), 0.004)
        b((BEACON, AMBER_HI), (lx + s * 0.08, 1.505 + dy, 2.08), (0.055, 0.028, 0.055), 0.005)

    # Hydraulic quick-coupler manifold block on front bumper below grille (hose origin)
    b(INK, (0.0, 0.78 + dy, 2.27), (0.36, 0.065, 0.065), 0.008)
    for hx in (-0.12, -0.04, 0.04, 0.12):
        cyl(ZINC, (hx, 0.78 + dy, 2.315), Z, 0.013, 0.032, 10, 0.002)

    # Child of 'body': plow_lift_barrel (drawn along local +Z for [[pinned_ram]], len = 0.295 m)
    lift_base = np.array([0.0, 0.84 + dy, 2.26])
    m.part('plow_lift_barrel', lift_base, 'body')
    cyl(STEEL, lift_base, X, 0.028, 0.095, 14, 0.003)
    cyl(GRAPHITE, lift_base + Z * 0.1475, Z, 0.042, 0.295, 18, 0.005)
    cyl(STEEL, lift_base + Z * 0.285, Z, 0.048, 0.028, 18, 0.004)

    # 2. Movable body 'push' (root, parent=None) pivoted at [0.0, 0.48 + dy, 1.82]
    push_piv = np.array([0.0, 0.48 + dy, 1.82])
    m.part('push', push_piv, None)
    # Welded steel A-frame push arms running forward from Z = 1.82 to swivel kingpin Z = 2.76 (+47.8 cm tyre clearance at 24 deg!)
    for s in (-1, 1):
        beam(GRAPHITE, (s * 0.44, 0.48 + dy, 1.82), (s * 0.14, 0.48 + dy, 2.72), 0.088, 0.095, side=Y, r=0.012)
        # Side angle-cylinder clevis lugs on push arms at [+-0.44, 0.48 + dy, 2.02]
        b(STEEL, (s * 0.44, 0.48 + dy, 2.02), (0.11, 0.10, 0.11), 0.008)
        cyl(ALLOY, (s * 0.44, 0.48 + dy, 2.02), Y, 0.020, 0.14, 12, 0.003)
    b(GRAPHITE, (0.0, 0.48 + dy, 2.34), (0.72, 0.090, 0.110), 0.010)
    # Lift cylinder lower lug on push frame at [0.0, 0.44 + dy, 2.50]
    for s in (-1, 1):
        b(STEEL, (s * 0.055, 0.46 + dy, 2.50), (0.025, 0.11, 0.11), 0.005)
    cyl(ALLOY, (0.0, 0.44 + dy, 2.50), X, 0.020, 0.14, 12, 0.003)
    # Forward kingpin barrel at [0.0, 0.48 + dy, 2.76]
    cyl(GRAPHITE, (0.0, 0.48 + dy, 2.76), Y, 0.072, 0.24, 18, 0.008)
    cyl(ALLOY, (0.0, 0.48 + dy, 2.76), Y, 0.036, 0.29, 14, 0.004)

    # Child of 'push': plow_lift_rod (drawn along local +Z, len = 0.300 m)
    lift_lug = np.array([0.0, 0.44 + dy, 2.50])
    m.part('plow_lift_rod', lift_lug, 'push')
    cyl(STEEL, lift_lug, X, 0.024, 0.085, 14, 0.003)
    cyl(CHROME, lift_lug + Z * 0.150, Z, 0.024, 0.300, 16, 0.003)

    # Children of 'push': left & right angle cylinder barrels (len = 0.54 m along local +Z)
    for side, s in (('l', 1.0), ('r', -1.0)):
        ab = np.array([s * 0.44, 0.48 + dy, 2.02])
        m.part(f'plow_ang_{side}_barrel', ab, 'push')
        cyl(STEEL, ab, Y, 0.026, 0.09, 14, 0.003)
        cyl(GRAPHITE, ab + Z * 0.270, Z, 0.038, 0.54, 16, 0.005)
        cyl(STEEL, ab + Z * 0.525, Z, 0.044, 0.030, 16, 0.004)

    # 3. Gimbal intermediate swivel yoke ('blade_swivel', child of 'push' at [0, 0.48 + dy, 2.76])
    swiv_piv = np.array([0.0, 0.48 + dy, 2.76])
    m.part('blade_swivel', swiv_piv, 'push')
    b(STEEL, swiv_piv + np.array([0.0, 0.0, 0.03]), (0.48, 0.14, 0.10), 0.010)
    cyl(ALLOY, swiv_piv + np.array([0.0, 0.0, 0.05]), Z, 0.036, 0.12, 14, 0.004)

    # 4. Movable body 'blade' (root, parent=None) pivoted at [0.0, 0.48 + dy, 2.76]
    # Curved 2.46 m wide x 0.78 m tall snow/gravel moldboard matching cut & profile in plow.toml!
    m.part('blade', swiv_piv, None)
    at_y = 0.47 + dy
    at_z = 2.80
    # Curved moldboard vertical profile (local [y_off, z_off] relative to (0, at_y, at_z))
    prof = [
        (-0.39, 0.24), (-0.26, 0.14), (-0.08, 0.08),
        (0.10, 0.08), (0.26, 0.14), (0.39, 0.24),
    ]
    w_blade = 2.46
    for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
        p0 = np.array([0.0, at_y + y0, at_z + z0])
        p1 = np.array([0.0, at_y + y1, at_z + z1])
        # Front curved painted moldboard plate
        beam(PAINT, p0, p1, w_blade, 0.046, side=X, r=0.008)
    # Replaceable hardened steel bolt-on bottom cutting edge
    beam(ALLOY, (0.0, at_y - 0.415, at_z + 0.265), (0.0, at_y - 0.340, at_z + 0.205),
         w_blade + 0.02, 0.026, side=X, r=0.004)
    # Top flexible rubber snow/gravel deflector flap
    beam(RUBBER, (0.0, at_y + 0.385, at_z + 0.235), (0.0, at_y + 0.465, at_z + 0.325),
         w_blade, 0.018, side=X, r=0.004)
    # Vertical rear reinforcing structural ribs (7 across blade) + horizontal box spine
    b(GRAPHITE, (0.0, at_y + 0.02, at_z + 0.03), (2.28, 0.13, 0.095), 0.010)
    b(GRAPHITE, (0.0, at_y - 0.24, at_z + 0.09), (2.28, 0.09, 0.085), 0.008)
    for rx in np.linspace(-1.14, 1.14, 7):
        b(GRAPHITE, (float(rx), at_y, at_z + 0.07), (0.036, 0.66, 0.10), 0.006)
    # Heavy side spill end-plates + safety hazard stripes + high-vis fiberglass corner marker wands
    for s in (-1, 1):
        b(GRAPHITE, (s * 1.23, at_y + 0.01, at_z + 0.19), (0.036, 0.78, 0.24), 0.008)
        for j in range(5):
            col = AMBER_HI if j % 2 == 0 else INK
            b(col, (s * 1.250, at_y - 0.26 + j * 0.13, at_z + 0.22), (0.008, 0.11, 0.14), 0.002)
        # High-contrast black/yellow/white corner marker wand rising cleanly above outer blade corner!
        wand_base = np.array([s * 1.22, at_y + 0.40, at_z + 0.24])
        wand_dir = np.array([s * 0.05, 0.56, 0.02])
        cyl(BLACK, wand_base + Y * 0.025, Y, 0.022, 0.055, 10, 0.004)
        for seg, col_w in enumerate(('f2d428', 'f5f7f8', 'f2d428', 'f5f7f8')):
            p0 = wand_base + wand_dir * (0.08 + seg * 0.22)
            p1 = wand_base + wand_dir * (0.08 + (seg + 1) * 0.22)
            tube(col_w, [p0, p1], 0.014, 8)
        cyl(ORANGE_HI, wand_base + wand_dir, Y, 0.020, 0.060, 10, 0.004)
        # Rear angle-cylinder mounting clevis lugs at [+-0.48, 0.48 + dy, 2.80]
        b(STEEL, (s * 0.48, 0.48 + dy, 2.80), (0.10, 0.11, 0.11), 0.008)
        cyl(ALLOY, (s * 0.48, 0.48 + dy, 2.80), Y, 0.020, 0.14, 12, 0.003)

    # Children of 'blade': left & right angle cylinder rods (len = 0.52 m along local +Z)
    for side, s in (('l', 1.0), ('r', -1.0)):
        ar = np.array([s * 0.48, 0.48 + dy, 2.80])
        m.part(f'plow_ang_{side}_rod', ar, 'blade')
        cyl(STEEL, ar, Y, 0.024, 0.08, 14, 0.003)
        cyl(CHROME, ar + Z * 0.260, Z, 0.022, 0.52, 14, 0.003)

    m.active = 'body'
    return 'body'


def plow_vehicle_patch(d: dict, spec) -> dict:
    """Patch a fleet.vehicle() dictionary for G 350 d 4x4 Utility Plow (dq_g350d_plow)."""
    dy = float(spec.lift)

    # 1. Step script (doors + 3-axis plow + float + auto-center)
    d.setdefault('scripts', {})['step'] = 'plow_step.luau'

    # 2. Remove front winch & reel control (front bumper carries the heavy DIN plow mount)
    d.pop('winch', None)
    d['control'] = [c for c in d['control'] if c['name'] != 'reel']

    # 3. Model frames for [[rigid_axle]], [[driveshaft]], [[pinned_ram]]
    d['model']['frames'] = [
        {'body': 'frame'},
        {'body': 'push'},
        {'body': 'blade'},
    ]
    # Keep live grade screen crisp inside cabin
    d['model']['inside'] = list(d['model'].get('inside', []))
    if 'cab_grade' not in d['model']['lit']:
        d['model']['lit'] = list(d['model'].get('lit', [])) + ['cab_grade']

    # 4. Seat float link + solver precision on frame
    d['seat'][0]['float'] = 'blade_float'
    d['body'][0]['solver'] = {'velocity_steps': 48, 'position_steps': 18}

    # 5. Movable bodies: 'push' A-frame & 'blade' curved soil-cutting moldboard
    d['body'].extend([
        {
            'name': 'push',
            'part': 'push',
            'origin': [0.0, round(0.48 + dy, 6), 1.82],
            'mass': 160.0,
            'center_of_mass': [0.0, round(0.48 + dy, 6), 2.30],
            'inertia': 'shapes',
            'damping': {'linear': 0.05, 'angular': 0.35},
            'shape': [
                {'box': [0.46, 0.055, 0.44], 'at': [0.0, round(0.48 + dy, 6), 2.28], 'ground': False},
            ],
        },
        {
            'name': 'blade',
            'part': 'blade',
            'origin': [0.0, round(0.48 + dy, 6), 2.76],
            'mass': 540.0,
            'center_of_mass': [0.0, round(0.46 + dy, 6), 2.88],
            'inertia': 'shapes',
            'cut': {
                'sharpness': 0.020,
                'face': {
                    'width': 2.46,
                    'height': 0.78,
                    'thickness': 0.055,
                    'at': [0.0, round(0.47 + dy, 6), 2.80],
                },
            },
            'shape': [
                {
                    'profile': [
                        [-0.39, 0.24], [-0.26, 0.14], [-0.08, 0.08],
                        [0.10, 0.08], [0.26, 0.14], [0.39, 0.24],
                    ],
                    'width': 2.46,
                    'thickness': 0.055,
                    'at': [0.0, round(0.47 + dy, 6), 2.80],
                    'grains': True,
                },
            ],
        },
    ])

    # 6. Joints: lift hinge (-13..+16 deg) + dual-axis gimbal (angle +-24 deg, tilt +-8 deg)
    d['joint'] = [
        {
            'name': 'blade_lift',
            'kind': 'hinge',
            'parent': 'frame',
            'child': 'push',
            'at': [0.0, round(0.48 + dy, 6), 1.82],
            'axis': [-1.0, 0.0, 0.0],
            'min_deg': -13.0,
            'max_deg': 16.0,
        },
        {
            'name': 'blade_head',
            'kind': 'gimbal',
            'parent': 'push',
            'child': 'blade',
            'at': [0.0, round(0.48 + dy, 6), 2.76],
            'axes': [
                {'name': 'angle', 'axis': [0.0, 1.0, 0.0], 'min_deg': -24.0, 'max_deg': 24.0, 'part': 'blade_swivel'},
                {'name': 'tilt', 'axis': [0.0, 0.0, -1.0], 'min_deg': -8.0, 'max_deg': 8.0},
            ],
        },
    ]

    # 7. Hydraulic pump, rams (with lift float_relief), and [[grade_hold]]
    d['pump'] = [{'name': 'hydraulics', 'engine': 'diesel'}]
    d['ram'] = [
        {
            'name': 'blade_lift_ram',
            'joint': 'blade_lift',
            'pump': 'hydraulics',
            'ask': 'blade_lift.value',
            'rate_deg': 18.0,
            'force': 72000,
            'lever': 0.55,
            'inertia': 2800.0,
            'float_relief': 1500,
        },
        {
            'name': 'blade_angle_ram',
            'joint': 'blade_head.angle',
            'pump': 'hydraulics',
            'ask': 'blade_angle.value',
            'rate_deg': 24.0,
            'force': 64000,
            'lever': 0.46,
            'inertia': 950.0,
        },
        {
            'name': 'blade_tilt_ram',
            'joint': 'blade_head.tilt',
            'pump': 'hydraulics',
            'ask': 'blade_tilt.value',
            'rate_deg': 12.0,
            'force': 48000,
            'lever': 0.45,
            'inertia': 800.0,
        },
    ]
    d['grade_hold'] = [
        {
            'name': 'grade_hold',
            'body': 'frame',
            'engine': 'diesel',
            'tilt_lock': True,
            'edge': {'body': 'blade', 'across': [1.0, 0.0, 0.0], 'width': 2.46},
            'step': 0.01,
            'offset_max': 2.5,
            'releases': 'blade_float',
        },
    ]

    # 8. Live in-cab digital grade screen & dual LED grade-indicator light bars
    d['screen'] = [
        {
            'name': 'grade_screen',
            'page': 'grade',
            'hold': 'grade_hold',
            'anchor': 'cab_grade',
            'needle': 'cab_grade_rev',
            'from_needle': [-0.080, 0.048, 0.0035],
            'half': [0.108, 0.068],
            'rev': 'diesel.rpm',
            'rev_full': 4500,
            'gauge_s': 0.15,
        },
    ]
    d['light_bar'] = [
        {
            'screen': 'grade_screen',
            'hold': 'grade_hold',
            'end': 'left',
            'at': [-0.145, 0.0, 0.003],
            'turn_deg': 8,
            'height': 0.142,
            'width': 0.022,
            'step': 0.025,
        },
        {
            'screen': 'grade_screen',
            'hold': 'grade_hold',
            'end': 'right',
            'at': [0.145, 0.0, 0.003],
            'turn_deg': -8,
            'height': 0.142,
            'width': 0.022,
            'step': 0.025,
        },
    ]

    # 9. Plow controls (zero collisions with W/S, A/D, Space, P, T, B, M, X/Z, O/H/V/G)
    d['control'].extend([
        {
            'name': 'blade_lift', 'label': 'Blade lift', 'kind': 'axis',
            'ends': ['lower', 'raise'], 'key': 'Up / Down', 'pad': 'LB + RS y',
        },
        {
            'name': 'blade_angle', 'label': 'Blade angle', 'kind': 'axis',
            'ends': ['right', 'left'], 'key': 'Left / Right', 'pad': 'LB + -RS x',
        },
        {
            'name': 'blade_tilt', 'label': 'Blade tilt', 'kind': 'axis',
            'ends': ['right down', 'left down'], 'key': 'J / L', 'pad': 'RB + RS x',
        },
        {
            'name': 'blade_float', 'label': 'Blade float', 'kind': 'toggle',
            'key': 'N', 'pad': 'd-pad down',
        },
        {
            'name': 'blade_center', 'label': 'Square blade', 'kind': 'hold',
            'key': 'U',
        },
        {'name': 'fine_work', 'label': 'Fine control (30%)', 'kind': 'hold', 'key': 'Y'},
        {'name': 'blade_left', 'label': 'Blade left 20 deg', 'kind': 'hold', 'key': 'I'},
        {'name': 'blade_right', 'label': 'Blade right 20 deg', 'kind': 'hold', 'key': 'K'},
    ])

    # 10. High-mounted auxiliary plow headlights (supplement stock bumper headlamps)
    d.setdefault('lamp', []).extend([
        {'part': 'body', 'at': [0.60, round(1.44 + dy, 6), 2.14], 'aim': [0.0, -0.10, 1.0]},
        {'part': 'body', 'at': [-0.60, round(1.44 + dy, 6), 2.14], 'aim': [0.0, -0.10, 1.0]},
    ])

    # 11. Flexible braided hydraulic hoses from front bumper manifold to lift & angle cylinders
    d['hose_look'] = {
        'pitch': 0.038,
        'gap': 0.22,
        'handle': 0.55,
        'color': [0.062, 0.066, 0.072],
        'guard_color': [0.165, 0.175, 0.190],
    }
    d['hose'] = [
        {
            'from': 'body', 'at': [0.04, round(0.78 + dy, 6), 2.31], 'out': [0.0, 0.25, 0.96],
            'to': 'plow_lift_barrel', 'to_at': [0.04, 0.0, 0.08], 'to_out': [0.2, 0.8, 0.5],
            'length': 0.44, 'radius': 0.010, 'guard': True,
        },
        {
            'from': 'body', 'at': [-0.04, round(0.78 + dy, 6), 2.31], 'out': [0.0, 0.25, 0.96],
            'to': 'plow_lift_barrel', 'to_at': [-0.04, 0.0, 0.22], 'to_out': [-0.2, 0.5, 0.8],
            'length': 0.52, 'radius': 0.010, 'guard': True,
        },
        {
            'from': 'body', 'at': [0.12, round(0.78 + dy, 6), 2.31], 'out': [0.45, -0.45, 0.77],
            'to': 'plow_ang_l_barrel', 'to_at': [0.0, 0.04, 0.16], 'to_out': [-0.3, 0.8, -0.5],
            'length': 0.76, 'radius': 0.010, 'guard': True,
        },
        {
            'from': 'body', 'at': [-0.12, round(0.78 + dy, 6), 2.31], 'out': [-0.45, -0.45, 0.77],
            'to': 'plow_ang_r_barrel', 'to_at': [0.0, 0.04, 0.16], 'to_out': [0.3, 0.8, -0.5],
            'length': 0.76, 'radius': 0.010, 'guard': True,
        },
    ]

    # 12. Hydraulic audio voices
    d['pump_voice'] = [
        {
            'pump': 'hydraulics',
            'whine': False,
            'relief': {'file': 'g350d_hyd_relief.wav', 'gain': 0.24, 'pitch': 1.0},
        },
    ]
    d['ram_voice'] = [
        {
            'ram': 'blade_lift_ram',
            'hydraulic_raise': 'g350d_hyd_raise.wav',
            'hydraulic_lower': 'g350d_hyd_lower.wav',
            'hydraulic_gain': 0.24,
        },
    ]
    return d


def plow_rig_rows(spec) -> dict:
    """Return [[pinned_ram]] entries for plow_rig.toml (lift + left/right angle cylinders)."""
    _ = spec
    return {
        'pinned_ram': [
            {
                'barrel': 'plow_lift_barrel',
                'rod': 'plow_lift_rod',
                'frame': 0,
                'up': 'x',
            },
            {
                'barrel': 'plow_ang_l_barrel',
                'rod': 'plow_ang_l_rod',
                'frame': 1,
                'up': 'y',
            },
            {
                'barrel': 'plow_ang_r_barrel',
                'rod': 'plow_ang_r_rod',
                'frame': 1,
                'up': 'y',
            },
        ],
    }
