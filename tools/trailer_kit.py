"""8th unit: G 350 d | Expedition Ramp Trailer (dq_g350d_trailer).

Matching G-Class off-road tandem equipment trailer with [tow_eye] at stock
0.595 m hitch height (like = "trailer"), walkable [deck], BA06 rear taillights,
5 paint zones, 6 swinging steel tie-down shackles ([rings]), tandem walking-beam
bogie ([[rigid_axle]] + [[beam]]), auto-retracting landing jack (trailer_step.luau),
and hydraulic fold-down loading ramps powered directly by the towing vehicle's
rear hydraulic outlet (pump = "outlets").
"""
import numpy as np
from geometry import (
    Model, X, Y, Z, O,
    PAINT, FENDERS, BUMPERS, RACK, RIMS, LAMP, BEACON,
)
import taillights

INK = '101419'
BLACK = '1a2025'
GRAPHITE = '2a3035'
STEEL = '505b62'
ZINC = '9fa9ac'
ALLOY = 'c5ccca'
CHROME = 'dde4e6'
AMBER_HI = 'f09a1e'
RED_REF = 'bb2626'

TRAILER_RADIUS = 0.420
TRAILER_WIDTH = 0.285
TRAILER_TRACK = 1.720
TRAILER_AXLES = (('front', 0.58), ('rear', -0.58))


def trailer_centers() -> dict[str, tuple[float, float, float]]:
    return {
        name[0] + side: (s * TRAILER_TRACK / 2.0, TRAILER_RADIUS, z)
        for name, z in TRAILER_AXLES
        for side, s in (('r', -1.0), ('l', 1.0))
    }


def _tie_ring(m: Model, name: str, piv, side_sign: float):
    """Swinging tie-down D-shackle along trailer side rails matching [rings]."""
    rpiv = np.asarray(piv, dtype=float)
    m.part(name, rpiv, 'body')
    m.cylinder(ZINC, rpiv, Z, 0.011, 0.062, 10, 0.002)
    bow = [
        rpiv + np.array([0.0, 0.0, 0.024]),
        rpiv + np.array([0.0, -0.044, 0.028]),
        rpiv + np.array([0.0, -0.078, 0.018]),
        rpiv + np.array([0.0, -0.088, 0.0]),
        rpiv + np.array([0.0, -0.078, -0.018]),
        rpiv + np.array([0.0, -0.044, -0.028]),
        rpiv + np.array([0.0, 0.0, -0.024]),
    ]
    m.tube(STEEL, bow, 0.010, 8)
    m.part(name + '_tip', rpiv - 0.088 * Y, name)
    m.part(name + '_hinge', rpiv + 0.10 * Z, name)
    # _face points INTO the side rail (-side_sign * X).
    m.part(name + '_face', rpiv - 0.10 * side_sign * X, name)
    m.active = 'body'


