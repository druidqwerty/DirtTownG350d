"""6th vehicle: G 350 d 6x6 Heavy Tipper (dq_g350d_tipper) geometry, config & rig.

Builds the 2-door W464 6x6 chassis-cab superstructure, steel ribbed soil-bearing
dump bed ([[container]], sells = true), gravity-swinging tailgate ([[tailgate]]),
4-stage telescopic chrome hydraulic hoist cylinder ([[telescope]]), flexible
hydraulic hoses ([[hose]]), tandem mudguards, BA06 taillights and HQ drop hitch.
"""
import numpy as np
from geometry import (
    Model, X, Y, Z, O,
    PAINT, FENDERS, BUMPERS, RACK, LAMP, BEACON,
)
import taillights

INK = '101419'
BLACK = '1a2025'
GRAPHITE = '2a3035'
STEEL = '505b62'
ZINC = '9fa9ac'
ALLOY = 'c5ccca'
CHROME = 'dde4e6'
AMBER_HI = 'e49b17'
RED_REF = 'bb2626'
LINER = '363c40'


def _stencil_plate(m: Model, text: str, p, front: float, width: float):
    glyphs = {
        'T': 'F444444', 'I': 'E44444E', 'P': 'E99E888', 'E': 'F88E88F',
        'R': 'E99EA99', '6': '788E996', 'X': '9966699', ' ': '0000000',
        'H': '999F999', 'A': '699F999', 'V': '9999966', 'Y': '9996444',
    }
    step = width / (len(text) * 5 + 3)
    p = np.asarray(p, dtype=float)
    m.box(BLACK, p, (width, step * 10, 0.021), 0.009)
    for j, letter in enumerate(text):
        bits_rows = glyphs.get(letter, '0000000')
        for i, bits in enumerate(bits_rows):
            for k in range(4):
                if int(bits, 16) & (8 >> k):
                    m.box(
                        'dce0d3',
                        p + X * (j * 5 + k - len(text) * 2.5 + 1) * step * front
                        + Y * (3 - i) * step + Z * 0.012 * front,
                        (step * 0.99, step * 0.99, 0.004),
                    )


def _tow_ring(m: Model, name: str, piv, face_sign: float):
    rpiv = np.asarray(piv, dtype=float)
    m.part(name, rpiv, 'body')
    m.cylinder(ZINC, rpiv, X, 0.013, 0.072, 12, 0.003)
    bow = [
        rpiv + np.array([0.028, 0.0, 0.0]),
        rpiv + np.array([0.034, -0.048, 0.0]),
        rpiv + np.array([0.024, -0.082, 0.0]),
        rpiv + np.array([0.0, -0.095, 0.0]),
        rpiv + np.array([-0.024, -0.082, 0.0]),
        rpiv + np.array([-0.034, -0.048, 0.0]),
        rpiv + np.array([-0.028, 0.0, 0.0]),
    ]
    m.tube(STEEL, bow, 0.012, 10)
    m.part(name + '_tip', rpiv - 0.095 * Y, name)
    m.part(name + '_hinge', rpiv + 0.10 * X, name)
    m.part(name + '_face', rpiv - 0.10 * face_sign * Z, name)
    m.active = 'body'


