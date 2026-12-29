"""G 350 d 6x6 | Recovery Crane (dq_g350d_crane) geometry, vehicle config and rig.

Authored from scratch in Dirt Town coordinates (X left, Y up, Z forward, metres).
Integrates with geometry.py multi-paint/material slots (PAINT, FENDERS, BUMPERS,
RACK, RIMS, GLASS, LAMP, BEACON, MIRROR), taillights.py BA06 rear optics, and
crane_step.luau hydraulic / outrigger / hook-load controller.
"""
from math import cos, pi, sin
import numpy as np

from geometry import (
    Model, X, Y, Z, O, unit, basis,
    PAINT, FENDERS, BUMPERS, RACK, RIMS, GLASS, LAMP, BEACON, MIRROR,
)
import taillights


# Surface palette (non-paintable structural / safety accents -> slot 10)
INK = '101419'
BLACK = '1a2025'
GRAPHITE = '2a3035'
STEEL = '505b62'
ZINC = '9fa9ac'
ALLOY = 'c5ccca'
DECK_PLATE = '343a40'
AMBER_HI = 'e8a41e'
AMBER_DARK = 'c47e14'
HOOK_RED = 'c82428'
HAZARD_BLK = '1c2024'
CABLE_COL = '687278'
HOSE_BLK = '161a1e'

# Stencil glyphs for roof rack badge ("RECOVERY 6X6")
_GLYPHS = {
    'R': 'E99EA99', 'E': 'F88E88F', 'C': '7888887', 'O': '6999996',
    'V': '9999966', 'Y': '9996444', '6': '788E996', 'X': '9966699',
    ' ': '0000000',
}


def _stencil_plate(m, text, center, width, facing=1):
    """Compact procedural stencil badge on the cab roof rack."""
    b = m.box
    step = width / (len(text) * 5 + 3)
    p = np.asarray(center, dtype=np.float64)
    b(BLACK, p, (width, step * 10.0, 0.020), 0.008)
    for j, ch in enumerate(text):
        for i, bits in enumerate(_GLYPHS[ch]):
            row_val = int(bits, 16)
            for k in range(4):
                if row_val & (8 >> k):
                    px = (j * 5 + k - len(text) * 2.5 + 1.0) * step * facing
                    py = (3.0 - i) * step
                    b('dce0d3', p + X * px + Y * py + Z * (0.011 * facing),
                      (step * 0.96, step * 0.96, 0.004))


def _hazard_stripes(m, center, size_x, size_y, size_z, count=4, face_axis='z', sign=-1):
    """Alternating yellow/black high-visibility warning stripes."""
    b = m.box
    cx, cy, cz = center
    if face_axis == 'z':
        band_w = size_x / count
        for i in range(count):
            col = AMBER_HI if i % 2 == 0 else HAZARD_BLK
            x = cx - size_x * 0.5 + (i + 0.5) * band_w
            b(col, (x, cy, cz + sign * (size_z * 0.5 + 0.003)),
              (band_w * 0.96, size_y * 0.86, 0.006))
    else:
        band_w = size_z / count
        for i in range(count):
            col = AMBER_HI if i % 2 == 0 else HAZARD_BLK
            z = cz - size_z * 0.5 + (i + 0.5) * band_w
            b(col, (cx + sign * (size_x * 0.5 + 0.003), cy, z),
              (0.006, size_y * 0.86, band_w * 0.96))


def _add_cab_bulkhead_and_roof(m, dy):
    """2-door cab rear bulkhead with protected crane-view glass, short cab rack, beacon & work lamp."""
    b, cyl, ring, tube, beam = m.box, m.cylinder, m.ring, m.tube, m.beam

    # 2-door cab exterior rear bulkhead skin behind interior.py's inner wall (Z = -0.268)
    b(PAINT, (0.0, 0.90 + dy, -0.264), (1.69, 0.72, 0.028), 0.010)
    b(PAINT, (0.0, 1.91 + dy, -0.264), (1.69, 0.14, 0.028), 0.010)
    for s in (-1, 1):
        b(PAINT, (s * 0.720, 1.56 + dy, -0.264), (0.25, 0.62, 0.028), 0.010)
        b(BLACK, (s * 0.855, 1.088 + dy, -0.242), (0.036, 0.053, 0.068), 0.008)
    # Cab roof cap over 2-door cab (Z = -0.22..+0.56)
    b(PAINT, (0.0, 1.993 + dy, 0.17), (1.715, 0.110, 0.84), 0.036)
    b(INK, (0.0, 1.967 + dy, 0.17), (1.752, 0.026, 0.86), 0.010)
    b(PAINT, (0.0, 2.036 + dy, 0.17), (1.590, 0.042, 0.76), 0.018)

    # Rear crane-observation window (GLASS slot 5, aligned with interior.py opening)
    win = [
        (-0.585, 1.295 + dy, -0.272),
        (0.585, 1.295 + dy, -0.272),
        (0.585, 1.825 + dy, -0.272),
        (-0.585, 1.825 + dy, -0.272),
    ]
    m.face(GLASS, win, -Z)
    tube(INK, win + [win[0]], 0.016, 8)

    # Protective steel headache-rack mesh guard behind cab window
    guard_z = -0.308
    for s in (-1, 1):
        b(RACK, (s * 0.61, 1.56 + dy, guard_z), (0.034, 0.58, 0.030), 0.006)
        b(STEEL, (s * 0.61, 1.28 + dy, -0.282), (0.042, 0.032, 0.058), 0.005)
        b(STEEL, (s * 0.61, 1.84 + dy, -0.282), (0.042, 0.032, 0.058), 0.005)
    for y_bar in (1.29, 1.425, 1.56, 1.695, 1.83):
        b(RACK, (0.0, y_bar + dy, guard_z), (1.24, 0.018, 0.018), 0.004)
    for x_bar in (-0.42, -0.21, 0.0, 0.21, 0.42):
        b(STEEL, (x_bar, 1.56 + dy, guard_z), (0.014, 0.54, 0.014), 0.003)

    # Short expedition roof rack over 2-door cab (Z = -0.20..0.55, RACK paintable zone)
    for s in (-1, 1):
        for z_ft in (-0.16, 0.48):
            b(RACK, (s * 0.785, 2.065 + dy, z_ft), (0.080, 0.105, 0.095), 0.012)
            beam(STEEL, (s * 0.850, 1.975 + dy, z_ft), (s * 0.780, 2.112 + dy, z_ft),
                 0.065, 0.022, side=Z)
        b(RACK, (s * 0.796, 2.112 + dy, 0.175), (0.060, 0.064, 0.79), 0.012)
        b(RACK, (s * 0.806, 2.168 + dy, 0.175), (0.036, 0.060, 0.79), 0.009)
    for z_slat in np.linspace(-0.18, 0.52, 6):
        b(RACK, (0.0, 2.120 + dy, float(z_slat)), (1.59, 0.040, 0.092), 0.007)
    b(RACK, (0.0, 2.158 + dy, 0.555), (1.63, 0.078, 0.044), 0.011)
    b(RACK, (0.0, 2.158 + dy, -0.205), (1.63, 0.078, 0.044), 0.011)

    # Front stencil plate "RECOVERY 6X6" + slim LED roof light bar (LAMP slot 6)
    _stencil_plate(m, 'RECOVERY 6X6', (0.0, 2.158 + dy, 0.585), 0.68, facing=1)
    for s in (-1, 1):
        b(BLACK, (s * 0.56, 2.170 + dy, 0.578), (0.34, 0.056, 0.056), 0.010)
        b((LAMP, 'f5f8ff'), (s * 0.56, 2.170 + dy, 0.608), (0.30, 0.036, 0.010), 0.003)

    # Compact amber roof warning beacon (BEACON slot 7) at [0.0, 2.25 + dy, 0.18]
    bx, by, bz = 0.0, 2.25 + dy, 0.18
    b(RACK, (bx, 2.145 + dy, bz), (0.24, 0.026, 0.22), 0.006)
    cyl(BLACK, (bx, 2.182 + dy, bz), Y, 0.080, 0.048, 24, 0.006)
    cyl(STEEL, (bx, 2.208 + dy, bz), Y, 0.074, 0.014, 24, 0.003)
    cyl(BEACON, (bx, by, bz), Y, 0.068, 0.088, 28, 0.018)
    cyl(INK, (bx, by + 0.046, bz), Y, 0.054, 0.010, 20, 0.003)
    ring(STEEL, (bx, by + 0.010, bz), Y, 0.076, 0.004, 24, 6)

    # Rear work floodlight (LAMP slot 6) on crossbeam behind cab illuminating KMU & HQ hitch
    wx, wy, wz = 0.0, 2.06 + dy, -0.285
    b(STEEL, (wx, wy + 0.042, -0.245), (0.14, 0.024, 0.075), 0.005)
    b(BLACK, (wx, wy, wz + 0.022), (0.22, 0.086, 0.062), 0.012)
    b(GRAPHITE, (wx, wy, wz - 0.004), (0.195, 0.068, 0.018), 0.005)
    b((LAMP, 'fff6e4'), (wx, wy, wz - 0.014), (0.178, 0.054, 0.010), 0.003)
    # Side marker work pods on rear rack corners
    for s in (-1, 1):
        b(BLACK, (s * 0.68, 2.155 + dy, -0.235), (0.11, 0.060, 0.055), 0.008)
        b((LAMP, 'fff4dc'), (s * 0.68, 2.155 + dy, -0.264), (0.088, 0.040, 0.008), 0.002)