def build_trailer_model(m: Model, spec, wheel_fn) -> Model:
    """Build complete DIGM v4 model for G 350 d | Expedition Ramp Trailer."""
    _ = spec
    b, cyl, ring, tube, beam = m.box, m.cylinder, m.ring, m.tube, m.beam
    r = TRAILER_RADIUS
    w = TRAILER_WIDTH
    trk = TRAILER_TRACK

    # 1. Main steel chassis & A-frame drawbar ('body')
    m.active = 'body'
    # Twin longitudinal I-beam chassis rails (Z = -2.26..+2.10, Y = 0.80..0.98)
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.46, 0.89, -0.08), (0.11, 0.16, 4.34), 0.012)
        # Side outer flatbed box rails (X = +-1.04, Y = 0.99..1.07)
        b(PAINT, (s * 1.03, 1.025, 0.25), (0.075, 0.095, 3.68), 0.012)
        beam(PAINT, (s * 1.03, 1.025, -1.58), (s * 1.03, 0.805, -2.28), 0.075, 0.095, side=X, r=0.012)
        # Side guard rub-rail & amber side marker pods (BEACON slot 7)
        b(BUMPERS, (s * 1.075, 1.025, 0.25), (0.022, 0.042, 3.64), 0.005)
        for mz in (1.72, 0.25, -1.25):
            b((BEACON, AMBER_HI), (s * 1.088, 1.025, mz), (0.012, 0.036, 0.092), 0.003)
        # Low-profile stake pockets & 3 swinging tie-down shackles per side (6 total)
        for idx, rz in enumerate((1.55, 0.15, -1.25)):
            b(GRAPHITE, (s * 1.06, 0.965, rz), (0.048, 0.055, 0.080), 0.008)
            _tie_ring(m, f'tie_{"l" if s > 0 else "r"}_{idx}', (s * 1.092, 0.955, rz), s)
        # Heavy front mudflaps & flared wheel arch skirts below deck
        b(FENDERS, (s * 0.88, 0.945, 0.00), (0.36, 0.036, 2.04), 0.010)
        b(INK, (s * 0.88, 0.56, -1.12), (0.32, 0.34, 0.016), 0.004)

    # Crossmembers under flatbed deck
    for cz in np.linspace(-1.55, 2.05, 8):
        b(GRAPHITE, (0.0, 0.94, float(cz)), (1.98, 0.09, 0.08), 0.008)

    # Textured heavy-duty steel deck + anti-slip slats (flat Z = -1.58..+2.08 at Y = 1.06, beavertail -2.28..-1.58)
    b(STEEL, (0.0, 1.040, 0.25), (1.98, 0.042, 3.66), 0.008)
    beam(STEEL, (0.0, 1.040, -1.58), (0.0, 0.820, -2.28), 1.98, 0.044, side=X, r=0.008)
    for sx in (-0.64, -0.32, 0.0, 0.32, 0.64):
        b(GRAPHITE, (sx, 1.064, 0.25), (0.038, 0.008, 3.56), 0.002)
        beam(GRAPHITE, (sx, 1.065, -1.58), (sx, 0.845, -2.26), 0.038, 0.008, side=X, r=0.002)
    # Front headache stop bar & corner tie posts at Z = +2.08
    b(RACK, (0.0, 1.24, 2.07), (2.06, 0.34, 0.055), 0.012)
    for hx in (-0.98, -0.48, 0.0, 0.48, 0.98):
        b(GRAPHITE, (hx, 1.24, 2.07), (0.055, 0.36, 0.070), 0.008)

    # Reinforced A-frame drawbar converging smoothly to stock 0.595 m hitch height at [0.0, 0.595, 3.55]
    for s in (-1, 1):
        beam(BUMPERS, (s * 0.46, 0.84, 2.04), (s * 0.075, 0.605, 3.36), 0.095, 0.125, side=Y, r=0.012)
        beam(GRAPHITE, (s * 0.82, 0.99, 2.04), (s * 0.24, 0.72, 2.86), 0.065, 0.075, side=Y, r=0.010)
    b(BUMPERS, (0.0, 0.600, 3.38), (0.22, 0.125, 0.22), 0.012)
    # Forged NATO/DIN towing eye ring centered precisely at [0.0, 0.595, 3.55]
    ring(STEEL, (0.0, 0.595, 3.55), Y, 0.055, 0.018, 20, 8)
    b(STEEL, (0.0, 0.595, 3.46), (0.065, 0.055, 0.10), 0.008)
    # Front aluminium rigging/strap chest + upright spare wheel on A-frame tongue
    b(GRAPHITE, (0.0, 0.95, 2.48), (0.76, 0.34, 0.42), 0.016)
    b(ALLOY, (0.0, 1.13, 2.48), (0.78, 0.032, 0.44), 0.008)
    b(BLACK, (0.0, 0.98, 2.695), (0.14, 0.075, 0.020), 0.004)
    # Fixed outer landing-jack sleeve tube on drawbar (Z = 2.98, Y = 0.50..1.00)
    b(GRAPHITE, (0.0, 0.75, 2.98), (0.12, 0.50, 0.12), 0.010)
    cyl(STEEL, (0.0, 1.01, 2.98), Y, 0.022, 0.04, 12)
    tube(CHROME, [(0.0, 1.03, 2.98), (0.16, 1.03, 2.98), (0.16, 1.11, 2.98)], 0.010, 8)

    # Rear steel bumper bar, ramp hinge ears & genuine BA06 rear taillights
    # Chamfer the upper rear edge below the swept stringers at -120 deg.
    # Keep the BA06 mounting face at Z=-2.350 and the hinge-ear seat at Y=.750.
    section = [(0.570, -2.340), (0.580, -2.350), (0.704, -2.350),
               (0.750, -2.260), (0.750, -2.220), (0.740, -2.210),
               (0.580, -2.210), (0.570, -2.220)]
    left = [(1.03, y, z) for y, z in section]
    right = [(-1.03, y, z) for y, z in section]
    m.face(BUMPERS, left, X)
    m.face(BUMPERS, right, -X)
    for i in range(len(section)):
        m.face(BUMPERS, [right[i-1], right[i], left[i], left[i-1]])
    for rx in (-0.94, -0.26, 0.26, 0.94):
        b(STEEL, (rx, 0.80, -2.28), (0.055, 0.11, 0.11), 0.008)
        cyl(ALLOY, (rx, 0.80, -2.28), X, 0.022, 0.095, 12, 0.003)
    # Bridge the 60 mm gap from the frame rails to the fixed rear light beam.
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.46, 0.785, -2.211), (0.096, 0.156, 0.108), 0.009)
    taillights.add_lights(m, trailer=True)
    # Hydraulic ramp cylinder lower brackets mounted high on dovetail side rail [+-0.96, 0.96, -1.72] (stays strictly ABOVE dovetail!)
    for side, s in (('l', 1.0), ('r', -1.0)):
        cbase = np.array([s * 0.96, 0.96, -1.72])
        b(STEEL, cbase + np.array([0.0, -0.02, 0.0]), (0.080, 0.10, 0.11), 0.008)
        m.part(f'ramp_cyl_{side}_barrel', cbase, 'body')
        cyl(STEEL, cbase, X, 0.022, 0.07, 12, 0.003)
        cyl(GRAPHITE, cbase + Z * 0.29, Z, 0.032, 0.58, 16, 0.004)
        cyl(STEEL, cbase + Z * 0.565, Z, 0.038, 0.026, 16, 0.003)
    m.active = 'body'

    # 2. Live tandem solid axles ('axle_f', 'axle_r'), walking beams ('bogie_l/r') & 4 G-Class wheels
    centers = trailer_centers()
    for name, z in TRAILER_AXLES:
        m.part('axle_' + name[0], (0.0, r, z), None)
        cyl(INK, (0.0, r, z), X, 0.058, trk - 0.12, 14)
        for s in (-1, 1):
            cyl(STEEL, (s * (trk / 2.0 - 0.10), r, z), X, 0.135, 0.038, 16, 0.004)
        m.active = 'body'
        for side, s in (('r', -1.0), ('l', 1.0)):
            piv = centers[name[0] + side]
            m.part(name[0] + side, piv, None)
            wheel_fn(piv, X * s)
            m.scale_part(m.active, np.array([w / 0.293, r / 0.433, r / 0.433]))
            m.active = 'body'

    z_mid = 0.5 * (TRAILER_AXLES[0][1] + TRAILER_AXLES[1][1])
    span = TRAILER_AXLES[0][1] - TRAILER_AXLES[1][1]
    for side, s in (('r', -1.0), ('l', 1.0)):
        bpiv = np.array([s * 0.46, r + 0.02, z_mid])
        m.part('bogie_' + side, bpiv, None)
        b(GRAPHITE, bpiv, (0.065, 0.090, span + 0.08), 0.012)
        cyl(STEEL, bpiv, X, 0.056, 0.100, 14, 0.005)
        cyl('b77732', bpiv, X, 0.032, 0.115, 12, 0.003)
        for dz_e in (-span * 0.5, span * 0.5):
            cyl(INK, bpiv + Z * dz_e, X, 0.042, 0.090, 12, 0.004)
        m.active = 'body'

    # 3. Movable posed landing support jack ('jack_leg', root, parent=None) at [0.0, 0.34, 2.98]
    # Inner steel leg (Y = 0.34..1.00) stays engaged inside outer sleeve (0.50..1.00) across full 0..0.45 m drop.
    jpiv = np.array([0.0, 0.34, 2.98])
    m.part('jack_leg', jpiv, None)
    b(STEEL, (0.0, 0.67, 2.98), (0.085, 0.66, 0.085), 0.008)
    b(GRAPHITE, (0.0, 0.355, 2.98), (0.24, 0.030, 0.22), 0.006)

    # 4. Movable hydraulic fold-down loading ramps ('ramps', root, parent=None) at [0.0, 0.80, -2.28]
    rpiv = np.array([0.0, 0.80, -2.28])
    m.part('ramps', rpiv, None)
    for side, s in (('l', 1.0), ('r', -1.0)):
        rx = s * 0.60
        # Twin side stringers & cross-grip rungs standing upright (Y = 0.80..2.55, Z = -2.28)
        for dx in (-0.27, 0.27):
            b(PAINT, (rx + dx, 1.675, -2.28), (0.048, 1.75, 0.085), 0.008)
        b(STEEL, (rx, 1.675, -2.295), (0.52, 1.72, 0.022), 0.004)
        for gy in np.linspace(0.92, 2.46, 12):
            b(GRAPHITE, (rx, float(gy), -2.265), (0.50, 0.034, 0.026), 0.004)
        # Beveled ground-contact toe lip at ramp top (touches ground smoothly when lowered -117 deg)
        beam(ALLOY, (rx, 2.54, -2.28), (rx, 2.66, -2.24), 0.56, 0.026, side=X, r=0.004)
        # Rear ground-support heel foot on back of ramp (stabilizes trailer tail while driving onto deck!)
        b(GRAPHITE, (rx, 1.06, -2.35), (0.36, 0.075, 0.14), 0.008)
        # Safety reflector strip on ramp back
        b(RED_REF, (rx, 2.15, -2.33), (0.36, 0.055, 0.008), 0.002)
        # Upper ramp hydraulic cylinder rod (child of 'ramps' at [+-0.96, 1.28, -2.26], outboard of ramp stringer)
        rlug = np.array([s * 0.96, 1.28, -2.26])
        b(STEEL, np.array([s * 0.92, 1.28, -2.26]), (0.10, 0.09, 0.09), 0.006)
        m.part(f'ramp_cyl_{side}_rod', rlug, 'ramps')
        cyl(STEEL, rlug, X, 0.020, 0.065, 12, 0.003)
        cyl(CHROME, rlug + Z * 0.29, Z, 0.020, 0.58, 14, 0.003)
        m.active = 'ramps'

    m.active = 'body'
    return m