def _add_cab_roof_and_chassis(m: Model, dy: float, ext: float):
    """2-door W464 cab roof, low rack, beacon, work lamp, sub-frame, mudguards & rear hitch."""
    b, cyl, ring, tube, beam = m.box, m.cylinder, m.ring, m.tube, m.beam
    m.active = 'body'

    # 1. 2-door cab roof panel (Z = -0.25..+0.58)
    b(PAINT, (0.0, 1.993 + dy, 0.165), (1.717, 0.113, 0.850), 0.042)
    b(INK, (0.0, 1.967 + dy, 0.165), (1.758, 0.026, 0.880), 0.011)
    b(PAINT, (0.0, 2.037 + dy, 0.175), (1.595, 0.044, 0.720), 0.020)

    # Compact front cab light bar & rack
    for s in (-1, 1):
        for gz in (-0.16, 0.36):
            b(RACK, (s * 0.786, 2.066 + dy, gz), (0.085, 0.112, 0.100), 0.014)
            beam(STEEL, (s * 0.855, 1.973 + dy, gz), (s * 0.780, 2.116 + dy, gz), 0.068, 0.024, side=Z)
        b(RACK, (s * 0.796, 2.118 + dy, 0.145), (0.060, 0.065, 0.860), 0.012)
    for gz in (-0.16, 0.12, 0.40, 0.56):
        b(RACK, (0.0, 2.128 + dy, gz), (1.600, 0.044, 0.082), 0.008)
    b(RACK, (0.0, 2.164 + dy, 0.584), (1.635, 0.086, 0.048), 0.012)
    _stencil_plate(m, 'TIPPER 6X6', (0.0, 2.160 + dy, 0.615), 1.0, 0.64)

    for s in (-1, 1):
        b(BLACK, (s * 0.56, 2.172 + dy, 0.590), (0.26, 0.058, 0.058), 0.010)
        b((LAMP, 'f5f8ff'), (s * 0.56, 2.172 + dy, 0.621), (0.22, 0.038, 0.010), 0.003)

    # Amber roof beacon (aligned with [warning_light] at [0.0, 2.25 + dy, 0.18])
    bx, by, bz = 0.0, 2.25 + dy, 0.18
    b(RACK, (bx, 2.148 + dy, bz), (0.22, 0.024, 0.20), 0.006)
    cyl(BLACK, (bx, 2.182 + dy, bz), Y, 0.078, 0.048, 24, 0.006)
    cyl(STEEL, (bx, 2.208 + dy, bz), Y, 0.072, 0.014, 24, 0.003)
    cyl(BEACON, (bx, by, bz), Y, 0.066, 0.086, 28, 0.018)
    cyl(INK, (bx, by + 0.045, bz), Y, 0.052, 0.010, 20, 0.003)
    ring(STEEL, (bx, by + 0.010, bz), Y, 0.074, 0.004, 24, 6)

    # 2. Heavy tipper steel sub-frame rails (Z = -3.42..-0.34, Y = 0.88..1.16 + dy)
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.465, 1.00 + dy, -1.88), (0.120, 0.210, 3.08), 0.014)
        # Rear hinge pillow blocks at Z = -3.40, Y = 1.18 + dy
        b(STEEL, (s * 0.465, 1.16 + dy, -3.40), (0.145, 0.140, 0.180), 0.012)
        cyl(ALLOY, (s * 0.465, 1.18 + dy, -3.40), X, 0.036, 0.200, 16, 0.004)
    # Crossmembers & lower telescopic hoist cradle strictly AHEAD of dump bed at [0.0, 0.70 + dy, -0.48]
    for cz in (-0.48, -1.42, -2.28, -3.38):
        b(GRAPHITE, (0.0, 0.94 + dy, cz), (0.86, 0.14, 0.14), 0.012)
    b(STEEL, (0.0, 0.72 + dy, -0.48), (0.84, 0.12, 0.20), 0.012)
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.11, 0.74 + dy, -0.48), (0.035, 0.14, 0.16), 0.006)
    cyl(ALLOY, (0.0, 0.70 + dy, -0.48), X, 0.028, 0.26, 14, 0.003)
    # Right-side hydraulic oil tank & battery pack ahead of middle axle (X = -0.66..-0.88, Z = -0.82..-0.38)
    b(GRAPHITE, (-0.75, 0.88 + dy, -0.60), (0.28, 0.28, 0.46), 0.016)
    cyl(STEEL, (-0.75, 1.035 + dy, -0.56), Y, 0.028, 0.036, 12, 0.004)
    b(STEEL, (-0.895, 0.88 + dy, -0.60), (0.012, 0.16, 0.035), 0.003)

    # 3. Tandem tyre mudguards (bottom at Y = 1.045 + dy = 1.215 m -> +9 cm clear of 1.127 m max bump+pitch)
    for s in (-1, 1):
        mx = s * 0.895
        b(FENDERS, (mx, 1.065 + dy, -2.015), (0.410, 0.040, 2.280), 0.012)
        beam(FENDERS, (mx, 1.060 + dy, -0.885), (mx, 0.790 + dy, -0.765), 0.410, 0.036, side=X, r=0.010)
        beam(FENDERS, (mx, 1.060 + dy, -3.145), (mx, 0.790 + dy, -3.265), 0.410, 0.036, side=X, r=0.010)
        b(INK, (mx, 0.620 + dy, -3.285), (0.370, 0.340, 0.016), 0.004)
        for sz in (-1.18, -2.015, -2.85):
            tube(STEEL, [(s * 0.51, 0.90 + dy, sz), (s * 0.88, 1.045 + dy, sz)], 0.018, 10)

    # 4. Rear steel bumper, BA06 taillights, tow rings & HQ drop hitch (pin at Y = 0.595 m!)
    z_rear = -ext
    b(BUMPERS, (0.0, 0.61 + dy, -2.275 + z_rear), (1.864, 0.215, 0.176), 0.032)
    b(STEEL, (0.0, 0.712 + dy, -2.285 + z_rear), (1.820, 0.030, 0.175), 0.009)
    # Fixed light pockets: sink the BA06 gaskets 6 mm into the backing.
    # Tie each pocket to the bumper step and the chassis rail, never the tipping bed.
    for s in (-1, 1):
        b(BUMPERS, (s * 0.704, 0.820 + dy, -2.216 + z_rear), (0.372, 0.214, 0.120), 0.014)
        b(GRAPHITE, (s * 0.516, 0.836 + dy, -2.201 + z_rear), (0.104, 0.248, 0.088), 0.009)
        for x in (0.540, 0.868):
            cyl(ZINC, (s * x, 0.840 + dy, -2.277 + z_rear), Z, 0.008, 0.010, 6)
        b(BUMPERS, (s * 0.899, 0.633 + dy, -2.264 + z_rear), (0.148, 0.245, 0.244), 0.023)
        b(GRAPHITE, (s * 0.35, 0.55 + dy, -2.341 + z_rear), (0.103, 0.083, 0.094), 0.018)
        _tow_ring(m, 'tow_ring_back_l' if s == 1 else 'tow_ring_back_r',
                  (s * 0.35, 0.542 + dy, -2.378 + z_rear), -1.0)
        for ry in (0.558, 0.665):
            cyl(STEEL, (s * 0.778, ry + dy, -2.364 + z_rear), Z, 0.013, 0.013, 6)

    prev_off = m.offset.copy()
    m.offset = Y * dy + Z * z_rear
    taillights.add_lights(m)
    m.offset = prev_off

    # Drop hitch bringing drawbar pin down to stock Y = 0.595 m at Z = -3.755 m
    b(BLACK, (0.0, 0.553 + dy, -2.358 + z_rear), (0.186, 0.120, 0.220), 0.017)
    b(STEEL, (0.0, 0.568 + dy * 0.5, -2.436 + z_rear), (0.137, 0.139 + dy, 0.079), 0.013)
    for s in (-1, 1):
        beam(BLACK, (s * 0.185, 0.572 + dy, -2.355 + z_rear),
             (s * 0.061, 0.547, -2.436 + z_rear), 0.040, 0.045, side=Y, r=0.008)
    b(BLACK, (0.0, 0.544, -2.481 + z_rear), (0.165, 0.103, 0.140), 0.011)
    b(STEEL, (0.0, 0.592, -2.469 + z_rear), (0.138, 0.155, 0.072), 0.012)
    for j in (-1, 1):
        b(GRAPHITE, (0.0, 0.595 + j * 0.068, -2.545 + z_rear), (0.176, 0.024, 0.184), 0.011)
        cyl(STEEL, (0.0, 0.595 + j * 0.068, -2.575 + z_rear), Y, 0.059, 0.026, 18)
    cyl('a0a8a8', (0.0, 0.595, -2.575 + z_rear), Y, 0.021, 0.203, 16)
    cyl('d0a050', (0.0, 0.698, -2.575 + z_rear), Y, 0.036, 0.019, 8)