def _add_subframe_and_deck(m, dy, ext):
    """Heavy KMU subframe, outrigger crossbox, external valve boxes, [deck], bumper & HQ hitch."""
    b, cyl, ring, tube, beam = m.box, m.cylinder, m.ring, m.tube, m.beam

    # Twin reinforced longitudinal KMU subframe rails atop chassis frame
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.465, 0.72 + dy, -1.86), (0.140, 0.24, 3.14), 0.012)
        b(STEEL, (s * 0.465, 0.845 + dy, -1.86), (0.155, 0.022, 3.12), 0.005)
        # Shear plates tying subframe down to main frame rails
        for z_pl in (-0.42, -0.96, -1.85, -2.95):
            b(STEEL, (s * 0.545, 0.64 + dy, z_pl), (0.024, 0.34, 0.16), 0.005)

    # Heavy KMU pedestal cross-deck behind cab (Z = -0.30..-1.05)
    b(GRAPHITE, (0.0, 0.94 + dy, -0.68), (1.58, 0.18, 0.76), 0.014)
    b(STEEL, (0.0, 1.05 + dy, -0.68), (1.16, 0.045, 0.70), 0.008)
    # Slewing ring base pedestal at [0.0, 1.07..1.32 + dy, -0.72]
    cyl(GRAPHITE, (0.0, 1.15 + dy, -0.72), Y, 0.30, 0.18, 32, 0.012)
    cyl(STEEL, (0.0, 1.265 + dy, -0.72), Y, 0.275, 0.055, 32, 0.006)
    ring(INK, (0.0, 1.305 + dy, -0.72), Y, 0.255, 0.014, 32, 6)
    for i in range(12):
        ang = 2.0 * pi * i / 12.0
        cyl(ZINC, (0.245 * cos(ang), 1.298 + dy, -0.72 + 0.245 * sin(ang)), Y, 0.010, 0.020, 6)

    # Transverse outrigger housing crossbox at Z = -0.68 (open ends at X = +-0.86)
    b(GRAPHITE, (0.0, 0.78 + dy, -0.68), (1.70, 0.24, 0.26), 0.014)
    for s in (-1, 1):
        b(STEEL, (s * 0.855, 0.78 + dy, -0.68), (0.036, 0.275, 0.295), 0.008)
        b(INK, (s * 0.875, 0.78 + dy, -0.68), (0.010, 0.195, 0.215))

    # External hydraulic control stations on BOTH sides at [+-0.94, 1.15 + dy, -0.72]
    for s in (-1, 1):
        # Bracket to KMU subframe
        b(STEEL, (s * 0.79, 1.08 + dy, -0.72), (0.24, 0.06, 0.24), 0.008)
        # Valve manifold housing & protective drip canopy
        b(GRAPHITE, (s * 0.90, 1.14 + dy, -0.72), (0.14, 0.24, 0.34), 0.012)
        b(AMBER_HI, (s * 0.94, 1.275 + dy, -0.72), (0.18, 0.026, 0.38), 0.006)
        b(INK, (s * 0.972, 1.14 + dy, -0.72), (0.012, 0.18, 0.28), 0.004)
        # 4 physical hydraulic spool levers
        for j, dz_lv in enumerate((-0.09, -0.03, 0.03, 0.09)):
            lv_base = np.array([s * 0.96, 1.11 + dy, -0.72 + dz_lv])
            lv_tip = np.array([s * 1.03, 1.21 + dy, -0.72 + dz_lv])
            tube(STEEL, [lv_base, lv_tip], 0.007, 6)
            cyl(HOOK_RED if j == 0 else BLACK, lv_tip, Y, 0.014, 0.026, 10, 0.004)
        # Pressure gauge & red E-stop mushroom
        cyl(ZINC, (s * 0.980, 1.21 + dy, -0.83), X, 0.028, 0.014, 16, 0.003)
        cyl(HOOK_RED, (s * 0.985, 1.07 + dy, -0.83), X, 0.022, 0.022, 14, 0.004)

    # Steel cargo flatbed platform [deck]: Z = -1.10..-3.45, width = 1.88 m, floor top = 1.19 + dy
    # Crossbearers underneath
    for z_cb in np.linspace(-1.16, -3.38, 7):
        b(GRAPHITE, (0.0, 1.095 + dy, float(z_cb)), (1.82, 0.085, 0.065), 0.008)
    # Main steel deck plate (top at Y = 1.190 + dy)
    b(DECK_PLATE, (0.0, 1.165 + dy, -2.275), (1.88, 0.050, 2.35), 0.010)
    # Raised chequered / anti-slip wear strips along deck
    for x_rib in np.linspace(-0.76, 0.76, 9):
        b(STEEL, (float(x_rib), 1.193 + dy, -2.275), (0.042, 0.008, 2.24), 0.002)
    # Low side coaming / rub rails + front & rear bulkhead lips
    for s in (-1, 1):
        b(BUMPERS, (s * 0.920, 1.242 + dy, -2.275), (0.048, 0.105, 2.36), 0.009)
        b(STEEL, (s * 0.948, 1.242 + dy, -2.275), (0.012, 0.032, 2.32), 0.003)
        # Side stake pockets
        for z_sp in (-1.35, -2.00, -2.65, -3.22):
            b(GRAPHITE, (s * 0.955, 1.195 + dy, z_sp), (0.032, 0.085, 0.068), 0.005)
    b(BUMPERS, (0.0, 1.250 + dy, -1.115), (1.88, 0.120, 0.048), 0.009)
    b(BUMPERS, (0.0, 1.235 + dy, -3.435), (1.88, 0.090, 0.048), 0.009)

    # 4 heavy welded D-ring tie-down lashing eyes on deck
    for s in (-1, 1):
        for z_eye in (-1.36, -3.18):
            b(GRAPHITE, (s * 0.855, 1.200 + dy, z_eye), (0.065, 0.020, 0.085), 0.004)
            ring(STEEL, (s * 0.855, 1.224 + dy, z_eye), X, 0.028, 0.008, 14, 6)

    # Boom transport cradle / rest bracket at rear of deck (supports boom underside softly)
    b(GRAPHITE, (0.0, 1.22 + dy, -2.92), (0.44, 0.05, 0.14), 0.008)
    for s in (-1, 1):
        beam(GRAPHITE, (s * 0.22, 1.22 + dy, -2.92), (s * 0.16, 1.80 + dy, -2.92),
             0.055, 0.065, side=Z, r=0.008)
    b(BLACK, (0.0, 1.81 + dy, -2.92), (0.34, 0.055, 0.11), 0.008)
    for s in (-1, 1):
        b(AMBER_HI, (s * 0.165, 1.86 + dy, -2.92), (0.032, 0.080, 0.11), 0.006)

    # Tandem steel mudguards over middle (-1.425) and rear (-2.605) axles (clearing Y = 1.12 m bump)
    for s in (-1, 1):
        b(FENDERS, (s * 0.885, 1.070 + dy, -2.015), (0.40, 0.028, 2.26), 0.008)
        b(BLACK, (s * 0.885, 0.92 + dy, -0.885), (0.38, 0.30, 0.024), 0.006)
        b(BLACK, (s * 0.885, 0.88 + dy, -3.145), (0.38, 0.36, 0.024), 0.006)
        # Rear tandem mudflaps
        b(INK, (s * 0.885, 0.50 + dy, -3.165), (0.35, 0.42, 0.016), 0.004)

    # Deck-level left mounting base beneath interior.py's tool_box locker (clears tandem tyres)
    b(GRAPHITE, (0.765, 1.198 + dy, -1.47), (0.29, 0.032, 0.60), 0.006)
    # Right deck-level hydraulic oil cooler & wheel chock storage rack (symmetric with tool_box)
    b(GRAPHITE, (-0.77, 1.345 + dy, -1.47), (0.26, 0.29, 0.56), 0.012)
    for z_ch in (-1.35, -1.59):
        b(AMBER_HI, (-0.86, 1.285 + dy, z_ch), (0.14, 0.11, 0.16), 0.010)
    # Underbody spare recovery shackles / chain basket (strictly inboard of tandem tyres)
    b(STEEL, (0.0, 0.82 + dy, -1.85), (0.58, 0.16, 0.48), 0.010)

    # Rear steel recovery bumper (BUMPERS) + light bar apron aligned with BA06 taillights (-2.275 - ext)
    rz = -2.275 - ext
    b(BUMPERS, (0.0, 0.610 + dy, rz), (1.88, 0.220, 0.180), 0.030)
    b(STEEL, (0.0, 0.715 + dy, rz - 0.008), (1.84, 0.030, 0.175), 0.008)
    # Upper light-bar housing backing the BA06 combination clusters (Y = 0.840 + dy)
    b(BUMPERS, (0.0, 0.840 + dy, -2.225 - ext), (1.84, 0.225, 0.115), 0.018)
    for s in (-1, 1):
        b(BUMPERS, (s * 0.905, 0.635 + dy, rz + 0.010), (0.150, 0.250, 0.240), 0.022)
        # Rear recovery clevis bracket on body + swinging shackle ring part (tow_ring_back_l/r)
        b(GRAPHITE, (s * 0.35, 0.550 + dy, -2.341 - ext), (0.103, 0.083, 0.094), 0.016)
        rname = 'tow_ring_back_l' if s == 1 else 'tow_ring_back_r'
        rpiv = np.array([s * 0.35, 0.542 + dy, -2.378 - ext])
        m.part(rname, rpiv, 'body')
        cyl(ZINC, rpiv, X, 0.013, 0.072, 12, 0.003)
        bow = [
            rpiv + np.array([0.028, 0.0, 0.0]),
            rpiv + np.array([0.034, -0.048, 0.0]),
            rpiv + np.array([0.024, -0.082, 0.0]),
            rpiv + np.array([0.0, -0.095, 0.0]),
            rpiv + np.array([-0.024, -0.082, 0.0]),
            rpiv + np.array([-0.034, -0.048, 0.0]),
            rpiv + np.array([-0.028, 0.0, 0.0]),
        ]
        tube(STEEL, bow, 0.012, 10)
        m.part(rname + '_tip', rpiv - 0.095 * Y, rname)
        m.part(rname + '_hinge', rpiv + 0.10 * X, rname)
        # _face points INTO the rear bumper (+Z) per Dirt Town [rings] convention.
        m.part(rname + '_face', rpiv + 0.10 * Z, rname)
        m.active = 'body'
        for y_b in (0.558, 0.665):
            cyl(STEEL, (s * 0.778, y_b + dy, -2.364 - ext), Z, 0.013, 0.013, 6)
    _hazard_stripes(m, (0.0, 0.845 + dy, -2.278 - ext), 0.82, 0.095, 0.012, count=6, face_axis='z', sign=-1)

    # Genuine BA06 rear combination + reversing lights (matches taillights.lamp_points())
    m.offset = Y * dy - Z * ext
    taillights.add_lights(m)

    # Drop hitch for HQ trailer: pin exactly at [0.0, 0.595, -2.575 - ext] = [0.0, 0.595, -3.755]
    b(BLACK, (0.0, 0.553, -2.358), (0.186, 0.120, 0.220), 0.016)
    b(STEEL, (0.0, 0.568 - dy * 0.5, -2.436), (0.137, 0.139 + dy, 0.079), 0.012)
    for side in (-1, 1):
        beam(BLACK, (side * 0.185, 0.572, -2.355), (side * 0.061, 0.547 - dy, -2.436),
             0.040, 0.045, side=Y, r=0.008)
    m.offset = -Z * ext
    b(BLACK, (0.0, 0.544, -2.481), (0.165, 0.103, 0.140), 0.011)
    b(STEEL, (0.0, 0.592, -2.469), (0.138, 0.155, 0.072), 0.012)
    for j in (-1, 1):
        b(GRAPHITE, (0.0, 0.595 + j * 0.068, -2.545), (0.176, 0.024, 0.184), 0.011)
        cyl(STEEL, (0.0, 0.595 + j * 0.068, -2.575), Y, 0.059, 0.026, 18)
    cyl('a0a8a8', (0.0, 0.595, -2.575), Y, 0.021, 0.203, 16)
    cyl('d0a050', (0.0, 0.698, -2.575), Y, 0.036, 0.019, 8)
    m.offset = O