def trailer_vehicle(spec) -> dict:
    """Build complete Dirt Town format 2 TOML table for G 350 d | Expedition Ramp Trailer."""
    return {
        'name': spec.label,
        'scripts': {'step': 'trailer_step.luau'},
        'model': {
            'file': spec.file + '.mesh',
            'rig': spec.rig,
            'walk': spec.file + '.walk.toml',
            'coarse': spec.file + '.coarse',
            'walk_bodies': ['frame'],
            'axes': ['left', 'up', 'forward'],
            'frames': [{'body': 'frame'}, {'body': 'ramps'}],
            'paint': {
                'bodywork': list(spec.paint),
                'fenders': list(spec.fenders),
                'bumpers': list(spec.bumpers),
                'rack': list(spec.rack),
                'rims': list(spec.rims),
            },
        },
        'deck': {'body': 'frame'},
        'tow_eye': {
            'like': 'trailer',
            'jack': 'jack',
            'eye': [0.0, 0.595, 3.55],
            'reach': 0.45,
            'reach_y': 0.55,
            'draw_rate': 0.5,
            'yaw_max_deg': 62,
            'pitch_max_deg': 28,
            'roll_max_deg': 18,
        },
        'body': [
            {
                'name': 'frame',
                'part': 'body',
                'mass': 1850,
                'roll_mass': 2200,
                'center_of_mass': [0.0, 0.82, 0.18],
                'friction': 0.85,
                'grip_friction': 2.4,
                'damping': {'linear': 0.04, 'angular': 0.22},
                'shape': [
                    # Main walkable steel flatbed deck
                    {'box': [1.03, 0.045, 1.84], 'at': [0.0, 1.025, 0.25], 'radius': 0.015, 'walk': True},
                    # Sloped rear beavertail
                    {'box': [1.03, 0.045, 0.38], 'at': [0.0, 0.920, -1.93], 'rot_deg': [-17.5, 0.0, 0.0], 'radius': 0.015, 'walk': True},
                    # Front headboard stop wall
                    {'box': [1.03, 0.18, 0.04], 'at': [0.0, 1.24, 2.07], 'radius': 0.012},
                    # Chassis longitudinal rails
                    {'box': [0.55, 0.10, 2.15], 'at': [0.0, 0.88, -0.08], 'radius': 0.020},
                    # A-frame drawbar & tongue chest
                    {'box': [0.46, 0.10, 0.46], 'at': [0.0, 0.82, 2.52], 'radius': 0.020},
                    {'box': [0.14, 0.07, 0.44], 'at': [0.0, 0.62, 3.16], 'radius': 0.016},
                    # Rear bumper
                    {'box': [1.02, 0.09, 0.08], 'at': [0.0, 0.66, -2.28], 'radius': 0.020},
                ],
            },
            {
                'name': 'jack_leg',
                'part': 'jack_leg',
                'origin': [0.0, 0.34, 2.98],
                'shape': [
                    {'box': [0.12, 0.025, 0.11], 'at': [0.0, 0.355, 2.98]},
                    {'box': [0.045, 0.22, 0.045], 'at': [0.0, 0.58, 2.98]},
                ],
            },
            {
                'name': 'ramps',
                'part': 'ramps',
                'origin': [0.0, 0.80, -2.28],
                'mass': 260,
                'friction': 1.4,
                'grip_friction': 2.8,
                'solver': {'velocity_steps': 24, 'position_steps': 10},
                'shape': [
                    {'box': [0.28, 0.88, 0.045], 'at': [0.60, 1.68, -2.28], 'radius': 0.012},
                    {'box': [0.28, 0.88, 0.045], 'at': [-0.60, 1.68, -2.28], 'radius': 0.012},
                    {'box': [0.18, 0.045, 0.075], 'at': [0.60, 1.06, -2.35], 'radius': 0.010},
                    {'box': [0.18, 0.045, 0.075], 'at': [-0.60, 1.06, -2.35], 'radius': 0.010},
                ],
            },
        ],
        'joint': [
            {
                'name': 'jack',
                'kind': 'slider',
                'parent': 'frame',
                'child': 'jack_leg',
                'at': [0.0, 0.34, 2.98],
                'axis': [0.0, -1.0, 0.0],
                'min': 0.0,
                'max': 0.45,
                'posed': True,
            },
            {
                'name': 'ramps',
                'kind': 'hinge',
                'parent': 'frame',
                'child': 'ramps',
                'at': [0.0, 0.80, -2.28],
                'axis': [1.0, 0.0, 0.0],
                'min_deg': -120.0,
                'max_deg': 0.0,
            },
        ],
        'control': [
            {
                'name': 'leg',
                'label': 'Landing jack',
                'kind': 'axis',
                'ends': ['raise', 'lower'],
            },
        ],
        'ram': [
            {
                'name': 'jack_ram',
                'joint': 'jack',
                'pump': 'hand',
                'ask': 'leg.value',
                'rate': 0.18,
            },
            {
                'name': 'ramps_ram',
                'joint': 'ramps',
                'pump': 'outlets',
                'rate_deg': 16.0,
                'relief': 48000,
                'yields': True,
                'inertia': 1200.0,
            },
        ],
        'panel': [
            {
                'name': 'panel_jack',
                'body': 'frame',
                'at': [0.42, 0.92, 2.98],
                'reach': 1.6,
                'controls': ['leg'],
            },
        ],
        'wheels': {
            'radius': TRAILER_RADIUS,
            'width': TRAILER_WIDTH,
            'rim_radius': 0.220,
            'mass': 58,
            'brake_torque': 6800,
            'tyre_freq': 5.4,
            'tyre_damping': 0.82,
            'friction': 1.25,
            'longitudinal_friction': 1.10,
            'lateral_friction': 0.92,
            'keyed': 0.16,
            'wear': 1,
            'tyre_pressure': 260,
            'shear_gain': 2.2,
            'compact_depth': 0.09,
            'rolling_resistance': 0.016,
            'color': [0.115, 0.12, 0.125],
        },
        'axle': [
            {'name': name, 'body': 'frame', 'mount': 'tyre', 'track': TRAILER_TRACK, 'y': TRAILER_RADIUS, 'z': z}
            for name, z in TRAILER_AXLES
        ],
        'bogie': [
            {'name': 'tandem', 'axles': ['front', 'rear'], 'pitch_max_deg': 5.0, 'rate': 0.65},
        ],
        'rings': {'length': 0.088, 'damping': 0.14, 'max_deg': 165, 'tug': 10},
        'recovery': [
            {'body': 'frame', 'side': 'left', 'at': [1.09, 0.955, z], 'drawn': False, 'ring': f'tie_l_{i}'}
            for i, z in enumerate((1.55, 0.15, -1.25))
        ] + [
            {'body': 'frame', 'side': 'right', 'at': [-1.09, 0.955, z], 'drawn': False, 'ring': f'tie_r_{i}'}
            for i, z in enumerate((1.55, 0.15, -1.25))
        ],
        'lamp': [
            {
                'part': 'body',
                'kind': kind,
                'at': [round(float(v), 6) for v in (x, y, z)],
                'aim': [0.0, -0.08, -1.0],
            }
            for kind, (x, y, z) in taillights.lamp_points(trailer=True)
        ] + [
            {'part': 'body', 'kind': 'marker', 'at': [1.09, 1.025, 1.72], 'aim': [1.0, 0.0, 0.0]},
            {'part': 'body', 'kind': 'marker', 'at': [-1.09, 1.025, 1.72], 'aim': [-1.0, 0.0, 0.0]},
            {'part': 'body', 'kind': 'marker', 'at': [1.09, 1.025, -1.25], 'aim': [1.0, 0.0, 0.0]},
            {'part': 'body', 'kind': 'marker', 'at': [-1.09, 1.025, -1.25], 'aim': [-1.0, 0.0, 0.0]},
        ],
    }