def _add_tipper_bed_and_hoist(m: Model, dy: float):
    """Articulated steel ribbed dump body ('bed'), swinging 'tailgate', and 4-stage 'tip_*' hoist."""
    b, cyl, beam = m.box, m.cylinder, m.beam

    # 1. 'bed' (root, parent=None) pivoted at rear hinge [0.0, 1.18 + dy, -3.40]
    bed_piv = np.array([0.0, 1.18 + dy, -3.40])
    m.part('bed', bed_piv, None)
    # Twin longitudinal bed sub-runners + rear hinge ears (bed body spans Z = -3.48..-0.72)
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.465, 1.185 + dy, -2.08), (0.105, 0.095, 2.70), 0.010)
        b(STEEL, (s * 0.465, 1.18 + dy, -3.40), (0.115, 0.110, 0.140), 0.010)
    # Cross-ribs beneath floor
    for cz in np.linspace(-3.30, -0.80, 7):
        b(GRAPHITE, (0.0, 1.190 + dy, float(cz)), (1.76, 0.065, 0.075), 0.008)
    # Main steel wear-liner floor (Y = 1.21..1.25 + dy, Z = -3.48..-0.72) + subtle rear discharge lip rise
    b(LINER, (0.0, 1.230 + dy, -1.82), (1.74, 0.044, 2.20), 0.008)
    beam(LINER, (0.0, 1.230 + dy, -2.90), (0.0, 1.285 + dy, -3.50), 1.74, 0.046, side=X, r=0.008)
    # Left & right heavy ribbed painted steel side walls (Y = 1.24..1.98 + dy, |X| = 0.87..0.94)
    for s in (-1, 1):
        # Inner wear plate & outer painted skin
        b(LINER, (s * 0.875, 1.610 + dy, -2.09), (0.028, 0.740, 2.76), 0.006)
        b(PAINT, (s * 0.910, 1.610 + dy, -2.09), (0.046, 0.740, 2.78), 0.012)
        # Top heavy box-section rail & lower rub rail
        b(PAINT, (s * 0.915, 1.985 + dy, -2.09), (0.090, 0.065, 2.80), 0.012)
        b(BUMPERS, (s * 0.920, 1.245 + dy, -2.09), (0.085, 0.065, 2.80), 0.010)
        # Vertical external structural side stakes (6 per side)
        for sz in np.linspace(-3.36, -0.78, 6):
            b(PAINT, (s * 0.942, 1.615 + dy, float(sz)), (0.042, 0.720, 0.072), 0.008)
        # Amber side reflectors along lower sill
        for rz in (-0.98, -2.05, -3.08):
            b((BEACON, AMBER_HI), (s * 0.966, 1.255 + dy, rz), (0.008, 0.034, 0.095), 0.002)
        # Rear corner stanchions holding tailgate hinge pins at [+-0.915, 1.96 + dy, -3.44]
        b(GRAPHITE, (s * 0.915, 1.66 + dy, -3.44), (0.090, 0.72, 0.095), 0.010)
        cyl(ALLOY, (s * 0.915, 1.96 + dy, -3.44), X, 0.022, 0.130, 12, 0.003)
    # Front headboard + slanted cab-guard canopy (Z = -0.72..-0.10, Y = 1.24..2.14 + dy)
    b(PAINT, (0.0, 1.660 + dy, -0.72), (1.86, 0.84, 0.065), 0.014)
    b(LINER, (0.0, 1.640 + dy, -0.755), (1.76, 0.78, 0.025), 0.006)
    for hx in (-0.52, 0.0, 0.52):
        b(GRAPHITE, (hx, 1.66 + dy, -0.68), (0.065, 0.80, 0.045), 0.008)
    # Forward cab-guard canopy overhanging hoist doghouse & cab rear edge cleanly above Y = 2.08 + dy
    beam(PAINT, (0.0, 2.075 + dy, -0.72), (0.0, 2.135 + dy, -0.10), 1.82, 0.055, side=X, r=0.012)
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.86, 2.08 + dy, -0.41), (0.055, 0.095, 0.64), 0.008)
    # Exterior forward telescopic hoist trunnion bracket mounted strictly IN FRONT OF headboard at [0.0, 1.56 + dy, -0.52]
    b(GRAPHITE, (0.0, 1.62 + dy, -0.61), (0.30, 0.24, 0.20), 0.012)
    for s in (-1, 1):
        beam(STEEL, (s * 0.125, 1.84 + dy, -0.69), (s * 0.125, 1.56 + dy, -0.52), 0.036, 0.095, side=X, r=0.006)
    cyl(ALLOY, (0.0, 1.56 + dy, -0.52), X, 0.026, 0.30, 14, 0.003)

    # 2. 'tailgate' (root, parent=None) at top hinge pivot [0.0, 1.96 + dy, -3.44]
    tg_piv = np.array([0.0, 1.96 + dy, -3.44])
    m.part('tailgate', tg_piv, None)
    # Main ribbed tailgate slab spanning X = -0.86..+0.86, Y = 1.30..1.98 + dy, Z = -3.50
    b(PAINT, (0.0, 1.640 + dy, -3.50), (1.72, 0.680, 0.052), 0.012)
    b(LINER, (0.0, 1.640 + dy, -3.472), (1.68, 0.640, 0.018), 0.005)
    # Horizontal reinforcing beams & vertical ribs on rear face
    for ry in (1.34, 1.64, 1.94):
        b(GRAPHITE, (0.0, ry + dy, -3.532), (1.72, 0.058, 0.032), 0.006)
    for rx in (-0.78, -0.28, 0.28, 0.78):
        b(GRAPHITE, (rx, 1.64 + dy, -3.528), (0.050, 0.64, 0.028), 0.005)
    # Upper swing arms connecting tailgate top to pivot pins at Z = -3.44
    for s in (-1, 1):
        b(STEEL, (s * 0.88, 1.96 + dy, -3.475), (0.036, 0.072, 0.110), 0.006)
        b(RED_REF, (s * 0.62, 1.35 + dy, -3.550), (0.28, 0.042, 0.008), 0.002)

    # 3. 4-stage telescopic chrome hoist cylinder (root parts drawn along local +Z for [[telescope]])
    # Stage length = 0.861 m (rest pin-to-pin [0, 0.70+dy, -0.48] -> [0, 1.56+dy, -0.52]; clears bed floor +4..20 cm across 0..52 deg).
    hoist_base = np.array([0.0, 0.70 + dy, -0.48])
    stages = (
        ('tip_barrel', GRAPHITE, 0.070, 0.84),
        ('tip_stage2', CHROME, 0.056, 0.82),
        ('tip_stage1', CHROME, 0.044, 0.80),
        ('tip_plunger', ALLOY, 0.034, 0.82),
    )
    for pname, col, rad, slen in stages:
        m.part(pname, hoist_base, None)
        cyl(col, hoist_base + Z * (slen * 0.5), Z, rad, slen, 18, 0.005)
        cyl(STEEL, hoist_base + Z * (slen - 0.025), Z, rad + 0.006, 0.042, 18, 0.004)
        if pname == 'tip_barrel':
            cyl(STEEL, hoist_base, X, 0.040, 0.18, 14, 0.004)
        if pname == 'tip_plunger':
            cyl(STEEL, hoist_base + Z * slen, X, 0.032, 0.14, 14, 0.004)

    m.active = 'body'