def _add_outriggers_and_jacks(m, dy):
    """4 root posed parts: outrigger_l, outrigger_r, jack_l, jack_r."""
    b, cyl = m.box, m.cylinder

    for side, s in (('l', 1), ('r', -1)):
        # Outrigger telescoping beam (root part, parent=None)
        m.part(f'outrigger_{side}', (s * 0.88, 0.78 + dy, -0.68), None)
        # Main steel telescoping beam (extends inward into crossbox so 0.85 m travel stays seated)
        b(AMBER_HI, (s * 0.48, 0.78 + dy, -0.68), (0.86, 0.175, 0.195), 0.010)
        b(STEEL, (s * 0.48, 0.872 + dy, -0.68), (0.82, 0.014, 0.165), 0.004)
        # Outer jack cylinder mounting sleeve + stationary tall hydraulic cylinder barrel on outrigger_l/r
        b(GRAPHITE, (s * 0.92, 0.84 + dy, -0.68), (0.18, 0.34, 0.22), 0.014)
        b(AMBER_DARK, (s * 0.92, 0.98 + dy, -0.68), (0.19, 0.06, 0.23), 0.008)
        # Tall stationary hydraulic jack barrel (Y = 0.66..1.68 + dy) stays fixed on beam as jack rod drops -0.95 m!
        cyl(AMBER_HI, (s * 0.92, 1.17 + dy, -0.68), Y, 0.062, 1.02, 20, 0.006)
        cyl(GRAPHITE, (s * 0.92, 1.685 + dy, -0.68), Y, 0.068, 0.036, 20, 0.004)
        cyl(STEEL, (s * 0.92, 0.665 + dy, -0.68), Y, 0.066, 0.032, 20, 0.004)
        # Yellow-black hazard stripes on outer face and front/back faces
        _hazard_stripes(m, (s * 0.92, 0.84 + dy, -0.68), 0.18, 0.28, 0.22, count=4, face_axis='x', sign=s)
        _hazard_stripes(m, (s * 0.72, 0.78 + dy, -0.68), 0.32, 0.16, 0.195, count=4, face_axis='z', sign=-1)
        _hazard_stripes(m, (s * 0.72, 0.78 + dy, -0.68), 0.32, 0.16, 0.195, count=4, face_axis='z', sign=1)

        # Vertical hydraulic stabilizer jack leg (root part, parent=None)
        m.part(f'jack_{side}', (s * 0.92, 0.72 + dy, -0.68), None)
        # Full-stroke 1.00 m chrome inner ram rod (Y = 0.66..1.66 + dy): stays seated inside barrel down to -0.95 m!
        cyl(ALLOY, (s * 0.92, 1.16 + dy, -0.68), Y, 0.040, 1.00, 18, 0.003)
        # Ball-joint ankle & wide stabilizer foot pad (bottom at Y = 0.598 + dy = 0.768 m)
        cyl(STEEL, (s * 0.92, 0.665 + dy, -0.68), Y, 0.048, 0.045, 16, 0.005)
        b(AMBER_HI, (s * 0.92, 0.635 + dy, -0.68), (0.28, 0.034, 0.30), 0.008)
        b(BLACK, (s * 0.92, 0.610 + dy, -0.68), (0.29, 0.024, 0.31), 0.005)
        # Anti-slip ground grouser cleats under pad
        for dz_g in (-0.11, 0.0, 0.11):
            b(STEEL, (s * 0.92, 0.598 + dy, -0.68 + dz_g), (0.26, 0.010, 0.022), 0.002)