def trailer_rig_rows(spec) -> dict:
    """Return rig table entries for trailer_rig.toml (wheels, axles, bogie beams, ramp rams)."""
    _ = spec
    centers = trailer_centers()
    z_mid = 0.5 * (TRAILER_AXLES[0][1] + TRAILER_AXLES[1][1])
    return {
        'road_wheel': [{'part': name, 'wheel': i} for i, name in enumerate(centers)],
        'rigid_axle': [
            {'part': 'axle_f', 'wheels': [0, 1], 'frame': 0},
            {'part': 'axle_r', 'wheels': [2, 3], 'frame': 0},
        ],
        'beam': [
            {'part': 'bogie_r', 'frame': 0, 'at': [-0.46, TRAILER_RADIUS + 0.02, z_mid], 'axis': [1.0, 0.0, 0.0], 'angle': 0},
            {'part': 'bogie_l', 'frame': 0, 'at': [0.46, TRAILER_RADIUS + 0.02, z_mid], 'axis': [1.0, 0.0, 0.0], 'angle': 1},
        ],
        'pinned_ram': [
            {'barrel': 'ramp_cyl_l_barrel', 'rod': 'ramp_cyl_l_rod', 'frame': 0, 'up': 'y'},
            {'barrel': 'ramp_cyl_r_barrel', 'rod': 'ramp_cyl_r_rod', 'frame': 0, 'up': 'y'},
        ],
    }


def trailer_walk_hulls() -> list[tuple[float, float, float, float, float, float]]:
    """Walkable surfaces on the trailer flatbed, beavertail, tongue chest and drawbar."""
    return [
        (-1.02, 1.02, 0.99, 1.07, -1.58, 2.08),
        (-1.02, 1.02, 0.80, 0.96, -2.26, -1.58),
        (-0.38, 0.38, 0.78, 1.14, 2.26, 2.70),
        (-0.26, 0.26, 0.56, 0.72, 2.70, 3.45),
        (-1.02, 1.02, 0.58, 0.74, -2.34, -2.20),
        (-1.02, 1.02, 1.07, 1.40, 2.02, 2.12),
    ]