def add_tipper_superstructure(m: Model, spec):
    """Build full G 350 d 6x6 Heavy Tipper superstructure, bed, tailgate and telescopic hoist."""
    dy = float(spec.lift)
    ext = float(spec.extension)
    m.offset = O
    m.active = 'body'
    _add_cab_roof_and_chassis(m, dy, ext)
    _add_tipper_bed_and_hoist(m, dy)
    m.offset = O
    m.active = 'body'
    return 'body'


def _tipper_frame_shapes(spec) -> list[dict]:
    dy = float(spec.lift)
    ext = float(spec.extension)

    def box(size, at, radius=0.018, pitch=0.0):
        x, y, z = at
        res = {'box': list(size), 'at': [x, round(y + dy, 6), z], 'radius': radius}
        if pitch:
            res['rot_deg'] = [pitch, 0.0, 0.0]
        return res

    return [
        # Main ladder frame rail core
        box((0.524, 0.124, 1.57 + ext / 2.0), (0.0, 0.475, -0.18 - ext / 2.0), 0.039),
        # 2-door cab lower & upper hull
        box((0.850, 0.348, 0.560), (0.0, 0.885, 0.260), 0.035),
        box((0.846, 0.145, 0.651), (0.0, 1.110, 1.453), 0.018),
        box((0.837, 0.368, 0.460), (0.0, 1.633, 0.160), 0.022),
        box((0.790, 0.036, 0.420), (0.0, 2.075, 0.180), 0.018),
        # Sloping front skid & bumper
        box((0.488, 0.072, 0.471), (0.0, 0.512, 1.758), 0.031, -12.5),
        box((0.882, 0.193, 0.130), (0.0, 0.772, 2.058), 0.043),
        box((0.333, 0.092, 0.105), (0.0, 0.545, 2.155), 0.042, -14.0),
        # Tipper rear sub-frame rails (clears rear tyres & HQ hitch pin at Y = 0.595)
        box((0.520, 0.110, 1.500), (0.0, 1.000, -1.880), 0.020),
        # Rear bumper (clears HQ hitch pin at Z = -3.755)
        box((0.905, 0.121, 0.140), (0.0, 0.631, -2.206 - ext), 0.031),
    ]