def _add_crane_upper(m, dy):
    """6 root crane bodies (turret, boom, tele, hang_x, hang_z, hook) + 4 pinned_ram children."""
    b, cyl, ring, tube, beam = m.box, m.cylinder, m.ring, m.tube, m.beam

    # 1. crane_turret (root, parent=None) at [0.0, 1.32 + dy, -0.72]
    m.part('crane_turret', (0.0, 1.32 + dy, -0.72), None)
    # Slewing turntable base plate
    cyl(AMBER_DARK, (0.0, 1.355 + dy, -0.72), Y, 0.265, 0.070, 28, 0.008)
    # Heavy kingpost box column
    b(AMBER_HI, (0.0, 1.66 + dy, -0.72), (0.34, 0.58, 0.36), 0.016)
    # Twin upper clevis cheek plates cradling boom pivot at Y = 2.02 + dy
    for s in (-1, 1):
        b(AMBER_HI, (s * 0.165, 1.98 + dy, -0.72), (0.055, 0.28, 0.28), 0.010)
        cyl(STEEL, (s * 0.195, 2.02 + dy, -0.72), X, 0.044, 0.030, 16, 0.004)
    cyl(STEEL, (0.0, 2.02 + dy, -0.72), X, 0.034, 0.42, 16, 0.004)
    # Lower hydraulic lift-cylinder clevis ears at [0.0, 1.56 + dy, -0.84]
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.075, 1.56 + dy, -0.86), (0.028, 0.12, 0.14), 0.006)
    cyl(STEEL, (0.0, 1.56 + dy, -0.84), X, 0.022, 0.19, 14, 0.003)
    # Side hydraulic oil reservoir (+X) & rotary valve distributor (-X)
    b(GRAPHITE, (0.245, 1.62 + dy, -0.72), (0.16, 0.36, 0.26), 0.014)
    cyl(STEEL, (0.245, 1.815 + dy, -0.76), Y, 0.028, 0.035, 12, 0.004)
    b(INK, (-0.235, 1.60 + dy, -0.72), (0.13, 0.28, 0.24), 0.012)
    for j in range(3):
        cyl(STEEL, (-0.295, 1.54 + j * 0.065 + dy, -0.72), Z, 0.016, 0.18, 10)
    # Hydraulic slew motor drum on front of column
    cyl(GRAPHITE, (0.0, 1.48 + dy, -0.50), Z, 0.088, 0.14, 18, 0.008)

    # Child of crane_turret: crane_cyl_barrel (drawn along local +Z for [[pinned_ram]])
    cyl_base = np.array([0.0, 1.56 + dy, -0.84])
    m.part('crane_cyl_barrel', cyl_base, 'crane_turret')
    cyl(STEEL, cyl_base, X, 0.034, 0.11, 16, 0.004)
    cyl(GRAPHITE, cyl_base + Z * 0.37, Z, 0.056, 0.78, 20, 0.007)
    cyl(AMBER_HI, cyl_base + Z * 0.37, Z, 0.058, 0.64, 20, 0.006)
    cyl(STEEL, cyl_base + Z * 0.76, Z, 0.062, 0.048, 20, 0.005)
    for dz_p in (0.08, 0.68):
        cyl(ZINC, cyl_base + np.array([0.064, 0.0, dz_p]), X, 0.012, 0.032, 10)

    # 2. crane_boom (root, parent=None) at [0.0, 2.02 + dy, -0.72]
    # Main box boom length 2.45 m backward from Z = -0.70 to Z = -3.15
    m.part('crane_boom', (0.0, 2.02 + dy, -0.72), None)
    # Pivot boss & counterweight heel
    b(AMBER_DARK, (0.0, 2.02 + dy, -0.68), (0.26, 0.27, 0.22), 0.014)
    # Main structural box boom (Z = -0.70..-3.15, center Z = -1.925, len = 2.45)
    b(AMBER_HI, (0.0, 2.02 + dy, -1.925), (0.26, 0.28, 2.45), 0.016)
    # Recessed black side wear/accent channel + reinforced tip collar at Z = -3.15
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.132, 2.02 + dy, -1.95), (0.012, 0.14, 2.10), 0.004)
        b(STEEL, (s * 0.140, 2.02 + dy, -3.09), (0.020, 0.30, 0.12), 0.005)
    b(GRAPHITE, (0.0, 2.02 + dy, -3.13), (0.28, 0.30, 0.06), 0.008)
    # Underside hydraulic lift-cylinder clevis lugs at [0.0, 1.90 + dy, -1.62]
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.062, 1.91 + dy, -1.62), (0.026, 0.14, 0.16), 0.006)
    cyl(STEEL, (0.0, 1.90 + dy, -1.62), X, 0.022, 0.16, 14, 0.003)
    # Top-mounted hydraulic hoist winch drum + cable guide on boom root
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.135, 2.22 + dy, -1.04), (0.028, 0.16, 0.22), 0.006)
    cyl(CABLE_COL, (0.0, 2.23 + dy, -1.04), X, 0.072, 0.22, 20, 0.004)
    cyl(STEEL, (0.0, 2.23 + dy, -1.04), X, 0.095, 0.020, 20)
    # Side hydraulic hose carrier channel along boom
    b(HOSE_BLK, (0.148, 2.10 + dy, -1.90), (0.028, 0.044, 1.95), 0.006)

    # Child of crane_boom: crane_cyl_rod (drawn along local +Z for [[pinned_ram]])
    cyl_rod = np.array([0.0, 1.90 + dy, -1.62])
    m.part('crane_cyl_rod', cyl_rod, 'crane_boom')
    cyl(STEEL, cyl_rod, X, 0.030, 0.095, 16, 0.004)
    cyl(ALLOY, cyl_rod + Z * 0.38, Z, 0.032, 0.76, 18, 0.003)

    # 3. crane_tele (root, parent=None) at [0.0, 2.02 + dy, -2.55]
    # Main painted telescoping boom section length 1.70 m (Z = -1.55..-3.25) + inner guide slide to -0.92
    m.part('crane_tele', (0.0, 2.02 + dy, -2.55), None)
    b(AMBER_HI, (0.0, 2.02 + dy, -2.40), (0.18, 0.20, 1.70), 0.012)
    # Inner steel slide guide tail (stays seated inside crane_boom even at full 2.15 m extension!)
    b(STEEL, (0.0, 2.02 + dy, -1.24), (0.155, 0.175, 0.66), 0.008)
    # Hazard band near boom tip
    _hazard_stripes(m, (0.0, 2.02 + dy, -3.02), 0.18, 0.16, 0.24, count=4, face_axis='x', sign=1)
    _hazard_stripes(m, (0.0, 2.02 + dy, -3.02), 0.18, 0.16, 0.24, count=4, face_axis='x', sign=-1)
    # Boom head / sheave pulley assembly at Z = -3.25
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.088, 1.99 + dy, -3.24), (0.026, 0.23, 0.22), 0.008)
    cyl(STEEL, (0.0, 1.98 + dy, -3.25), X, 0.085, 0.056, 22, 0.005)
    cyl(INK, (0.0, 1.98 + dy, -3.25), X, 0.024, 0.21, 14, 0.003)
    cyl(ZINC, (0.0, 1.90 + dy, -3.31), X, 0.012, 0.20, 10)

    # Stretched hoist wire cable via [[cylinder]] (scales unit 1.0 m shaft across full 0.22..5.42 m hoist travel!)
    cable_top = np.array([0.0, 1.96 + dy, -3.25])
    m.part('crane_cable_base', cable_top, 'crane_tele')
    cyl(STEEL, cable_top, X, 0.014, 0.024, 10)
    m.part('crane_cable_barrel', cable_top, 'crane_tele')
    cyl(STEEL, cable_top + Z * 0.020, Z, 0.016, 0.040, 12, 0.003)
    m.part('crane_cable_shaft', cable_top, 'crane_tele')
    cyl(CABLE_COL, cable_top + Z * 0.500, Z, 0.0085, 1.000, 10)

    # 4. crane_hang_x (root, parent=None) at [0.0, 1.96 + dy, -3.25]
    m.part('crane_hang_x', (0.0, 1.96 + dy, -3.25), None)
    b(STEEL, (0.0, 1.96 + dy, -3.25), (0.052, 0.048, 0.048), 0.008)

    # 5. crane_hang_z (root, parent=None) at [0.0, 1.96 + dy, -3.25]
    m.part('crane_hang_z', (0.0, 1.96 + dy, -3.25), None)
    b(GRAPHITE, (0.0, 1.96 + dy, -3.25), (0.040, 0.042, 0.042), 0.007)

    # 6. crane_hook (root, parent=None) at [0.0, 1.62 + dy, -3.25]
    # Hook throat centered precisely at [0.0, 1.46 + dy, -3.25]
    m.part('crane_hook', (0.0, 1.62 + dy, -3.25), None)
    # Yellow weighted hook block with hazard cheek plates
    b(AMBER_HI, (0.0, 1.65 + dy, -3.25), (0.115, 0.155, 0.115), 0.016)
    _hazard_stripes(m, (0.0, 1.65 + dy, -3.25), 0.115, 0.125, 0.095, count=4, face_axis='x', sign=1)
    _hazard_stripes(m, (0.0, 1.65 + dy, -3.25), 0.115, 0.125, 0.095, count=4, face_axis='x', sign=-1)
    cyl(STEEL, (0.0, 1.65 + dy, -3.25), X, 0.048, 0.126, 16, 0.004)
    # Swivel nut & forged hook shank
    cyl(GRAPHITE, (0.0, 1.560 + dy, -3.25), Y, 0.026, 0.036, 14, 0.004)
    cyl(HOOK_RED, (0.0, 1.535 + dy, -3.25), Y, 0.018, 0.036, 12, 0.003)
    # Forged red C-hook sweeping cleanly around throat [0.0, 1.46 + dy, -3.25]
    throat_y = 1.46 + dy
    hook_pts = [
        (0.0, throat_y + 0.062, -3.250),
        (0.0, throat_y + 0.044, -3.205),
        (0.0, throat_y + 0.000, -3.194),
        (0.0, throat_y - 0.046, -3.214),
        (0.0, throat_y - 0.058, -3.252),
        (0.0, throat_y - 0.042, -3.296),
        (0.0, throat_y - 0.002, -3.310),
        (0.0, throat_y + 0.024, -3.302),
    ]
    tube(HOOK_RED, hook_pts, 0.015, 12)
    # Spring-loaded safety latch closing the hook throat
    beam(ZINC, (0.0, throat_y + 0.050, -3.256), (0.0, throat_y + 0.020, -3.298),
         0.012, 0.008, side=X, r=0.002)

    # Child of crane_hook: crane_cable_end (lower thimble target for [[cylinder]] wire cable)
    cable_bot = np.array([0.0, 1.74 + dy, -3.25])
    m.part('crane_cable_end', cable_bot, 'crane_hook')
    cyl(STEEL, cable_bot, Y, 0.016, 0.030, 12, 0.003)