def tipper_vehicle_patch(d: dict, spec) -> dict:
    """Patch a fleet.vehicle() dictionary for G 350 d 6x6 Heavy Tipper (dq_g350d_tipper)."""
    dy = float(spec.lift)

    # 1. Model frames: 0=frame, 1=bed, 2=tailgate, 3=hoist base on frame, 4=hoist top on bed
    d['model']['frames'] = [
        {'body': 'frame'},
        {'body': 'bed'},
        {'tailgate': 'tailgate'},
        {'body': 'frame', 'at': [0.0, round(0.70 + dy, 6), -0.48]},
        {'body': 'bed', 'at': [0.0, round(1.56 + dy, 6), -0.52]},
    ]

    # 2. Frame hull, grain blocking, and 2-door passenger seat
    frame = d['body'][0]
    frame['shape'] = _tipper_frame_shapes(spec)
    frame['hull'] = True
    frame['grains'] = True

    if 'passenger_seat' in d:
        front_passengers = [p for p in d['passenger_seat'] if p['at'][2] > -0.20]
        if front_passengers:
            d['passenger_seat'] = front_passengers

    # 3. Movable soil-carrying dump bed body
    d['body'].append({
        'name': 'bed',
        'part': 'bed',
        'origin': [0.0, round(1.18 + dy, 6), -3.40],
        'mass': 680.0,
        'bears': True,
        'grains': True,
        'inertia': 'shapes',
        'shape': [
            {
                'hopper': {
                    'floor_half_width': 0.84,
                    'rail_half_width': 0.90,
                    'floor_y': round(1.24 + dy, 6),
                    'knee_y': round(1.32 + dy, 6),
                    'rail_y': round(1.98 + dy, 6),
                    'front_z': -0.76,
                    'chute_z': -2.92,
                    'lip_z': -3.50,
                    'lip_rise': 0.06,
                    'front_lean_deg': 0.0,
                    'thickness': 0.06,
                },
            },
            # Front headboard + cab protector backing (clears cab roof hull cleanly)
            {'box': [0.92, 0.42, 0.045], 'at': [0.0, round(1.66 + dy, 6), -0.72]},
            {'box': [0.91, 0.025, 0.30], 'at': [0.0, round(2.155 + dy, 6), -0.41]},
            # Side backing ribs & sub-floor rails
            {'box': [0.035, 0.37, 1.39], 'at': [0.915, round(1.61 + dy, 6), -2.09]},
            {'box': [0.035, 0.37, 1.39], 'at': [-0.915, round(1.61 + dy, 6), -2.09]},
            {'box': [0.55, 0.05, 1.34], 'at': [0.0, round(1.19 + dy, 6), -2.08]},
        ],
    })

    # 4. Rear tipper hinge joint (0..52 deg around -X lifts front of bed UP, dumps out rear -Z)
    d['joint'] = [
        {
            'name': 'tip',
            'kind': 'hinge',
            'parent': 'frame',
            'child': 'bed',
            'at': [0.0, round(1.18 + dy, 6), -3.40],
            'axis': [-1.0, 0.0, 0.0],
            'min_deg': 0.0,
            'max_deg': 52.0,
        },
    ]

    # 5. Hydraulic pump & tip ram with live soil container load feedback
    d['pump'] = [{'name': 'hydraulics', 'engine': 'diesel'}]
    d['ram'] = [
        {
            'name': 'tip_ram',
            'joint': 'tip',
            'pump': 'hydraulics',
            'ask': 'tip.value',
            'rise_s': 0.16,
            'rate_deg': 8.5,
            'relief': 240000,
            'inertia': 4200.0,
            'load': {'container': 'bed', 'reach': 1.65},
        },
    ]

    # 6. Native soil container (sells = true!) + swinging removable tailgate
    d['container'] = [
        {
            'name': 'bed',
            'body': 'bed',
            'crown': 0.42,
            'load_rise': 0.30,
            'metal': True,
            'tip': 'tip',
            'sells': True,
        },
    ]
    d['tailgate'] = [
        {
            'name': 'tailgate',
            'container': 'bed',
            'pivot': [0.0, round(1.96 + dy, 6), -3.44],
            'foot': [0.0, round(1.30 + dy, 6), -3.50],
            'bend': [0.0, round(1.56 + dy, 6), -3.50],
            'top': [0.0, round(1.96 + dy, 6), -3.50],
            'half_width': 0.88,
            'thickness': 0.05,
            'open_deg': 3.5,
            'chain_eye': [0.95, round(1.94 + dy, 6), -3.12],
            'chain_slack': 0.015,
            'chain_anchor': {'body': 'frame', 'at': [0.95, round(1.02 + dy, 6), -3.12]},
            'removable': True,
            'part': 'tailgate',
        },
    ]

    # 7. Controls (Up / Down tips bed; zero collision with X / Z trailer outlet or O/H/V/G doors)
    ctrl_by_name = {c['name']: c for c in d['control']}
    if 'door_rear_open' in ctrl_by_name:
        ctrl_by_name['door_rear_open']['label'] = 'Tool locker'
    if 'tip' not in ctrl_by_name:
        d['control'].append({
            'name': 'tip',
            'label': 'Tip bed',
            'kind': 'axis',
            'ends': ['lower', 'raise'],
            'key': 'Up / Down',
            'pad': 'LB + RS y',
        })

    # 8. Four walk-up external panels (hood, left/right cab doors, left tipper & tool locker panel)
    d['panel'] = [
        {
            'name': 'panel_hood',
            'body': 'frame',
            'at': [0.0, round(1.24 + dy, 6), 2.15],
            'reach': 1.4,
            'controls': ['hood_open'],
        },
        {
            'name': 'panel_door_l',
            'body': 'frame',
            'at': [0.95, round(1.12 + dy, 6), 0.10],
            'reach': 1.3,
            'controls': ['door_l_open'],
        },
        {
            'name': 'panel_door_r',
            'body': 'frame',
            'at': [-0.95, round(1.12 + dy, 6), 0.10],
            'reach': 1.3,
            'controls': ['door_r_open'],
        },
        {
            'name': 'panel_tip_l',
            'body': 'frame',
            'at': [0.98, round(1.05 + dy, 6), -0.62],
            'reach': 1.5,
            'controls': ['tip', 'door_rear_open'],
        },
    ]

    # 9. Warning light position on 2-door cab roof + chase camera focus tracking bed
    d['warning_light'] = {'part': 'body', 'at': [0.0, round(2.25 + dy, 6), 0.18]}
    d['seat'][0]['chase_focus'] = {
        'body': 'frame',
        'at': [0.0, round(1.10 + dy, 6), -0.75],
        'toward': {'body': 'bed', 'at': [0.0, round(1.70 + dy, 6), -1.80], 'share': 0.15},
    }

    # 10. Flexible hydraulic hoses from frame hydraulic tank to telescopic hoist base
    d['hose_look'] = {
        'pitch': 0.042,
        'gap': 0.24,
        'handle': 0.55,
        'color': [0.062, 0.066, 0.072],
        'guard_color': [0.165, 0.175, 0.190],
    }
    d['hose'] = [
        {
            'from': 'body', 'at': [-0.58, round(0.84 + dy, 6), -0.52], 'out': [1.0, -0.15, 0.0],
            'to': 'tip_barrel', 'to_at': [-0.07, 0.0, 0.12], 'to_out': [-1.0, 0.0, 0.2],
            'length': 0.68, 'radius': 0.011, 'guard': True,
        },
        {
            'from': 'body', 'at': [-0.58, round(0.90 + dy, 6), -0.60], 'out': [1.0, -0.10, 0.0],
            'to': 'tip_barrel', 'to_at': [-0.07, 0.0, 0.24], 'to_out': [-1.0, 0.0, -0.1],
            'length': 0.72, 'radius': 0.011, 'guard': True,
        },
    ]

    # 11. Native dump-bed acoustics (bed_voice + pump_voice + jolt_voice sharing klonk_pitch/bang_from/bang_hard)
    d['bed_voice'] = [
        {
            'container': 'bed',
            'bed_down': ['g350d_jolt_2.wav', 'g350d_jolt_1.wav'],
            'bed_up': ['g350d_jolt_1.wav'],
            'bed_down_gain': 0.48,
            'bed_from': 0.12,
            'bed_up_gain': 0.42,
            'hydraulic_raise': 'g350d_hyd_raise.wav',
            'hydraulic_lower': 'g350d_hyd_lower.wav',
            'hydraulic_gain': 0.16,
            'plate_gain': 0.46,
            'plate_hz': 115,
            'plate_top_hz': 3800,
            'plate_modes': 14,
            'plate_decay_s': 0.55,
            'plate_cover_m': 0.08,
            'land_full_kg_s': 130,
            'plate_delay_s': 0.40,
            'bed_sounds': {
                'sand': 'sand_bed',
                'gravel': 'rockmix_bed',
                'moraine': 'rockmix_bed',
                'rusty_ore': 'rockmix_bed',
                'blue_ore_2': 'rockmix_bed',
                'rusty_ore_2': 'rockmix_bed',
                'quartz_gravel': 'rockmix_bed',
            },
            'klonk_pitch': 0.2,
            'bang_from': 0.2,
            'bang_hard': 1.5,
        },
    ]
    d['pump_voice'] = [
        {
            'pump': 'hydraulics',
            'whine': False,
            'relief': {'file': 'g350d_hyd_relief.wav', 'gain': 0.25, 'pitch': 1.0},
        },
    ]
    d['jolt_voice'] = [
        {
            'bodies': ['frame', 'bed'],
            'jolt_klonks': ['g350d_jolt_1.wav', 'g350d_jolt_2.wav'],
            'jolt_gain': 0.72,
            'jolt_from': 0.25,
            'jolt_hard': 0.60,
            'crash_from': 1.3,
            'crash_hard': 2.2,
            'crash_gain': 0.60,
            'land_from': 0.45,
            'land_hard': 1.1,
            'land_rattle_s': 0.12,
            'klonk_pitch': 0.2,
            'bang_from': 0.2,
            'bang_hard': 1.5,
        },
    ]
    return d


def tipper_rig_rows(spec) -> dict:
    """Return rig table entries for tipper_rig.toml (4-stage [[telescope]] + [[posed]] tailgate)."""
    _ = spec
    return {
        'telescope': [
            {
                'parts': ['tip_barrel', 'tip_stage2', 'tip_stage1', 'tip_plunger'],
                'from': 3,
                'to': 4,
                'stage_len': 0.861,
            },
        ],
        'posed': [
            {
                'part': 'tailgate',
                'frame': 2,
                'hide': 0,
            },
        ],
    }