def add_crane_superstructure(m: Model, spec):
    """Build the full G 350 d 6x6 Recovery Crane superstructure and movable KMU parts.

    Operates in world coordinates (m.offset = O) using spec.lift and spec.extension.
    Restores m.active = 'body' and m.offset = O before returning.
    """
    dy = float(spec.lift)
    ext = float(spec.extension)
    m.offset = O
    m.active = 'body'

    _add_cab_bulkhead_and_roof(m, dy)
    _add_subframe_and_deck(m, dy, ext)
    _add_outriggers_and_jacks(m, dy)
    _add_crane_upper(m, dy)

    m.offset = O
    m.active = 'body'
    return m.active


def _crane_frame_shapes(spec):
    """Collision shapes for the 2-door cab + KMU subframe + flatbed [deck] (Y_top = 1.19 + dy)."""
    dy = float(spec.lift)
    ext = float(spec.extension)

    def box(size, at, radius=0.018, pitch=0.0):
        x, y, z = at
        row = dict(box=list(size), at=[x, y + dy, z], radius=radius)
        if pitch:
            row['rot_deg'] = [pitch, 0.0, 0.0]
        return row

    return [
        # Ladder underbody frame
        box((0.524, 0.124, 1.57 + ext / 2.0), (0.0, 0.475, -0.18 - ext / 2.0), 0.039),
        # High-clearance front skid & bumper (preserves >40 deg approach angle)
        box((0.488, 0.072, 0.471), (0.0, 0.512, 1.758), 0.031, -12.5),
        box((0.882, 0.193, 0.130), (0.0, 0.772, 2.058), 0.043),
        box((0.333, 0.092, 0.105), (0.0, 0.545, 2.155), 0.042, -14.0),
        # Hood & front wings
        box((0.846, 0.145, 0.651), (0.0, 1.110, 1.453), 0.018),
        # 2-door cab lower tub (Z = -0.24..+0.82)
        box((0.850, 0.348, 0.530), (0.0, 0.885, 0.290), 0.035),
        # 2-door cab greenhouse (Z = -0.24..+0.62)
        box((0.835, 0.370, 0.430), (0.0, 1.640, 0.190), 0.018),
        # Short cab roof rack (Z = -0.20..+0.55)
        box((0.790, 0.048, 0.380), (0.0, 2.110, 0.175), 0.018),
        # KMU subframe & outrigger crossbox behind cab (Z = -1.06..-0.30)
        box((0.850, 0.260, 0.380), (0.0, 0.920, -0.680), 0.025),
        # Flat steel cargo platform [deck]: Z = -3.45..-1.10, top surface at Y = 1.19 + dy
        box((0.940, 0.060, 1.175), (0.0, 1.130, -2.275), 0.018),
        # Rear recovery bumper (clears HQ hitch pin at Z = -3.755)
        box((0.905, 0.121, 0.140), (0.0, 0.631, -2.206 - ext), 0.031),
    ]


def crane_vehicle_patch(d: dict, spec) -> dict:
    """Patch a fleet.vehicle() dictionary for G 350 d 6x6 Recovery Crane (dq_g350d_crane)."""
    dy = float(spec.lift)

    # 1. Step script
    d.setdefault('scripts', {})['step'] = 'crane_step.luau'

    # 2. Cargo platform [deck] on frame
    d['deck'] = {'body': 'frame'}

    # 3. Model frames for [[pinned_ram]]: 0=frame, 1=crane_turret, 2=crane_boom, 3=crane_tele, 4=crane_hook
    d['model']['frames'] = [
        {'body': 'frame'},
        {'body': 'crane_turret'},
        {'body': 'crane_boom'},
        {'body': 'crane_tele'},
        {'body': 'crane_hook'},
    ]

    # 4. Update root frame body collision shapes & solver stiffness for crane loads
    frame = d['body'][0]
    frame['shape'] = _crane_frame_shapes(spec)
    frame['solver'] = {'velocity_steps': 64, 'position_steps': 24}

    # 2-door cab: keep only the front passenger seat (Z > -0.20)
    if 'passenger_seat' in d:
        front_passengers = [p for p in d['passenger_seat'] if p['at'][2] > -0.20]
        if front_passengers:
            d['passenger_seat'] = front_passengers

    # 5. Add 10 movable [[body]] definitions
    # Note: Dirt Town strictly forbids mass/inertia/damping/friction/solver on bodies
    # hanging from posed = true joints (they are compound shapes of their parent Jolt body).
    movable_bodies = [
        # 4 posed outrigger / jack parts (ground=False on beams, ground=True on jack pads!)
        {
            'name': 'outrigger_l',
            'part': 'outrigger_l',
            'origin': [0.88, 0.78 + dy, -0.68],
            'shape': [{'box': [0.40, 0.08, 0.09], 'at': [0.48, 0.78 + dy, -0.68], 'ground': False}],
        },
        {
            'name': 'outrigger_r',
            'part': 'outrigger_r',
            'origin': [-0.88, 0.78 + dy, -0.68],
            'shape': [{'box': [0.40, 0.08, 0.09], 'at': [-0.48, 0.78 + dy, -0.68], 'ground': False}],
        },
        {
            'name': 'jack_l',
            'part': 'jack_l',
            'origin': [0.92, 0.72 + dy, -0.68],
            'shape': [{'box': [0.14, 0.03, 0.15], 'at': [0.92, 0.625 + dy, -0.68], 'ground': True}],
        },
        {
            'name': 'jack_r',
            'part': 'jack_r',
            'origin': [-0.92, 0.72 + dy, -0.68],
            'shape': [{'box': [0.14, 0.03, 0.15], 'at': [-0.92, 0.625 + dy, -0.68], 'ground': True}],
        },
        # 6 dynamic Jolt crane bodies
        {
            'name': 'crane_turret',
            'part': 'crane_turret',
            'origin': [0.0, 1.32 + dy, -0.72],
            'mass': 260,
            'center_of_mass': [0.0, 1.66 + dy, -0.72],
            'inertia_box': [0.42, 0.45, 0.42],
            'damping': {'linear': 0.08, 'angular': 0.60},
            'solver': {'velocity_steps': 64, 'position_steps': 24},
            'shape': [{'box': [0.24, 0.36, 0.24], 'at': [0.0, 1.68 + dy, -0.72], 'ground': False}],
        },
        {
            'name': 'crane_boom',
            'part': 'crane_boom',
            'origin': [0.0, 2.02 + dy, -0.72],
            'mass': 210,
            'center_of_mass': [0.0, 2.02 + dy, -1.85],
            'inertia_box': [0.35, 0.35, 1.25],
            'damping': {'linear': 0.08, 'angular': 0.55},
            'solver': {'velocity_steps': 64, 'position_steps': 24},
            'shape': [{'box': [0.13, 0.14, 1.22], 'at': [0.0, 2.02 + dy, -1.93], 'ground': False}],
        },
        {
            'name': 'crane_tele',
            'part': 'crane_tele',
            'origin': [0.0, 2.02 + dy, -2.55],
            'mass': 110,
            'center_of_mass': [0.0, 2.02 + dy, -2.55],
            'inertia_box': [0.26, 0.26, 0.90],
            'damping': {'linear': 0.08, 'angular': 0.50},
            'solver': {'velocity_steps': 64, 'position_steps': 24},
            'shape': [{'box': [0.09, 0.10, 0.85], 'at': [0.0, 2.02 + dy, -2.40], 'ground': False}],
        },
        {
            'name': 'crane_hang_x',
            'part': 'crane_hang_x',
            'origin': [0.0, 1.96 + dy, -3.25],
            'mass': 22,
            'center_of_mass': [0.0, 1.96 + dy, -3.25],
            'inertia_box': [0.18, 0.18, 0.18],
            'damping': {'linear': 0.06, 'angular': 0.50},
            'solver': {'velocity_steps': 64, 'position_steps': 24},
            'shape': [{'box': [0.03, 0.03, 0.03], 'at': [0.0, 1.96 + dy, -3.25], 'ground': False}],
        },
        {
            'name': 'crane_hang_z',
            'part': 'crane_hang_z',
            'origin': [0.0, 1.96 + dy, -3.25],
            'mass': 22,
            'center_of_mass': [0.0, 1.96 + dy, -3.25],
            'inertia_box': [0.18, 0.18, 0.18],
            'damping': {'linear': 0.06, 'angular': 0.50},
            'solver': {'velocity_steps': 64, 'position_steps': 24},
            'shape': [{'box': [0.03, 0.03, 0.03], 'at': [0.0, 1.96 + dy, -3.25], 'ground': False}],
        },
        {
            'name': 'crane_hook',
            'part': 'crane_hook',
            'origin': [0.0, 1.62 + dy, -3.25],
            'mass': 45,
            'center_of_mass': [0.0, 1.60 + dy, -3.25],
            'inertia_box': [0.22, 0.25, 0.22],
            'damping': {'linear': 0.08, 'angular': 0.65},
            'friction': 0.8,
            'solver': {'velocity_steps': 64, 'position_steps': 24},
            'shape': [{'box': [0.08, 0.16, 0.08], 'at': [0.0, 1.56 + dy, -3.25], 'ground': True}],
        },
    ]
    existing_bodies = {b['name'] for b in d['body']}
    for row in movable_bodies:
        if row['name'] not in existing_bodies:
            d['body'].append(row)

    # 6. Add 10 [[joint]] entries
    # Note: Dirt Town validator requires hinge stops to be <= 350 deg apart
    # ("must stand in order and at most 350 degrees apart"), so crane_slew uses -175..+175 deg.
    crane_joints = [
        {
            'name': 'outrigger_l', 'kind': 'slider', 'posed': True,
            'parent': 'frame', 'child': 'outrigger_l',
            'at': [0.88, 0.78 + dy, -0.68], 'axis': [1.0, 0.0, 0.0],
            'min': 0.0, 'max': 0.85,
        },
        {
            'name': 'outrigger_r', 'kind': 'slider', 'posed': True,
            'parent': 'frame', 'child': 'outrigger_r',
            'at': [-0.88, 0.78 + dy, -0.68], 'axis': [-1.0, 0.0, 0.0],
            'min': 0.0, 'max': 0.85,
        },
        {
            'name': 'jack_l', 'kind': 'slider', 'posed': True,
            'parent': 'outrigger_l', 'child': 'jack_l',
            'at': [0.92, 0.72 + dy, -0.68], 'axis': [0.0, -1.0, 0.0],
            'min': 0.0, 'max': 0.95,
        },
        {
            'name': 'jack_r', 'kind': 'slider', 'posed': True,
            'parent': 'outrigger_r', 'child': 'jack_r',
            'at': [-0.92, 0.72 + dy, -0.68], 'axis': [0.0, -1.0, 0.0],
            'min': 0.0, 'max': 0.95,
        },
        {
            'name': 'crane_slew', 'kind': 'hinge',
            'parent': 'frame', 'child': 'crane_turret',
            'at': [0.0, 1.32 + dy, -0.72], 'axis': [0.0, 1.0, 0.0],
            'min_deg': -175.0, 'max_deg': 175.0,
        },
        {
            'name': 'crane_boom', 'kind': 'hinge',
            'parent': 'crane_turret', 'child': 'crane_boom',
            'at': [0.0, 2.02 + dy, -0.72], 'axis': [1.0, 0.0, 0.0],
            'min_deg': 0.0, 'max_deg': 70.0,
        },
        {
            'name': 'crane_tele', 'kind': 'slider',
            'parent': 'crane_boom', 'child': 'crane_tele',
            'at': [0.0, 2.02 + dy, -2.55], 'axis': [0.0, 0.0, -1.0],
            'min': 0.0, 'max': 2.15,
        },
        {
            'name': 'crane_hang_x', 'kind': 'hinge',
            'parent': 'crane_tele', 'child': 'crane_hang_x',
            'at': [0.0, 1.96 + dy, -3.25], 'axis': [1.0, 0.0, 0.0],
            'min_deg': -75.0, 'max_deg': 75.0,
        },
        {
            'name': 'crane_hang_z', 'kind': 'hinge',
            'parent': 'crane_hang_x', 'child': 'crane_hang_z',
            'at': [0.0, 1.96 + dy, -3.25], 'axis': [0.0, 0.0, 1.0],
            'min_deg': -60.0, 'max_deg': 60.0,
        },
        {
            'name': 'crane_hoist', 'kind': 'slider',
            'parent': 'crane_hang_z', 'child': 'crane_hook',
            'at': [0.0, 1.62 + dy, -3.25], 'axis': [0.0, -1.0, 0.0],
            'min': 0.0, 'max': 5.20,
        },
    ]
    d.setdefault('joint', [])
    existing_joints = {j['name'] for j in d['joint']}
    for row in crane_joints:
        if row['name'] not in existing_joints:
            d['joint'].append(row)

    # 7. Ensure hydraulics [[pump]] exists & add 10 [[ram]] entries
    d.setdefault('pump', [])
    if not any(p['name'] == 'hydraulics' for p in d['pump']):
        engine_name = d['engine'][0]['name'] if d.get('engine') else 'diesel'
        d['pump'].append({'name': 'hydraulics', 'engine': engine_name})

    # Posed rams MUST NOT specify force/relief/inertia/damping (dirttown.exe validator rule).
    crane_rams = [
        {'name': 'outrigger_l_ram', 'joint': 'outrigger_l', 'pump': 'hydraulics', 'rate': 0.45},
        {'name': 'outrigger_r_ram', 'joint': 'outrigger_r', 'pump': 'hydraulics', 'rate': 0.45},
        {'name': 'jack_l_ram', 'joint': 'jack_l', 'pump': 'hydraulics', 'rate': 0.35},
        {'name': 'jack_r_ram', 'joint': 'jack_r', 'pump': 'hydraulics', 'rate': 0.35},
        {
            'name': 'slew_ram', 'joint': 'crane_slew', 'pump': 'hydraulics',
            'rate_deg': 26.0, 'relief': 85000, 'inertia': 24000.0, 'damping': 1.4,
        },
        {
            'name': 'boom_ram', 'joint': 'crane_boom', 'pump': 'hydraulics',
            'rate_deg': 16.0, 'relief': 220000, 'inertia': 32000.0, 'damping': 1.2,
        },
        {
            'name': 'tele_ram', 'joint': 'crane_tele', 'pump': 'hydraulics',
            'rate': 0.55, 'relief': 90000, 'inertia': 1800.0,
        },
        {
            'name': 'hang_x_ram', 'joint': 'crane_hang_x', 'pump': 'hydraulics',
            'rate_deg': 35.0, 'relief': 4000, 'inertia': 80.0, 'float_relief': 40,
        },
        {
            'name': 'hang_z_ram', 'joint': 'crane_hang_z', 'pump': 'hydraulics',
            'rate_deg': 35.0, 'relief': 4000, 'inertia': 80.0, 'float_relief': 40,
        },
        {
            'name': 'hoist_ram', 'joint': 'crane_hoist', 'pump': 'hydraulics',
            'rate': 0.75, 'relief': 42000, 'inertia': 600.0,
        },
    ]
    d.setdefault('ram', [])
    existing_rams = {r['name'] for r in d['ram']}
    for row in crane_rams:
        if row['name'] not in existing_rams:
            d['ram'].append(row)

    # 8. Add [[recovery]] chain/sling attachment point at crane_hook throat
    d.setdefault('recovery', [])
    if not any(r.get('body') == 'crane_hook' for r in d['recovery']):
        d['recovery'].append({
            'name': 'crane hook',
            'body': 'crane_hook',
            'side': 'front',
            'at': [0.0, 1.46 + dy, -3.25],
            'through': [1.0, 0.0, 0.0],
            'face': [0.0, -1.0, 0.0],
            'drawn': False,
        })

    # 9. Deduplicate controls idempotently, rebind colliding controls & add 7 crane controls
    d.setdefault('control', [])
    dedup_controls = []
    ctrl_by_name = {}
    for c in d['control']:
        if c['name'] not in ctrl_by_name:
            dedup_controls.append(c)
            ctrl_by_name[c['name']] = c
    d['control'] = dedup_controls
    if 'outlet' in ctrl_by_name:
        ctrl_by_name['outlet']['key'] = 'PageUp / PageDown'
    if 'door_r_open' in ctrl_by_name:
        ctrl_by_name['door_r_open']['key'] = 'V'
    if 'door_rear_open' in ctrl_by_name:
        ctrl_by_name['door_rear_open']['label'] = 'Tool locker'
        ctrl_by_name['door_rear_open']['key'] = 'G'

    crane_controls = [
        {
            'name': 'crane_legs', 'label': 'Outriggers', 'kind': 'axis',
            'ends': ['in', 'out'], 'key': 'X / Z',
            'pad': 'RB + d-pad up / RB + d-pad down',
        },
        {
            'name': 'crane_slew', 'label': 'Crane slew', 'kind': 'axis',
            'ends': ['right', 'left'], 'key': 'Left / Right',
            'pad': 'LB + -RS x',
        },
        {
            'name': 'crane_boom', 'label': 'Crane boom', 'kind': 'axis',
            'ends': ['lower', 'raise'], 'key': 'Up / Down',
            'pad': 'LB + RS y',
        },
        {
            'name': 'crane_tele', 'label': 'Crane boom length', 'kind': 'axis',
            'ends': ['in', 'out'], 'key': 'L / J',
            'pad': 'RB + RS y',
        },
        {
            'name': 'crane_hook', 'label': 'Crane hook', 'kind': 'axis',
            'ends': ['lower', 'raise'], 'key': 'I / K',
            'pad': 'LB + d-pad up / LB + d-pad down',
        },
        {
            'name': 'crane_load', 'label': 'Crane hook load', 'kind': 'press',
            'key': 'U',
        },
        {
            'name': 'fine_work', 'label': 'Fine control (30%)', 'kind': 'hold',
            'key': 'Y',
        },
    ]
    for ctrl in crane_controls:
        if ctrl['name'] not in ctrl_by_name:
            d['control'].append(ctrl)
            ctrl_by_name[ctrl['name']] = ctrl

    # 10. Consolidate into Dirt Town's strict max 4 [[panel]] tables per machine while keeping
    # walk-up access to all 7 external controls (hood, left/right cab doors, tool locker,
    # outriggers, hook load readout, and hook hoist). Each panel stays <= 1 axis/hold control.
    d['panel'] = [
        {
            'name': 'panel_hood',
            'body': 'frame',
            'at': [0.0, 1.24 + dy, 2.15],
            'reach': 1.4,
            'controls': ['hood_open'],
        },
        {
            'name': 'panel_door_l',
            'body': 'frame',
            'at': [0.95, 1.12 + dy, 0.10],
            'reach': 1.3,
            'controls': ['door_l_open'],
        },
        {
            'name': 'panel_crane_l',
            'body': 'frame',
            'at': [1.02, 1.20 + dy, -0.95],
            'reach': 1.6,
            'reach_up': 2.0,
            'controls': ['crane_legs', 'crane_load', 'door_rear_open'],
        },
        {
            'name': 'panel_crane_r',
            'body': 'frame',
            'at': [-1.00, 1.15 + dy, -0.40],
            'reach': 1.6,
            'controls': ['crane_hook', 'door_r_open'],
        },
    ]

    # 11. Warning beacon light + rear KMU/hitch work lamp
    d['warning_light'] = {'part': 'body', 'at': [0.0, 2.25 + dy, 0.18]}
    d.setdefault('lamp', [])
    work_lamp = {'part': 'body', 'at': [0.0, 2.06 + dy, -0.29], 'aim': [0.0, -0.35, -1.0]}
    if not any(
        'kind' not in l and abs(l['at'][2] - work_lamp['at'][2]) < 0.05
        for l in d['lamp']
    ):
        d['lamp'].append(work_lamp)

    # 12. Flexible braided hydraulic hoses (turret -> boom & turret -> lift cylinder barrel;
    # all mounted above the rotary swivel so +/-175 deg slewing never twists or tangles hoses).
    d['hose_look'] = {
        'pitch': 0.042,
        'gap': 0.24,
        'handle': 0.58,
        'color': [0.062, 0.066, 0.072],
        'guard_color': [0.165, 0.175, 0.190],
    }
    d['hose'] = [
        {
            'from': 'crane_turret', 'at': [0.16, 0.44, -0.06], 'out': [0.15, 0.90, -0.40],
            'to': 'crane_boom', 'to_at': [0.15, 0.08, -0.45], 'to_out': [0.0, 0.0, 1.0],
            'length': 0.92, 'radius': 0.011, 'guard': True,
        },
        {
            'from': 'crane_turret', 'at': [0.19, 0.40, -0.06], 'out': [0.20, 0.88, -0.42],
            'to': 'crane_boom', 'to_at': [0.15, 0.05, -0.52], 'to_out': [0.0, 0.0, 1.0],
            'length': 0.98, 'radius': 0.011, 'guard': True,
        },
        {
            'from': 'crane_turret', 'at': [-0.22, 0.28, -0.06], 'out': [-0.20, 0.40, -0.89],
            'to': 'crane_cyl_barrel', 'to_at': [0.06, 0.0, 0.14], 'to_out': [-0.80, 0.30, -0.52],
            'length': 0.58, 'radius': 0.010, 'guard': True,
        },
        {
            'from': 'crane_turret', 'at': [-0.22, 0.34, -0.06], 'out': [-0.18, 0.45, -0.87],
            'to': 'crane_cyl_barrel', 'to_at': [0.06, 0.0, 0.68], 'to_out': [-0.80, 0.25, -0.54],
            'length': 1.02, 'radius': 0.010, 'guard': True,
        },
    ]

    # 13. Native hydraulic pump relief & boom ram flow audio
    d['pump_voice'] = [
        {
            'pump': 'hydraulics',
            'whine': False,
            'relief': {'file': 'g350d_hyd_relief.wav', 'gain': 0.24, 'pitch': 1.0},
        },
    ]
    d['ram_voice'] = [
        {
            'ram': 'boom_ram',
            'hydraulic_raise': 'g350d_hyd_raise.wav',
            'hydraulic_lower': 'g350d_hyd_lower.wav',
            'hydraulic_gain': 0.22,
        },
    ]

    return d


def crane_rig_rows(spec) -> dict:
    """Return rig table sections for crane_rig.toml (boom [[pinned_ram]] + stretching cable [[cylinder]])."""
    _ = spec
    return {
        'pinned_ram': [
            {
                'barrel': 'crane_cyl_barrel',
                'rod': 'crane_cyl_rod',
                'frame': 1,
                'up': 'y',
            },
        ],
        'cylinder': [
            {
                'base': 'crane_cable_base',
                'end': 'crane_cable_end',
                'barrel': 'crane_cable_barrel',
                'shaft': 'crane_cable_shaft',
                'barrel_length_m': 0.04,
                'pin_axis': [1.0, 0.0, 0.0],
            },
        ],
    }
