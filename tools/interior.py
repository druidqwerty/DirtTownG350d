"""First-person W464 cabin, OM 656 engine bay, and articulated opening panels.

Coordinate system: X left, Y up, Z forward (metres).
All three public functions assume ``m.offset == Y * spec.lift`` on entry and
restore ``m.active = 'body'`` before returning.
"""
from math import cos, pi, radians, sin
import numpy as np

from geometry import (
    BEACON, BUMPERS, FENDERS, GLASS, LAMP, MIRROR, O, PAINT, PAINTS, RACK,
    RIMS, X, Y, Z, basis, unit,
)

# Shared interior / mechanical palette (6-hex RGB).
INK = '101419'
BLACK = '1a2025'
CHARCOAL = '23282c'
GRAPHITE = '2a3035'
SLATE = '384046'
HEADLINER = '313537'
STEEL = '566168'
CAST_AL = '7e878b'
ZINC = '9fa9ac'
ALLOY = 'c7cecc'
CHROME = 'd8e0e0'
SEAT_CLOTH = '383e3b'
SEAT_BOLSTER = '262b2d'
LEATHER = '202326'
CARPET = '1e2224'
RUBBER = '15181b'
KHAKI = '535d40'
RED = 'c82424'
RED_BRIGHT = 'ea2626'
NEEDLE_ORANGE = 'ef4b20'
AMBER = 'f48921'
AMBER_BRIGHT = 'ff9d1c'
LCD_BG = '1d3c4e'
LCD_GLOW = '5ec0d8'
GREEN_LED = '36c45c'
IRON_HEAT = '523e36'
COOLANT_TANK = 'c8d0ca'
COPPER = 'b86b3a'


def _windshield_z(y: float, offset: float = 0.0) -> float:
    """Rake of the W464 windscreen matching build.py."""
    return 0.838 - (y - 1.277) * 0.424 + offset


def _plane_basis(normal):
    """Return a right-handed orthonormal triad (u, v, n) with n along ``normal``."""
    n = unit(np.asarray(normal, dtype=float))
    ref = Y if abs(n[1]) < 0.92 else Z
    u = unit(np.cross(ref, n))
    v = np.cross(n, u)
    return u, v, n


def _mirror_quad(m, center, normal, half_w: float, half_h: float):
    """Emit a single 2-triangle planar MIRROR surface facing ``normal``."""
    c = np.asarray(center, dtype=float)
    u, v, n = _plane_basis(normal)
    quad = [
        c - half_w * u - half_h * v,
        c + half_w * u - half_h * v,
        c + half_w * u + half_h * v,
        c - half_w * u + half_h * v,
    ]
    m.face(MIRROR, quad, n)


def _rodrigues(vec, axis, deg: float):
    """Rotate ``vec`` around unit ``axis`` by ``deg`` using the right-hand rule."""
    k = unit(np.asarray(axis, dtype=float))
    v = np.asarray(vec, dtype=float)
    a = radians(deg)
    c, s = cos(a), sin(a)
    return v * c + np.cross(k, v) * s + k * np.dot(k, v) * (1.0 - c)


def _air_vent(m, center, radius: float = 0.041):
    """Round W464 turbine dash vent facing -Z (toward cabin)."""
    cx, cy, cz = center
    m.cylinder(INK, (cx, cy, cz + 0.010), Z, radius, 0.022, 24)
    m.ring(ALLOY, (cx, cy, cz - 0.002), Z, radius * 0.96, 0.0045, 24, 6)
    m.ring(GRAPHITE, (cx, cy, cz + 0.002), Z, radius * 0.82, 0.0035, 20, 5)
    m.cylinder(STEEL, (cx, cy, cz + 0.001), Z, radius * 0.24, 0.010, 12, 0.002)
    # Four radial louver vanes.
    for k in range(4):
        ang = k * pi / 4.0
        d = np.array([cos(ang), sin(ang), 0.0])
        p0 = np.array([cx, cy, cz + 0.002]) - d * (radius * 0.78)
        p1 = np.array([cx, cy, cz + 0.002]) + d * (radius * 0.78)
        m.beam(SLATE, p0, p1, 0.004, 0.009, side=Z)


def _seat_geometry(m, x: float, z: float, buckle_side: int):
    """Build one sculpted W464 seat centered around (x, 0.875, z)."""
    b, cyl, beam = m.box, m.cylinder, m.beam
    # Steel pedestal box + twin fore-aft slide rails.
    b(INK, (x, 0.728, z), (0.390, 0.148, 0.390), 0.018)
    for s in (-1, 1):
        b(STEEL, (x + s * 0.178, 0.668, z + 0.01), (0.022, 0.024, 0.440), 0.005)
    # Seat pan & thigh bolsters.
    b(SEAT_CLOTH, (x, 0.836, z + 0.062), (0.440, 0.112, 0.475), 0.040)
    for j in range(4):
        b(SEAT_BOLSTER, (x, 0.892, z - 0.075 + j * 0.088), (0.300, 0.008, 0.028), 0.003)
    for s in (-1, 1):
        b(SEAT_BOLSTER, (x + s * 0.215, 0.862, z + 0.055), (0.092, 0.125, 0.465), 0.032)
    # Reclining backrest with ribbed center insert and side bolsters.
    beam(SEAT_CLOTH, (x, 0.848, z - 0.148), (x, 1.438, z - 0.236), 0.445, 0.138, r=0.042)
    for j in range(5):
        t = 0.15 + j * 0.16
        py = 0.848 + t * (1.438 - 0.848)
        pz = -0.148 + t * (-0.236 + 0.148) + 0.068
        b(SEAT_BOLSTER, (x, py, z + pz), (0.295, 0.018, 0.014), 0.005)
    for s in (-1, 1):
        beam(SEAT_BOLSTER,
             (x + s * 0.206, 0.908, z - 0.095),
             (x + s * 0.206, 1.375, z - 0.172),
             0.092, 0.132, r=0.030)
        # Chrome headrest posts.
        cyl(CHROME, (x + s * 0.077, 1.472, z - 0.241), Y, 0.010, 0.148, 10)
    # Sculpted headrest.
    b(SEAT_BOLSTER, (x, 1.568, z - 0.242), (0.292, 0.188, 0.128), 0.038)
    # Inboard seatbelt stalk buckle.
    bx = x + buckle_side * 0.268
    beam(INK, (bx, 0.780, z - 0.075), (bx, 0.915, z - 0.010), 0.022, 0.016, r=0.004)
    b(BLACK, (bx, 0.935, z + 0.002), (0.028, 0.056, 0.034), 0.006)
    b(RED, (bx, 0.962, z + 0.004), (0.022, 0.014, 0.024), 0.003)


def _mini_star(m, center, axis, radius: float):
    """Compact 3-pointed emblem for the steering wheel hub."""
    u, v, w = basis(axis)
    p = np.asarray(center, dtype=float)
    m.ring(CHROME, p, w, radius, 0.08 * radius, 28, 6)
    for j in range(3):
        a = 2.0 * pi * j / 3.0
        d = v * cos(a) + u * sin(a)
        side = np.cross(w, d)
        tip = p + d * (radius * 0.94)
        mid = p + w * (radius * 0.16)
        for s, col in ((-1, CHROME), (1, ZINC)):
            corner = p + d * (radius * 0.08) + side * (s * radius * 0.17)
            m.face(col, [tip, mid, corner], w)


def _add_variant_interior(m, variant: str, cab_only: bool, ext: float):
    """Add variant-specific cockpit instrumentation and rear bulkhead gear."""
    b, cyl, ring, tube, beam = m.box, m.cylinder, m.ring, m.tube, m.beam

    if variant == 'g350d':
        # Tactical 24V field radio module atop center dash + 4.5 t data plate.
        b(CHARCOAL, (0.0, 1.324, 0.568), (0.210, 0.068, 0.135), 0.012)
        b(INK, (0.0, 1.324, 0.500), (0.190, 0.052, 0.010), 0.003)
        b(LCD_BG, (0.032, 1.328, 0.494), (0.086, 0.028, 0.005))
        b(GREEN_LED, (0.032, 1.328, 0.491), (0.064, 0.006, 0.003))
        for dx in (-0.048, -0.072):
            cyl(STEEL, (dx, 1.326, 0.492), Z, 0.010, 0.014, 12, 0.002)
        b(AMBER, (-0.022, 1.339, 0.493), (0.009, 0.006, 0.004))
        # Engraved metallic 4.5 t payload plaque on passenger dash.
        b(ALLOY, (-0.340, 1.258, 0.514), (0.094, 0.034, 0.006), 0.002)
        b(INK, (-0.340, 1.258, 0.510), (0.084, 0.024, 0.003))
        # Stencil bars representing "4.5 t".
        for dx in (-0.028, -0.008, 0.012, 0.028):
            b(CHROME, (-0.340 + dx, 1.258, 0.508), (0.010, 0.014, 0.002))

    elif variant == 'lift':
        # Dual-axis inclinometer pod (roll / pitch) on upper dash.
        b(BLACK, (0.0, 1.332, 0.578), (0.205, 0.078, 0.118), 0.018)
        for dx in (0.048, -0.048):
            cyl(INK, (dx, 1.332, 0.518), Z, 0.031, 0.014, 20)
            ring(STEEL, (dx, 1.332, 0.511), Z, 0.031, 0.0035, 20, 5)
            b(AMBER, (dx, 1.332, 0.510), (0.042, 0.004, 0.003))
            b(CHROME, (dx, 1.341, 0.510), (0.018, 0.010, 0.003))
        # Auxiliary light toggle switch bank (6 switches + red master cover).
        b(CHARCOAL, (0.0, 1.274, 0.512), (0.195, 0.036, 0.024), 0.006)
        for i in range(6):
            tx = 0.075 - i * 0.030
            cyl(CHROME, (tx, 1.274, 0.494), Z, 0.0035, 0.018, 8)
            b(AMBER if i < 4 else GREEN_LED, (tx, 1.285, 0.499), (0.008, 0.004, 0.003))
        b(RED, (-0.082, 1.274, 0.496), (0.016, 0.022, 0.016), 0.004)
        # CB radio with coiled cord & hand microphone on passenger tunnel side.
        b(INK, (-0.155, 0.942, 0.340), (0.056, 0.068, 0.165), 0.008)
        b(LCD_BG, (-0.155, 0.946, 0.256), (0.038, 0.022, 0.005))
        b(GRAPHITE, (-0.186, 1.030, 0.315), (0.034, 0.086, 0.044), 0.010)
        b(RED, (-0.203, 1.040, 0.315), (0.006, 0.030, 0.012))
        tube(RUBBER, [(-0.155, 0.915, 0.260), (-0.188, 0.920, 0.245),
                      (-0.205, 0.960, 0.275), (-0.186, 0.992, 0.312)], 0.006, 8)

    elif variant == 'tracks':
        # Arctic auxiliary heater box + 4-pod track monitor on upper dash.
        b(CHARCOAL, (0.045, 1.326, 0.572), (0.135, 0.068, 0.115), 0.012)
        cyl(AMBER, (0.078, 1.326, 0.511), Z, 0.016, 0.014, 14, 0.003)
        b(RED, (0.015, 1.335, 0.513), (0.026, 0.016, 0.008), 0.002)
        b(AMBER_BRIGHT, (0.015, 1.314, 0.513), (0.026, 0.012, 0.006), 0.002)
        # Track pod status panel (FL/FR/RL/RR indicators).
        b(INK, (-0.115, 1.326, 0.572), (0.130, 0.068, 0.115), 0.012)
        b(LCD_BG, (-0.115, 1.326, 0.513), (0.104, 0.048, 0.005))
        for dx in (-0.028, 0.028):
            for dy in (-0.012, 0.012):
                b(LCD_GLOW, (-0.115 + dx, 1.326 + dy, 0.509), (0.026, 0.011, 0.004))
        # Extra insulated heavy-duty grab handles on A- and B-pillars.
        for s in (-1, 1):
            tube(BLACK, [
                (s * 0.742, 1.44, _windshield_z(1.44, -0.055)),
                (s * 0.708, 1.47, _windshield_z(1.47, -0.078)),
                (s * 0.708, 1.72, _windshield_z(1.72, -0.078)),
                (s * 0.742, 1.75, _windshield_z(1.75, -0.055)),
            ], 0.016, 10)
            tube(BLACK, [
                (s * 0.752, 1.36, -0.155),
                (s * 0.715, 1.39, -0.155),
                (s * 0.715, 1.66, -0.155),
                (s * 0.752, 1.69, -0.155),
            ], 0.015, 10)

    elif variant == 'six':
        # 6-wheel CTIS tire pressure panel on upper dash (3 axle pairs).
        b(CHARCOAL, (0.0, 1.330, 0.572), (0.235, 0.078, 0.125), 0.014)
        b(INK, (0.0, 1.330, 0.508), (0.215, 0.060, 0.008))
        for ax_i, dx in enumerate((0.068, 0.0, -0.068)):
            for row_j, dy in enumerate((0.014, -0.014)):
                cyl(ALLOY, (dx, 1.330 + dy, 0.502), Z, 0.011, 0.006, 14)
                b(GREEN_LED if ax_i < 2 else AMBER, (dx, 1.330 + dy, 0.498), (0.012, 0.004, 0.003))
        # Reinforced bulkhead with overhead expedition shelf behind 2nd row.
        b(GRAPHITE, (0.0, 1.665, -1.29), (1.46, 0.028, 0.34), 0.008)
        b(STEEL, (0.0, 1.695, -1.125), (1.46, 0.048, 0.016), 0.004)
        for s in (-1, 1):
            beam(STEEL, (s * 0.71, 1.46, -1.12), (s * 0.71, 1.66, -1.42), 0.024, 0.024, side=X)
            b(KHAKI, (s * 0.34, 1.745, -1.30), (0.46, 0.135, 0.25), 0.016)
            b(BLACK, (s * 0.34, 1.745, -1.30), (0.045, 0.145, 0.265), 0.004)

    if variant == 'tipper':
        # Heavy Tipper PTO & hydraulic dump control console on upper dash.
        b(CHARCOAL, (-0.015, 1.330, 0.570), (0.235, 0.082, 0.124), 0.014)
        b(INK, (-0.015, 1.330, 0.506), (0.218, 0.066, 0.008))
        for dx, col in ((0.062, GREEN_LED), (0.012, AMBER_BRIGHT), (-0.038, RED_BRIGHT)):
            cyl(CHROME, (-0.015 + dx, 1.345, 0.499), Z, 0.018, 0.007, 16)
            b(col, (-0.015 + dx, 1.312, 0.499), (0.022, 0.010, 0.006), 0.002)
        cyl(STEEL, (-0.095, 1.325, 0.495), Z, 0.010, 0.028, 12)
        cyl(RED_BRIGHT, (-0.095, 1.325, 0.478), Z, 0.014, 0.018, 12, 0.004)

    elif variant == 'plow':
        # Municipal snowplow / grader auxiliary switch bank & live [[screen]] bracket on upper dash.
        b(CHARCOAL, (-0.02, 1.316, 0.590), (0.140, 0.036, 0.088), 0.008)
        beam(STEEL, (-0.02, 1.330, 0.585), (-0.02, 1.405, 0.562), 0.034, 0.022, side=X, r=0.005)
        b(INK, (-0.02, 1.410, 0.556), (0.252, 0.168, 0.022), 0.010)
        b(GRAPHITE, (-0.02, 1.410, 0.547), (0.236, 0.152, 0.008), 0.004)
        for s in (-1, 1):
            b(INK, (-0.02 + s * 0.145, 1.410, 0.552), (0.030, 0.164, 0.018), 0.006)
        b(BLACK, (-0.20, 1.318, 0.560), (0.115, 0.046, 0.075), 0.008)
        for i, col in enumerate((AMBER_BRIGHT, GREEN_LED, RED_BRIGHT)):
            b(col, (-0.235 + i * 0.035, 1.318, 0.520), (0.018, 0.020, 0.008), 0.002)

    if variant == 'crane':
        # Hydraulic crane pressure manometers + outrigger toggles + E-stop.
        b(CHARCOAL, (-0.015, 1.330, 0.570), (0.245, 0.086, 0.128), 0.014)
        b(INK, (-0.015, 1.330, 0.504), (0.228, 0.070, 0.008))
        for dx in (0.064, 0.0, -0.064):
            cyl(CHROME, (-0.015 + dx, 1.345, 0.498), Z, 0.021, 0.008, 18)
            cyl(ALLOY, (-0.015 + dx, 1.345, 0.495), Z, 0.017, 0.004, 16)
            beam(RED, (-0.015 + dx, 1.345, 0.492), (-0.015 + dx - 0.009, 1.355, 0.492),
                 0.003, 0.003, side=Z)
        for i in range(4):
            tx = 0.068 - i * 0.036
            b(AMBER, (-0.015 + tx, 1.309, 0.498), (0.016, 0.016, 0.010), 0.003)
            cyl(CHROME, (-0.015 + tx, 1.309, 0.489), Z, 0.003, 0.015, 8)
        # Red mushroom emergency stop button on right of hydraulic panel.
        cyl(AMBER, (-0.112, 1.312, 0.498), Z, 0.015, 0.008, 14)
        cyl(RED_BRIGHT, (-0.112, 1.312, 0.488), Z, 0.013, 0.014, 14, 0.003)

    if cab_only:
        # 2-door cab rear bulkhead wall at Z = -0.22 with GLASS observation window.
        b(PAINT, (0.0, 0.965, -0.228), (1.600, 0.630, 0.058), 0.012)
        b(GRAPHITE, (0.0, 0.965, -0.196), (1.520, 0.580, 0.022), 0.008)
        b(PAINT, (0.0, 1.885, -0.228), (1.580, 0.110, 0.058), 0.012)
        for s in (-1, 1):
            b(PAINT, (s * 0.695, 1.560, -0.228), (0.210, 0.590, 0.058), 0.012)
            b(GRAPHITE, (s * 0.680, 1.560, -0.196), (0.175, 0.560, 0.022), 0.008)
        # Rear cab crane-sight window (GLASS) + rubber surround + exterior guard bars.
        pane = [
            (-0.585, 1.295, -0.232),
            (0.585, 1.295, -0.232),
            (0.585, 1.825, -0.232),
            (-0.585, 1.825, -0.232),
        ]
        m.face(GLASS, pane, -Z)
        for j in range(4):
            tube(INK, [pane[j - 1], pane[j]], 0.018, 8)
        for y_bar in (1.42, 1.56, 1.70):
            b(BLACK, (0.0, y_bar, -0.265), (1.18, 0.014, 0.014), 0.004)
        for x_bar in (-0.32, 0.0, 0.32):
            b(BLACK, (x_bar, 1.56, -0.265), (0.014, 0.53, 0.014), 0.004)


def add_interior(m, spec):
    """Build the detailed W464 1st-person cabin, dials, mirrors, seats and controls."""
    b, cyl, ring, tube, beam = m.box, m.cylinder, m.ring, m.tube, m.beam
    cab_only = bool(getattr(spec, 'crane', False) or getattr(spec, 'tipper', False))
    plow = bool(getattr(spec, 'plow', False))
    ext = float(getattr(spec, 'extension', 0.0))
    variant = getattr(spec, 'file', 'g350d')

    # --- 1. Static cabin shell, dash, console, pillars, headliner, cargo ---
    m.part('cabin', O, 'body')

    # Floor pan & footwell lining.
    if cab_only:
        b(CARPET, (0.0, 0.625, 0.275), (1.56, 0.062, 1.01), 0.010)
    else:
        b(CARPET, (0.0, 0.625, -0.70 - ext / 2.0), (1.56, 0.062, 2.94 + ext), 0.010)

    # Ribbed rubber floor mats (front, plus rear for 4-door variants).
    mat_rows = [(0.48, 0.44)] if cab_only else [(0.48, 0.44), (-0.44, 0.34)]
    for mz, mlen in mat_rows:
        for s in (-1, 1):
            mx = s * 0.435
            b(RUBBER, (mx, 0.660, mz), (0.44, 0.010, mlen), 0.004)
            for k in range(5):
                rz = mz - mlen * 0.36 + k * (mlen * 0.18)
                b(CHARCOAL, (mx, 0.667, rz), (0.38, 0.005, 0.016))
    # Angled firewall foot-rest / dead pedal & lower toe-board.
    beam(CARPET, (0.0, 0.655, 0.72), (0.0, 0.96, 0.84), 1.50, 0.036, side=X, r=0.008)
    beam(RUBBER, (0.64, 0.695, 0.71), (0.64, 0.855, 0.775), 0.095, 0.018, side=X, r=0.004)

    # Door sill trim & brushed steel kick plates.
    sill_z = 0.31 if cab_only else -0.14
    sill_len = 0.94 if cab_only else 1.84
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.768, 0.676, sill_z), (0.072, 0.044, sill_len), 0.008)
        b(STEEL, (s * 0.774, 0.700, 0.310), (0.044, 0.006, 0.76), 0.002)
        if not cab_only:
            b(STEEL, (s * 0.774, 0.700, -0.60), (0.044, 0.006, 0.72), 0.002)

    # Central transmission tunnel, armrest cubby, cupholders & handbrake.
    tun_back = -0.18 if cab_only else -0.50
    tun_fore = 0.62
    tun_len = tun_fore - tun_back
    tun_cz = 0.5 * (tun_back + tun_fore)
    b(CHARCOAL, (0.0, 0.792, tun_cz), (0.282, 0.305, tun_len), 0.032)
    b(LEATHER, (0.0, 0.968, -0.055), (0.236, 0.072, 0.255), 0.024)
    # Recessed dual cupholders.
    b(INK, (0.0, 0.942, 0.135), (0.220, 0.024, 0.135), 0.008)
    for cx in (-0.052, 0.052):
        cyl(RUBBER, (cx, 0.945, 0.135), Y, 0.038, 0.026, 20)
        ring(ALLOY, (cx, 0.957, 0.135), Y, 0.039, 0.003, 20, 5)
    # Parking brake lever (left-side of tunnel near driver).
    b(INK, (0.105, 0.948, 0.045), (0.034, 0.024, 0.185), 0.006)
    beam(LEATHER, (0.105, 0.955, -0.025), (0.105, 1.032, 0.145), 0.028, 0.030, side=X, r=0.009)
    cyl(CHROME, (0.105, 1.038, 0.158), unit(Z + 0.45 * Y), 0.008, 0.016, 10, 0.002)
    # Static 9G-Tronic shift gate surround & adjacent transfer-case lever.
    b(STEEL, (0.040, 0.944, 0.250), (0.088, 0.014, 0.125), 0.004)
    b(INK, (0.040, 0.949, 0.250), (0.068, 0.008, 0.104), 0.003)
    # Static transfer-case (low-range H-N-L) lever right beside main shifter.
    b(RUBBER, (-0.062, 0.958, 0.268), (0.056, 0.036, 0.064), 0.012)
    beam(STEEL, (-0.062, 0.955, 0.268), (-0.066, 1.055, 0.286), 0.011, 0.011, side=X)
    cyl(LEATHER, (-0.067, 1.072, 0.289), unit(Y + 0.18 * Z), 0.018, 0.038, 14, 0.006)
    cyl(ALLOY, (-0.068, 1.091, 0.292), unit(Y + 0.18 * Z), 0.012, 0.004, 12)

    # Interior A-, B-, (and C-, D- for 4-door) pillar trim + grab handles.
    for s in (-1, 1):
        # A-pillar interior cladding following windscreen rake.
        beam(GRAPHITE,
             (s * 0.772, 1.280, _windshield_z(1.280, -0.024)),
             (s * 0.772, 1.925, _windshield_z(1.925, -0.024)),
             0.048, 0.056, side=X, r=0.012)
        # B-pillar interior trim + seatbelt height adjuster track.
        b(GRAPHITE, (s * 0.782, 1.300, -0.157), (0.040, 1.23, 0.084), 0.010)
        b(INK, (s * 0.764, 1.480, -0.157), (0.012, 0.22, 0.024), 0.003)
        if not cab_only:
            # C-pillar trim & D-pillar trim.
            b(GRAPHITE, (s * 0.782, 1.300, -1.064), (0.040, 1.23, 0.086), 0.010)
            b(GRAPHITE, (s * 0.782, 1.300, -2.142 - ext), (0.042, 1.23, 0.130), 0.010)
            # Static rear-door interior door cards (armrest, pull, pocket).
            b(GRAPHITE, (s * 0.790, 0.945, -0.610), (0.040, 0.580, 0.830), 0.016)
            b(BLACK, (s * 0.742, 1.025, -0.695), (0.102, 0.052, 0.390), 0.014)
            b(INK, (s * 0.758, 0.765, -0.580), (0.048, 0.115, 0.360), 0.010)
            b(ALLOY, (s * 0.764, 1.135, -0.420), (0.016, 0.026, 0.088), 0.004)
        # Roof-rail side assist handle above passenger (and rear doors if 4-door).
        if s == -1:
            tube(BLACK, [(s * 0.745, 1.895, 0.20), (s * 0.720, 1.868, 0.18),
                         (s * 0.720, 1.868, -0.02), (s * 0.745, 1.895, -0.04)], 0.011, 8)
        if not cab_only:
            tube(BLACK, [(s * 0.745, 1.895, -0.45), (s * 0.720, 1.868, -0.47),
                         (s * 0.720, 1.868, -0.67), (s * 0.745, 1.895, -0.69)], 0.011, 8)

    # Headliner, overhead console, dome lamp & sun visors.
    hl_back = -0.19 if cab_only else (-2.18 - ext)
    hl_fore = 0.56
    b(HEADLINER, (0.0, 1.930, 0.5 * (hl_back + hl_fore)), (1.56, 0.026, hl_fore - hl_back), 0.008)
    # Overhead console with map lights & dome diffuser.
    b(CHARCOAL, (0.0, 1.908, 0.435), (0.285, 0.032, 0.175), 0.010)
    b(ALLOY, (0.0, 1.892, 0.415), (0.110, 0.008, 0.056), 0.003)
    for sx in (-0.085, 0.085):
        cyl(CHROME, (sx, 1.892, 0.465), Y, 0.014, 0.008, 12)
    # Driver & passenger sun visors.
    for s in (-1, 1):
        b(HEADLINER, (s * 0.425, 1.896, 0.515), (0.435, 0.020, 0.138), 0.008)
        cyl(BLACK, (s * 0.655, 1.905, 0.535), X, 0.007, 0.055, 8)
        b(BLACK, (s * 0.195, 1.908, 0.535), (0.024, 0.022, 0.024), 0.004)

    # --- Utilitarian W464 Dashboard (торпеда) ---
    b(GRAPHITE, (0.0, 1.155, 0.680), (1.560, 0.235, 0.285), 0.032)
    b(BLACK, (0.0, 1.272, 0.676), (1.575, 0.068, 0.320), 0.022)
    # Lower knee bolster & under-dash valence.
    b(CHARCOAL, (0.0, 1.020, 0.640), (1.520, 0.095, 0.180), 0.018)
    # Deep instrument binnacle hood over the gauges (X = +0.435).
    b(BLACK, (0.435, 1.358, 0.578), (0.455, 0.042, 0.215), 0.016)
    for sx in (-0.218, 0.218):
        b(BLACK, (0.435 + sx, 1.298, 0.578), (0.032, 0.140, 0.205), 0.012)
    b(INK, (0.435, 1.292, 0.526), (0.410, 0.132, 0.030), 0.008)
    # Static steering column shroud & twin turn/wiper stalks (do not spin with wheel).
    col_hub = np.array([0.434, 1.244, 0.429])
    col_axis = unit(Z - 0.415 * Y)
    tube(CHARCOAL, [col_hub + 0.045 * col_axis, col_hub + 0.220 * col_axis], 0.050, 16)
    cyl(STEEL, (0.335, 1.205, 0.482), Z, 0.016, 0.016, 14, 0.003)
    # Left multifunction stalk & right cruise/column stalk.
    stalk_base = col_hub + 0.075 * col_axis
    tube(BLACK, [stalk_base + 0.042 * X, stalk_base + 0.138 * X + 0.022 * Y - 0.012 * Z], 0.0075, 8)
    cyl(CHARCOAL, stalk_base + 0.145 * X + 0.024 * Y - 0.013 * Z, X, 0.010, 0.026, 10, 0.003)
    tube(BLACK, [stalk_base - 0.042 * X, stalk_base - 0.125 * X + 0.020 * Y - 0.010 * Z], 0.0070, 8)

    # Signature massive W464 passenger grab handle at X = -0.45.
    tube(BLACK, [(-0.655, 1.216, 0.548), (-0.640, 1.216, 0.478),
                 (-0.260, 1.216, 0.478), (-0.245, 1.216, 0.548)], 0.019, 12)
    for gx in (-0.655, -0.245):
        b(STEEL, (gx, 1.216, 0.538), (0.040, 0.048, 0.022), 0.005)
        cyl(CHROME, (gx, 1.216, 0.525), Z, 0.005, 0.008, 6)
    # Passenger glovebox door & horizontal latch.
    b(CHARCOAL, (-0.455, 1.102, 0.540), (0.455, 0.145, 0.022), 0.008)
    b(INK, (-0.455, 1.152, 0.527), (0.092, 0.020, 0.012), 0.004)
    b(ALLOY, (-0.455, 1.152, 0.520), (0.078, 0.010, 0.004))

    # 4 round turbine air vents with silver bezels.
    _air_vent(m, (0.690, 1.215, 0.538), 0.041)
    _air_vent(m, (0.128, 1.224, 0.506), 0.039)
    _air_vent(m, (-0.128, 1.224, 0.506), 0.039)
    _air_vent(m, (-0.690, 1.215, 0.538), 0.041)

    # Central console stack: 3 diff locks, tactical DIN unit, HVAC dials.
    b(INK, (0.0, 1.108, 0.532), (0.382, 0.335, 0.115), 0.018)
    b(CHARCOAL, (0.0, 1.108, 0.482), (0.352, 0.310, 0.026), 0.010)
    # 3 iconic G-Class differential lock switches between the center vents.
    b(INK, (0.0, 1.226, 0.486), (0.168, 0.048, 0.018), 0.005)
    for idx, dx in enumerate((0.050, 0.0, -0.050)):
        b(ALLOY, (dx, 1.226, 0.476), (0.036, 0.034, 0.012), 0.003)
        b(BLACK, (dx, 1.226, 0.470), (0.029, 0.026, 0.010), 0.003)
        # Red / amber active indicator bars on each diff lock switch.
        b(RED_BRIGHT if idx == 0 else AMBER_BRIGHT, (dx, 1.233, 0.464), (0.020, 0.005, 0.004))
        b(AMBER, (dx, 1.219, 0.464), (0.014, 0.004, 0.003))
    # Tactical 24V DIN radio / display unit.
    b(BLACK, (0.0, 1.132, 0.474), (0.315, 0.108, 0.024), 0.006)
    b(LCD_BG, (0.018, 1.135, 0.461), (0.205, 0.076, 0.006), 0.002)
    b(LCD_GLOW, (0.018, 1.152, 0.457), (0.175, 0.010, 0.002))
    b(GREEN_LED, (-0.098, 1.164, 0.460), (0.010, 0.006, 0.004))
    for dy in (0.024, 0.0, -0.024):
        b(STEEL, (-0.125, 1.132 + dy, 0.460), (0.024, 0.014, 0.008), 0.002)
    cyl(STEEL, (0.138, 1.132, 0.459), Z, 0.013, 0.016, 14, 0.003)
    # 3 rotary climate control dials + hazard button.
    for dx in (-0.098, 0.0, 0.098):
        cyl(BLACK, (dx, 1.022, 0.468), Z, 0.026, 0.018, 18, 0.004)
        ring(ALLOY, (dx, 1.022, 0.461), Z, 0.025, 0.003, 18, 5)
        b(CHROME, (dx, 1.031, 0.458), (0.004, 0.014, 0.004))
    b(RED_BRIGHT, (0.0, 1.066, 0.466), (0.026, 0.018, 0.010), 0.003)
    # Lower 24V auxiliary socket & rocker strip.
    cyl(STEEL, (-0.115, 0.968, 0.468), Z, 0.013, 0.012, 12)
    cyl(INK, (-0.115, 0.968, 0.464), Z, 0.009, 0.008, 12)
    for dx in (-0.04, 0.0, 0.04, 0.08):
        b(BLACK, (dx, 0.968, 0.468), (0.024, 0.020, 0.010), 0.003)

    # --- Cargo bay & mesh bulkhead (for 4-door variants) ---
    if not cab_only:
        # Steel mesh bulkhead behind 2nd row (Z = -1.10).
        b(GRAPHITE, (0.0, 0.965, -1.105), (1.50, 0.56, 0.028), 0.008)
        b(STEEL, (0.0, 1.255, -1.105), (1.52, 0.036, 0.034), 0.006)
        b(STEEL, (0.0, 1.885, -1.105), (1.50, 0.032, 0.034), 0.006)
        for s in (-1, 1):
            b(STEEL, (s * 0.740, 1.570, -1.105), (0.032, 0.64, 0.034), 0.006)
        # Open wire-mesh lattice (keeps cab_mirror sightline clear!).
        for x_bar in np.linspace(-0.66, 0.66, 13):
            b(CHARCOAL, (x_bar, 1.570, -1.105), (0.007, 0.60, 0.007))
        for y_bar in np.linspace(1.33, 1.82, 6):
            b(CHARCOAL, (0.0, y_bar, -1.105), (1.44, 0.007, 0.007))

        # Cargo bay deck floor with 4 longitudinal aluminum L-track tie-down rails.
        cargo_fore = -1.13
        cargo_back = -2.18 - ext
        cargo_len = cargo_fore - cargo_back
        cargo_cz = 0.5 * (cargo_fore + cargo_back)
        b(CHARCOAL, (0.0, 0.672, cargo_cz), (1.50, 0.032, cargo_len), 0.006)
        for rx in (-0.48, -0.18, 0.18, 0.48):
            b(ALLOY, (rx, 0.690, cargo_cz), (0.034, 0.008, cargo_len - 0.08), 0.002)
            for tz in np.linspace(cargo_back + 0.14, cargo_fore - 0.14, 5 if ext else 4):
                ring(STEEL, (rx, 0.700, tz), X, 0.014, 0.0035, 12, 5)
        # Stainless rear loading sill lip.
        b(ALLOY, (0.0, 0.692, cargo_back + 0.03), (1.12, 0.012, 0.065), 0.003)

        # Inner wheel-arch housings & side storage niches above them.
        for s in (-1, 1):
            b(CARPET, (s * 0.675, 0.840, cargo_cz), (0.185, 0.315, cargo_len - 0.04), 0.022)
            b(GRAPHITE, (s * 0.758, 1.240, cargo_cz), (0.045, 0.500, cargo_len - 0.06), 0.010)
            # Side storage cubby recess + retention bar.
            b(INK, (s * 0.742, 1.155, -1.66 - ext / 2.0), (0.032, 0.210, 0.68 + ext * 0.5), 0.008)
            b(STEEL, (s * 0.718, 1.115, -1.66 - ext / 2.0), (0.010, 0.012, 0.64 + ext * 0.5), 0.003)
        # Left cargo fire extinguisher & right recovery tool box.
        cyl(RED, (0.645, 1.105, -1.96 - ext), Y, 0.052, 0.305, 16, 0.012)
        cyl(BLACK, (0.645, 1.275, -1.96 - ext), Y, 0.020, 0.048, 12)
        b(KHAKI, (-0.645, 1.075, -1.84 - ext), (0.125, 0.165, 0.340), 0.014)
        b(BLACK, (-0.645, 1.075, -1.84 - ext), (0.132, 0.026, 0.348), 0.004)

    # Variant-specific instrumentation & 2-door cab rear wall.
    _add_variant_interior(m, variant, cab_only, ext)

    # Live [[screen]] anchor + RPM mini-needle for Utility Plow grade display.
    if plow:
        scr_c = np.array([-0.02, 1.410, 0.542])
        m.part('cab_grade', scr_c, 'body')
        b(LCD_BG, scr_c + 0.002 * Z, (0.220, 0.140, 0.004))
        rev_c = scr_c + np.array([-0.080, -0.048, -0.0035])
        m.part('cab_grade_rev', rev_c, 'body')
        beam(NEEDLE_ORANGE, rev_c, rev_c + np.array([0.008, 0.006, 0.0]), 0.0022, 0.002, side=Z)
        m.part('cab_grade_rev_axis', rev_c + 0.10 * Z, 'cab_grade_rev')
        m.active = 'body'

    # --- 2. Instrument cluster dial assembly ('cab_dial') ---
    m.part('cab_dial', (0.435, 1.292, 0.503), 'body')
    r0 = unit(X - Y)  # -135 deg from +Y (7:30 o'clock = zero mark)
    for gx, is_rev in ((0.525, False), (0.345, True)):
        cyl(INK, (gx, 1.292, 0.505), Z, 0.064, 0.012, 32)
        ring(ALLOY, (gx, 1.292, 0.493), Z, 0.063, 0.0045, 32, 6)
        ring(GRAPHITE, (gx, 1.292, 0.497), Z, 0.057, 0.003, 28, 5)
        # 270-degree dial scale ticks matching clockwise +Z rotation from r0.
        for step in range(25):
            deg = step * (270.0 / 24.0)
            d = _rodrigues(r0, Z, deg)
            major = (step % 2 == 0)
            r_in = 0.043 if major else 0.048
            r_out = 0.055
            col = RED_BRIGHT if (is_rev and deg >= 210.0) else (CHROME if major else ZINC)
            p0 = np.array([gx, 1.292, 0.498]) + d * r_in
            p1 = np.array([gx, 1.292, 0.498]) + d * r_out
            beam(col, p0, p1, 0.0026 if major else 0.0016, 0.0025, side=Z)

    # Central on-board computer mini-screen between speedo & tach.
    b(INK, (0.435, 1.289, 0.502), (0.052, 0.060, 0.008), 0.002)
    b(LCD_BG, (0.435, 1.289, 0.497), (0.044, 0.050, 0.004))
    b(LCD_GLOW, (0.435, 1.303, 0.494), (0.034, 0.006, 0.002))
    b(CHROME, (0.435, 1.289, 0.494), (0.030, 0.005, 0.002))
    b(AMBER, (0.435, 1.276, 0.494), (0.024, 0.005, 0.002))

    # Two small auxiliary gauges (coolant temperature & fuel) below mini-screen.
    for sx, needle_deg in ((0.455, 125.0), (0.415, 165.0)):
        cyl(INK, (sx, 1.236, 0.502), Z, 0.017, 0.008, 20)
        ring(ALLOY, (sx, 1.236, 0.496), Z, 0.0165, 0.002, 20, 5)
        for deg in (0.0, 90.0, 180.0, 270.0):
            d = _rodrigues(r0, Z, deg)
            beam(RED_BRIGHT if deg == 270.0 else CHROME,
                 np.array([sx, 1.236, 0.497]) + d * 0.010,
                 np.array([sx, 1.236, 0.497]) + d * 0.014,
                 0.0015, 0.002, side=Z)
        dn = _rodrigues(r0, Z, needle_deg)
        beam(NEEDLE_ORANGE,
             np.array([sx, 1.236, 0.495]),
             np.array([sx, 1.236, 0.495]) + dn * 0.012,
             0.0018, 0.002, side=Z)

    # --- 3. Animated gauge needles ('cab_needle_speed', 'cab_needle_rev') ---
    for name, nx in (('cab_needle_speed', 0.525), ('cab_needle_rev', 0.345)):
        piv = np.array([nx, 1.292, 0.490])
        m.part(name, piv, 'body')
        cyl(BLACK, piv, Z, 0.0085, 0.007, 16, 0.002)
        cyl(ALLOY, piv - 0.003 * Z, Z, 0.0045, 0.003, 12)
        # Drawn at -135 deg = unit(+X - Y); +Z turn(0..270) sweeps clockwise.
        beam(NEEDLE_ORANGE, piv - 0.011 * r0, piv + 0.052 * r0, 0.0034, 0.0030, side=Z)
        m.part(name + '_axis', piv + 0.1 * Z, name)

    # --- 4. Dashboard telltales ('cab_tell_brake', 'cab_tell_beacon') ---
    for name, tx, col in (
        ('cab_tell_brake', 0.465, (LAMP, RED_BRIGHT)),
        ('cab_tell_beacon', 0.405, (BEACON, AMBER_BRIGHT)),
    ):
        piv = np.array([tx, 1.325, 0.492])
        m.part(name, piv, 'body')
        b(INK, piv + 0.003 * Z, (0.017, 0.013, 0.006), 0.002)
        b(col, piv, (0.013, 0.009, 0.005), 0.0015)

    # --- 5. Interior rear-view mirror ('cab_mirror') with real MIRROR slot ---
    mir_piv = np.array([0.0, 1.854, 0.552])
    mir_n = unit(0.18 * X - 0.12 * Y - Z)
    mu, mv, mn = _plane_basis(mir_n)
    m.part('cab_mirror', mir_piv, 'body')
    # Stalk from windscreen header to ball joint on mirror back.
    tube(BLACK, [mir_piv - 0.018 * mn, np.array([0.0, 1.916, 0.600])], 0.011, 10)
    b(INK, (0.0, 1.920, 0.604), (0.044, 0.022, 0.036), 0.006)
    # Contoured housing aligned with the mirror normal, sitting strictly behind glass.
    b(BLACK, mir_piv - 0.008 * mn, (0.236, 0.074, 0.030), 0.012, axes=(mu, mv, mn))
    # Anti-glare flip tab underneath.
    b(GRAPHITE, mir_piv - 0.042 * mv - 0.006 * mn, (0.034, 0.016, 0.012), 0.004, axes=(mu, mv, mn))
    # Exact 2-triangle reflective glass plane (MIRROR, slot 11).
    _mirror_quad(m, mir_piv + 0.009 * mn, mn, 0.106, 0.028)

    # --- 6. Hanging ignition key fob ('cab_key_fob') ---
    fob_piv = np.array([0.335, 1.205, 0.475])
    m.part('cab_key_fob', fob_piv, 'body')
    b(BLACK, fob_piv, (0.018, 0.022, 0.014), 0.004)
    ring(CHROME, fob_piv - 0.015 * Y, Z, 0.0085, 0.0018, 14, 5)
    b(LEATHER, fob_piv - 0.040 * Y, (0.024, 0.036, 0.007), 0.003)
    b(ALLOY, fob_piv - 0.042 * Y - 0.004 * Z, (0.014, 0.016, 0.002))
    m.part('cab_key_fob_tip', fob_piv - 0.058 * Y, 'cab_key_fob')

    # --- 7. B-pillar seatbelts ('cab_belt_l', 'cab_belt_r') ---
    for name, sx in (('cab_belt_l', 0.775), ('cab_belt_r', -0.775)):
        bpiv = np.array([sx, 1.48, -0.11])
        s = 1 if sx > 0 else -1
        m.part(name, bpiv, 'body')
        # Upper D-ring anchor loop.
        b(CHARCOAL, bpiv + s * 0.008 * X, (0.016, 0.042, 0.048), 0.005)
        b(STEEL, bpiv - s * 0.004 * X, (0.008, 0.028, 0.052), 0.003)
        # Hanging dark seatbelt webbing strap (0.26 m long).
        b(CHARCOAL, bpiv - 0.130 * Y - s * 0.005 * X, (0.006, 0.255, 0.046), 0.002)
        # Metal buckle latch tongue near lower tip.
        b(BLACK, bpiv - 0.232 * Y - s * 0.005 * X, (0.014, 0.038, 0.048), 0.004)
        b(CHROME, bpiv - 0.254 * Y - s * 0.005 * X, (0.005, 0.022, 0.030), 0.002)
        m.part(name + '_tip', bpiv - 0.26 * Y, name)

    # --- 8. Seats ---
    seat_specs = [
        ('driver_seat', 0.434, 0.103, -1),
        ('passenger', -0.434, 0.103, 1),
    ]
    if not cab_only:
        seat_specs.extend([
            ('seat_rl', 0.434, -0.792, -1),
            ('seat_rr', -0.434, -0.792, 1),
        ])
    for sname, sx, sz, bside in seat_specs:
        # Drive_Truck is rooted at the pedestal, not the cushion surface.
        # Keep the upholstery in body coordinates and lower only the driver's rig.
        anchor_y = 0.726 if sname == 'driver_seat' else 0.875
        m.part(sname, (sx, anchor_y, sz), 'body')
        _seat_geometry(m, sx, sz, bside)

    # --- 9. 3-spoke steering wheel ('steering') ---
    hub = np.array([0.434, 1.244, 0.429])
    s_axis = unit(Z - 0.415 * Y)
    m.part('steering', hub, 'body')
    ring(LEATHER, hub, s_axis, 0.175, 0.0175, 64, 12)
    # 12 o'clock centering stripe on top of rim.
    up_spoke = unit(np.cross(s_axis, X))
    b(AMBER, hub + 0.175 * up_spoke, (0.016, 0.037, 0.037), 0.005)
    # 3 contoured spokes + metallic inserts.
    for d in (-X, X, -up_spoke):
        tube(GRAPHITE, [hub, hub + d * 0.165], 0.021, 10)
        tube(ALLOY, [hub + d * 0.068 - 0.008 * s_axis, hub + d * 0.145 - 0.008 * s_axis], 0.008, 8)
    # Central airbag boss + silver bezel + 3-pointed star.
    cyl(CHARCOAL, hub, s_axis, 0.064, 0.048, 20, 0.009)
    ring(ALLOY, hub - 0.023 * s_axis, s_axis, 0.056, 0.003, 24, 5)
    _mini_star(m, hub - 0.026 * s_axis, -s_axis, 0.024)
    m.part('steering_axis', hub + s_axis * 0.12, 'steering')
    m.part('steering_grip_l', hub + 0.175 * X, 'steering')
    m.part('steering_grip_r', hub - 0.175 * X, 'steering')

    # --- 10. 9G-Tronic gear shifter ('cab_shifter') ---
    sh_piv = np.array([0.04, 0.94, 0.25])
    sh_grip = sh_piv + np.array([0.0, 0.18, 0.02])
    m.part('cab_shifter', sh_piv, 'body')
    # Pleated leather boot + chrome shaft + sculpted grip head.
    m.lathe(LEATHER, sh_piv + 0.005 * Y, Y, [
        (0.0, 0.042), (0.020, 0.036), (0.038, 0.028),
        (0.056, 0.023), (0.072, 0.016), (0.078, 0.010),
    ], 16)
    beam(CHROME, sh_piv + 0.065 * Y, sh_grip - 0.028 * Y, 0.014, 0.014, side=X)
    b(LEATHER, sh_grip - 0.010 * Y, (0.044, 0.052, 0.052), 0.016)
    b(ALLOY, sh_grip + 0.014 * Y, (0.032, 0.008, 0.036), 0.003)
    b(STEEL, sh_grip - 0.010 * Y + 0.026 * Z, (0.022, 0.024, 0.008), 0.003)
    m.part('cab_shifter_axis', sh_piv + np.array([0.0, 0.045, -0.09]), 'cab_shifter')
    m.part('cab_shifter_axis2', sh_piv + np.array([0.08, -0.05, -0.03]), 'cab_shifter')
    m.part('cab_shifter_grip', sh_grip, 'cab_shifter')
    m.part('cab_shifter_grip_back', sh_grip + np.array([0.0, 0.0, -0.05]), 'cab_shifter')
    m.part('cab_shifter_grip_up', sh_grip + np.array([0.0, 0.05, 0.0]), 'cab_shifter')

    # --- 11. Pedals ('cab_pedal_brake', 'cab_pedal_throttle') ---
    # Brake pedal (left of driver foot pair, X = +0.458).
    bp = np.array([0.458, 0.917, 0.748])
    bpad = bp - 0.194 * Y - 0.084 * Z
    m.part('cab_pedal_brake', bp, 'body')
    tube(BLACK, [bp, bp - 0.110 * Y - 0.035 * Z, bpad], 0.011, 8)
    b(RUBBER, bpad, (0.096, 0.072, 0.018), 0.006)
    for dy in (-0.020, 0.0, 0.020):
        b(STEEL, bpad + np.array([0.0, dy, -0.010]), (0.078, 0.006, 0.004))
    m.part('cab_pedal_brake_pad', bpad, 'cab_pedal_brake')
    # Top-hung pedal: (-X) x (0, -0.194, -0.084) = (0, -0.084, +0.194) -> +deg presses forward-down.
    m.part('cab_pedal_brake_axis', bp - 0.12 * X, 'cab_pedal_brake')

    # Throttle pedal (right of driver foot pair, X = +0.306).
    tp = np.array([0.306, 0.917, 0.748])
    tpad = tp - 0.194 * Y - 0.084 * Z
    m.part('cab_pedal_throttle', tp, 'body')
    tube(BLACK, [tp, tp - 0.115 * Y - 0.035 * Z, tpad], 0.010, 8)
    b(RUBBER, tpad, (0.054, 0.112, 0.016), 0.005)
    for dx in (-0.012, 0.0, 0.012):
        b(STEEL, tpad + np.array([dx, 0.0, -0.009]), (0.005, 0.092, 0.004))
    m.part('cab_pedal_throttle_pad', tpad, 'cab_pedal_throttle')
    m.part('cab_pedal_throttle_axis', tp - 0.12 * X, 'cab_pedal_throttle')

    m.active = 'body'


def add_engine_bay(m, spec):
    """Build the OM 656 inline-6 diesel engine bay on 'body' under the hood.

    Envelope strictly inside Z = 0.88..2.02, Y = 0.65..1.24 (<= 1.215 ahead of
    Z = 1.75), X = -0.58..+0.58, staying inside |X| <= 0.42 below Y = 1.02 so
    it clears the front wheel arches.
    """
    b, cyl, ring, tube, beam = m.box, m.cylinder, m.ring, m.tube, m.beam
    m.active = 'body'

    # --- 1. Firewall & inner side aprons ---
    b(CHARCOAL, (0.0, 0.945, 0.895), (1.12, 0.51, 0.032), 0.008)
    b(STEEL, (0.0, 0.960, 0.914), (0.82, 0.36, 0.010), 0.003)
    # Brake booster drum & master cylinder on driver firewall (X = +0.36).
    cyl(BLACK, (0.355, 1.085, 0.955), Z, 0.095, 0.072, 20, 0.012)
    cyl(CAST_AL, (0.355, 1.085, 1.045), Z, 0.026, 0.110, 14, 0.005)
    b(COOLANT_TANK, (0.355, 1.132, 1.045), (0.048, 0.042, 0.076), 0.008)
    cyl(BLACK, (0.355, 1.158, 1.045), Y, 0.016, 0.012, 12)
    # Inner fender apron shelves above wheel wells (Y = 1.01..1.05).
    for s in (-1, 1):
        b(GRAPHITE, (s * 0.512, 1.028, 1.45), (0.124, 0.026, 1.04), 0.006)
        b(INK, (s * 0.568, 1.115, 1.45), (0.016, 0.180, 1.04), 0.004)
    # Front upper radiator slam panel / core support bar.
    b(BLACK, (0.0, 1.192, 1.975), (1.14, 0.036, 0.074), 0.008)
    b(STEEL, (0.0, 1.202, 1.995), (0.095, 0.026, 0.036), 0.005)

    # --- 2. OM 656 Inline-6 Diesel Engine Block, Head & Valve Cover ---
    # Oil pan & lower crankcase (Y = 0.66..0.77).
    b(GRAPHITE, (0.0, 0.715, 1.38), (0.255, 0.115, 0.68), 0.016)
    # Cast-aluminum engine block (Y = 0.77..0.99).
    b(CAST_AL, (0.0, 0.880, 1.38), (0.275, 0.220, 0.69), 0.018)
    # Cylinder head (Y = 0.99..1.09).
    b(ZINC, (0.0, 1.040, 1.38), (0.290, 0.102, 0.70), 0.014)
    # Black composite valve cover & acoustic shroud (top at Y = 1.185).
    b(BLACK, (0.0, 1.132, 1.38), (0.268, 0.096, 0.68), 0.022)
    for dx in (-0.078, 0.0, 0.078):
        b(STEEL, (dx, 1.183, 1.38), (0.016, 0.008, 0.60), 0.003)
    # Oil filler cap & dipstick handle.
    cyl(CHARCOAL, (0.055, 1.196, 1.625), Y, 0.028, 0.022, 16, 0.004)
    ring(AMBER, (0.145, 1.148, 1.56), Z, 0.014, 0.0035, 14, 5)

    # 6 high-pressure common-rail fuel pipes along the left-top edge.
    cyl(STEEL, (0.158, 1.120, 1.38), Z, 0.013, 0.59, 12, 0.003)
    for zc in np.linspace(1.11, 1.64, 6):
        tube(ALLOY, [
            (0.158, 1.126, zc),
            (0.145, 1.178, zc),
            (0.088, 1.186, zc),
            (0.068, 1.168, zc),
        ], 0.0045, 6)

    # Left-side intake plenum / manifold with 6 runners (+X side).
    cyl(CHARCOAL, (0.245, 1.068, 1.38), Z, 0.048, 0.60, 16, 0.012)
    for zc in np.linspace(1.12, 1.64, 6):
        tube(GRAPHITE, [(0.230, 1.068, zc), (0.175, 1.078, zc), (0.142, 1.055, zc)], 0.018, 8)

    # Right-side exhaust manifold & two-stage turbocharger (-X side).
    b(IRON_HEAT, (-0.195, 1.015, 1.38), (0.072, 0.066, 0.56), 0.014)
    for zc in np.linspace(1.13, 1.63, 6):
        tube(IRON_HEAT, [(-0.145, 1.030, zc), (-0.195, 1.015, zc)], 0.016, 8)
    # Twin turbo snail housings (hot turbine + aluminum compressor).
    cyl(IRON_HEAT, (-0.275, 1.035, 1.30), Z, 0.068, 0.082, 18, 0.012)
    cyl(CAST_AL, (-0.275, 1.035, 1.41), Z, 0.072, 0.095, 18, 0.014)
    ring(ALLOY, (-0.275, 1.035, 1.462), Z, 0.042, 0.007, 16, 6)
    # Charge-air boost pipe from turbo compressor forward to intercooler.
    tube(STEEL, [(-0.275, 1.102, 1.41), (-0.295, 1.148, 1.56),
                 (-0.285, 1.120, 1.76), (-0.260, 1.010, 1.88)], 0.026, 10)
    # Exhaust downpipe heading rearward toward underbody exhaust.
    tube(IRON_HEAT, [(-0.275, 1.015, 1.24), (-0.295, 0.910, 1.10), (-0.310, 0.720, 0.98)], 0.030, 10)

    # Cyclonic airbox + black intake duct routing to left fender / snorkel!
    b(BLACK, (0.435, 1.115, 1.52), (0.205, 0.145, 0.275), 0.018)
    for dz in (-0.09, 0.09):
        b(STEEL, (0.334, 1.145, 1.52 + dz), (0.012, 0.032, 0.016), 0.003)
    # Duct from airbox across front of engine to turbo inlet.
    tube(RUBBER, [(0.420, 1.155, 1.64), (0.335, 1.182, 1.74),
                  (0.050, 1.188, 1.77), (-0.220, 1.168, 1.66), (-0.275, 1.065, 1.47)], 0.030, 12)
    for hx in (0.25, -0.15):
        ring(ALLOY, (hx, 1.184, 1.76), X, 0.031, 0.004, 14, 5)
    # Snorkel feed duct exiting into left wing panel (aligns with snorkel at Z=1.48).
    tube(RUBBER, [(0.495, 1.148, 1.48), (0.558, 1.168, 1.48)], 0.032, 12)
    ring(ALLOY, (0.538, 1.161, 1.48), X, 0.034, 0.004, 14, 5)

    # Front belt drive, pulleys & alternator (Z = 1.74..1.79).
    cyl(INK, (0.0, 0.855, 1.755), Z, 0.072, 0.034, 18, 0.004)
    cyl(STEEL, (0.0, 1.020, 1.755), Z, 0.046, 0.028, 16, 0.004)
    cyl(CAST_AL, (-0.205, 0.995, 1.685), Z, 0.056, 0.115, 16, 0.010)
    cyl(STEEL, (-0.205, 0.995, 1.755), Z, 0.028, 0.024, 14, 0.003)
    tube(RUBBER, [(0.0, 0.785, 1.755), (0.068, 0.870, 1.755), (0.042, 1.058, 1.755),
                  (-0.215, 1.022, 1.755), (-0.195, 0.965, 1.755), (-0.065, 0.840, 1.755),
                  (0.0, 0.785, 1.755)], 0.008, 6)

    # --- 3. Front Radiator, Diffuser Shroud & 7-Blade Cooling Fan ---
    b(STEEL, (0.0, 0.945, 1.955), (0.78, 0.44, 0.054), 0.010)
    b(CHARCOAL, (0.0, 0.945, 1.955), (0.72, 0.37, 0.062), 0.004)
    b(ALLOY, (0.0, 1.158, 1.955), (0.78, 0.038, 0.064), 0.008)
    cyl(CHROME, (-0.275, 1.186, 1.955), Y, 0.024, 0.018, 14, 0.003)
    # Upper radiator coolant hose to thermostat housing.
    tube(RUBBER, [(0.220, 1.145, 1.94), (0.210, 1.152, 1.82), (0.110, 1.110, 1.72)], 0.022, 10)
    # Fan shroud / diffuser & 7-blade cooling fan.
    b(INK, (0.0, 0.945, 1.905), (0.72, 0.41, 0.036), 0.008)
    ring(BLACK, (0.0, 0.945, 1.878), Z, 0.195, 0.018, 28, 6)
    cyl(CHARCOAL, (0.0, 0.945, 1.868), Z, 0.055, 0.036, 16, 0.006)
    for k in range(7):
        ang = 2.0 * pi * k / 7.0
        d = np.array([cos(ang), sin(ang), 0.0])
        t = np.cross(Z, d)
        blade_axes = (d, unit(t + 0.38 * Z), unit(Z - 0.38 * t))
        b(GRAPHITE, np.array([0.0, 0.945, 1.868]) + 0.122 * d,
          (0.132, 0.044, 0.008), 0.002, axes=blade_axes)

    # --- 4. Pressurized Coolant Expansion Tank (right rear bay, X = -0.45) ---
    cyl(COOLANT_TANK, (-0.455, 1.115, 1.12), Y, 0.088, 0.125, 18, 0.028)
    cyl(BLACK, (-0.455, 1.192, 1.12), Y, 0.028, 0.024, 14, 0.005)
    tube(RUBBER, [(-0.455, 1.155, 1.20), (-0.420, 1.160, 1.38), (-0.340, 1.155, 1.92)], 0.008, 8)

    # --- 5. Dual 24V Heavy-Duty Batteries with Terminals (right front bay) ---
    for bz in (1.42, 1.66):
        b(INK, (-0.460, 1.112, bz), (0.185, 0.135, 0.210), 0.010)
        b(CHARCOAL, (-0.460, 1.182, bz), (0.188, 0.016, 0.214), 0.004)
        # Hold-down steel strap.
        b(STEEL, (-0.460, 1.192, bz), (0.194, 0.008, 0.028), 0.002)
        # Red positive terminal cover & black negative post.
        b(RED_BRIGHT, (-0.405, 1.196, bz + 0.068), (0.032, 0.022, 0.030), 0.005)
        cyl(STEEL, (-0.515, 1.194, bz - 0.068), Y, 0.011, 0.020, 10, 0.002)
    # 24V series jumper cable linking the two batteries.
    tube(RED, [(-0.405, 1.198, 1.488), (-0.460, 1.202, 1.545), (-0.515, 1.198, 1.592)], 0.008, 8)
    tube(BLACK, [(-0.515, 1.196, 1.352), (-0.545, 1.160, 1.25)], 0.008, 8)

    m.active = 'body'


def _add_front_door(m, side: int):
    """Build articulated front door ('door_fl' for side=+1, 'door_fr' for side=-1)."""
    b, cyl, tube, beam = m.box, m.cylinder, m.tube, m.beam
    name = 'door_fl' if side == 1 else 'door_fr'
    piv = np.array([side * 0.855, 0.96, 0.776])
    # Rodrigues check: rear edge is -Z from pivot.
    # side=+1 (FL): (-Y) x (-Z) = +X (opens outward left).
    # side=-1 (FR): (+Y) x (-Z) = -X (opens outward right).
    axis_dir = np.array([0.0, -0.1 * side, 0.0])

    m.part(name, piv, 'body')
    m.part(name + '_axis', piv + axis_dir, name)
    m.active = name

    # Outer PAINT lower door skin (Z = -0.155..+0.776, center Z = 0.3105, L = 0.931).
    b(PAINT, (side * 0.835, 0.912, 0.3105), (0.068, 0.708, 0.931), 0.013)
    b(PAINT, (side * 0.838, 1.242, 0.3105), (0.072, 0.072, 0.931), 0.009)

    # Door-side exposed hinges at Z = 0.776.
    for hy in (0.708, 1.141):
        b(KHAKI, (side * 0.884, hy, 0.776), (0.030, 0.048, 0.092), 0.009)
        cyl(GRAPHITE, (side * 0.904, hy, 0.776), Y, 0.011, 0.065, 8)

    # Black rub-rail moulding + stainless trim strip (aligned with body moulding).
    b(BLACK, (side * 0.877, 1.088, 0.3105), (0.034, 0.053, 0.928), 0.009)
    b(STEEL, (side * 0.896, 1.083, 0.3105), (0.006, 0.008, 0.916))

    # Exterior handle at Z = -0.017 (matching build.py:238-242).
    b(INK, (side * 0.878, 1.135, -0.017), (0.031, 0.058, 0.164), 0.015)
    tube(GRAPHITE, [
        (side * 0.878, 1.145, -0.090),
        (side * 0.917, 1.149, -0.081),
        (side * 0.917, 1.149, 0.047),
        (side * 0.878, 1.145, 0.056),
    ], 0.012, 8)
    cyl(ZINC, (side * 0.913, 1.143, 0.034), X, 0.008, 0.016, 8)

    # Upper window frame following exact A-pillar windscreen rake (dZ/dY = -0.424).
    z_back = -0.148
    z_fore_bot = 0.772
    y_bot = 1.268
    y_top = 1.918
    z_fore_top = z_fore_bot - (y_top - y_bot) * 0.424  # 0.4964

    # Painted perimeter rails (front raked, top horizontal, rear vertical).
    beam(PAINT, (side * 0.838, y_bot, z_fore_bot), (side * 0.838, y_top, z_fore_top),
         0.052, 0.046, side=X, r=0.010)
    b(PAINT, (side * 0.838, y_top, 0.5 * (z_back + z_fore_top)),
      (0.052, 0.044, z_fore_top - z_back + 0.036), 0.010)
    b(PAINT, (side * 0.838, 0.5 * (y_bot + y_top), z_back),
      (0.052, y_top - y_bot + 0.02, 0.044), 0.010)

    # Window rubber gasket + transparent GLASS pane (single outward face, matching build.py).
    inset = 0.038
    pane = [
        (side * 0.854, y_bot + inset, z_back + inset),
        (side * 0.854, y_bot + inset, z_fore_bot - inset - 0.012),
        (side * 0.854, y_top - inset, z_fore_top - inset + 0.008),
        (side * 0.854, y_top - inset, z_back + inset),
    ]
    for j in range(4):
        tube(INK, [pane[j - 1], pane[j]], 0.013, 8)
    m.face(GLASS, pane, side * X)

    # Interior door card: padded panel, armrest, grab handle, release lever, map pocket, speaker.
    b(GRAPHITE, (side * 0.793, 0.935, 0.310), (0.038, 0.595, 0.865), 0.016)
    b(LEATHER, (side * 0.785, 1.225, 0.310), (0.048, 0.055, 0.870), 0.014)
    # Padded armrest & window switches.
    b(BLACK, (side * 0.742, 1.022, 0.210), (0.106, 0.052, 0.440), 0.014)
    b(STEEL, (side * 0.735, 1.049, 0.330), (0.042, 0.008, 0.110), 0.002)
    for swz in (0.295, 0.330, 0.365):
        b(INK, (side * 0.735, 1.054, swz), (0.018, 0.008, 0.018), 0.002)
    # Angled pull handle & chrome interior release lever.
    beam(CHARCOAL, (side * 0.728, 1.045, 0.435), (side * 0.752, 1.155, 0.510),
         0.032, 0.030, side=X, r=0.009)
    b(INK, (side * 0.774, 1.142, 0.535), (0.016, 0.042, 0.110), 0.005)
    b(CHROME, (side * 0.762, 1.142, 0.542), (0.012, 0.018, 0.072), 0.003)
    # Lower map pocket & speaker grille.
    b(CHARCOAL, (side * 0.758, 0.752, 0.245), (0.052, 0.125, 0.420), 0.010)
    cyl(INK, (side * 0.772, 0.778, 0.575), X, 0.072, 0.012, 20, 0.003)
    m.ring(STEEL, (side * 0.766, 0.778, 0.575), X, 0.068, 0.0035, 20, 5)

    # Exterior side mirror on tubular steel loop (mounted rearward of hinge so it swings clear of snorkel) + real MIRROR (slot 11).
    tube(BLACK, [
        (side * 0.849, 1.296, 0.665),
        (side * 1.067, 1.327, 0.662),
        (side * 1.079, 1.711, 0.548),
        (side * 1.052, 1.744, 0.538),
        (side * 0.842, 1.744, 0.538),
    ], 0.014, 10)
    mc = np.array([side * 1.037, 1.538, 0.595])
    # Exact outward mirror normal tilted +-12 deg toward the driver.
    mn = unit(np.array([-0.20 * side, 0.02, -0.98]))
    mu, mv, mn = _plane_basis(mn)
    # Mirror housing aligned strictly behind the reflective glass face.
    b(BLACK, mc - 0.008 * mn, (0.176, 0.286, 0.088), 0.032, axes=(mu, mv, mn))
    # Amber side repeater indicator strip on the forward outer edge of the mirror shell.
    b(AMBER, mc - 0.053 * mn - 0.032 * side * mu, (0.072, 0.024, 0.010), 0.004, axes=(mu, mv, mn))
    # Exact 2-triangle reflective glass plane (MIRROR, slot 11).
    _mirror_quad(m, mc + 0.038 * mn, mn, 0.073, 0.123)


def add_opening_panels(m, spec, wheel_fn, plate_fn, star_fn):
    """Build articulated hood, front doors (with mirrors), and rear door or toolbox."""
    b, cyl, tube, beam = m.box, m.cylinder, m.tube, m.beam
    crane = bool(getattr(spec, 'crane', False))
    tipper = bool(getattr(spec, 'tipper', False))
    cab_only = crane or tipper
    ext = float(getattr(spec, 'extension', 0.0))

    # --- 1. Articulated Hood ('hood') ---
    # Rodrigues check: front edge is +Z from pivot; (-X) x (+Z) = +Y (lifts UP).
    hood_piv = np.array([0.0, 1.310, 0.825])
    m.part('hood', hood_piv, 'body')
    m.part('hood_axis', hood_piv + np.array([-0.1, 0.0, 0.0]), 'hood')
    m.active = 'hood'

    # Outer pressed PAINT hood skin & subtle central power-dome crease.
    beam(PAINT, (0.0, 1.314, 0.825), (0.0, 1.265, 2.104), 1.219, 0.074, side=X, r=0.026)
    beam(PAINT, (0.0, 1.334, 0.865), (0.0, 1.292, 2.020), 0.720, 0.030, side=X, r=0.012)
    # Dark inner perimeter frame & underside sound-deadening insulation blanket.
    beam(INK, (0.0, 1.280, 0.860), (0.0, 1.236, 2.060), 1.180, 0.020, side=X, r=0.008)
    beam(CHARCOAL, (0.0, 1.272, 0.940), (0.0, 1.233, 1.960), 0.960, 0.014, side=X, r=0.005)
    # Stamped X-ribs & cross-ribs on underside of hood.
    for s in (-1, 1):
        beam(GRAPHITE, (s * 0.48, 1.272, 0.92), (-s * 0.48, 1.231, 1.98), 0.032, 0.018, side=Y, r=0.004)
        beam(GRAPHITE, (s * 0.52, 1.272, 0.92), (s * 0.52, 1.231, 1.98), 0.036, 0.022, side=X, r=0.005)
    for rz, ry in ((1.15, 1.262), (1.50, 1.249), (1.85, 1.236)):
        b(GRAPHITE, (0.0, ry, rz), (1.06, 0.018, 0.032), 0.004)
    # Hood striker loop latch at front edge.
    tube(STEEL, [(-0.022, 1.225, 2.045), (-0.018, 1.198, 2.045),
                 (0.018, 1.198, 2.045), (0.022, 1.225, 2.045)], 0.005, 6)
    # Twin windscreen washer nozzles & cowl vent louvres on top of hood.
    for s in (-1, 1):
        b(INK, (s * 0.285, 1.348, 0.945), (0.024, 0.014, 0.030), 0.004)
        cyl('474e39', (s * 0.398, 1.342, 1.031), Y, 0.032, 0.017, 18)

    # --- 2. Articulated Front Doors ('door_fl', 'door_fr') ---
    _add_front_door(m, 1)
    _add_front_door(m, -1)

    # --- 3. Articulated Rear Swing Door ('door_rear') OR Side Toolbox ('tool_box') ---
    if not cab_only:
        # Left-hinged BA06 rear door.
        # Rodrigues check: latch edge is at -X from hinge (+0.545 -> -0.538).
        # (-Y) x (-X) = -Z -> +85 deg swings the door OUTWARD backward-left!
        # (Whereas +Y would swing -X toward +Z, INTO the cargo bay.)
        rpiv = np.array([0.545, 1.20, -2.315 - ext])
        m.part('door_rear', rpiv, 'body')
        m.part('door_rear_axis', rpiv + np.array([0.0, -0.1, 0.0]), 'door_rear')
        m.active = 'door_rear'

        # Exterior PAINT rear door panels matching BA06 build.py:376-388.
        b(PAINT, (0.0, 1.055, -2.287 - ext), (1.067, 0.616, 0.044), 0.014)
        b(PAINT, (0.0, 1.887, -2.278 - ext), (1.068, 0.109, 0.042), 0.011)
        for s in (-1, 1):
            b(PAINT, (s * 0.491, 1.600, -2.280 - ext), (0.084, 0.542, 0.044), 0.012)
            b(INK, (s * 0.538, 1.340, -2.280 - ext), (0.009, 1.196, 0.019))

        # Exposed left hinges (door leaves + pins).
        for hy in (1.0, 1.39):
            b(KHAKI, (0.542, hy, -2.308 - ext), (0.104, 0.055, 0.044), 0.009)
            cyl(GRAPHITE, (0.545, hy, -2.331 - ext), Y, 0.013, 0.092, 12)

        # Real rear window GLASS + rounded rubber gasket + rear wiper.
        m.face(GLASS, [
            (-0.459, 1.349, -2.293 - ext),
            (0.459, 1.349, -2.293 - ext),
            (0.459, 1.847, -2.293 - ext),
            (-0.459, 1.847, -2.293 - ext),
        ], -Z)
        surround = []
        for cx, cy, angle in (
            (0.409, 1.791, 0), (-0.409, 1.791, 90),
            (-0.409, 1.405, 180), (0.409, 1.405, 270),
        ):
            for i in range(6):
                a = radians(angle + i * 18)
                surround.append([cx + 0.055 * cos(a), cy + 0.055 * sin(a), -2.301 - ext])
        tube(INK, surround + [surround[0]], 0.019, 8)
        cyl(BLACK, (0.0, 1.874, -2.303 - ext), Z, 0.021, 0.064, 12)
        tube(BLACK, [(0.0, 1.874, -2.334 - ext), (-0.034, 1.815, -2.337 - ext),
                     (-0.191, 1.796, -2.337 - ext)], 0.009, 8)
        tube(INK, [(-0.389, 1.787, -2.332 - ext), (0.020, 1.794, -2.332 - ext)], 0.011, 8)

        # Exterior handle (right latch side).
        b(INK, (-0.431, 1.188, -2.322 - ext), (0.162, 0.062, 0.041), 0.014)
        b(GRAPHITE, (-0.433, 1.189, -2.353 - ext), (0.129, 0.021, 0.027), 0.009)

        # Interior rear door trim card, tool pouch, pull strap & inner handle.
        b(GRAPHITE, (0.0, 1.055, -2.256 - ext), (1.025, 0.585, 0.024), 0.010)
        b(CHARCOAL, (0.120, 0.960, -2.238 - ext), (0.560, 0.240, 0.026), 0.008)
        b(RED, (0.120, 1.155, -2.240 - ext), (0.340, 0.036, 0.024), 0.006)
        # Interior handle & pull grip on inside (+Z face).
        b(INK, (-0.420, 1.182, -2.242 - ext), (0.120, 0.044, 0.016), 0.005)
        b(CHROME, (-0.420, 1.182, -2.230 - ext), (0.078, 0.018, 0.010), 0.003)
        tube(BLACK, [(-0.36, 1.05, -2.245 - ext), (-0.36, 1.03, -2.210 - ext),
                     (-0.36, 0.91, -2.210 - ext), (-0.36, 0.89, -2.245 - ext)], 0.011, 8)

        # Offset spare wheel carrier, spare wheel, hub cap & star (BA06 coordinates).
        b(INK, (0.105, 1.294, -2.358 - ext), (0.521, 0.497, 0.142), 0.031)
        wheel_fn((0.105, 1.311, -2.449 - ext), -Z, True)
        cyl(BLACK, (0.105, 1.311, -2.594 - ext), Z, 0.175, 0.067, 32, 0.015)
        star_fn((0.105, 1.311, -2.640 - ext), -Z, 0.089)

        # Rear license plate parented to door_rear so it swings open with the door.
        m.part('rear_plate', (-0.334, 0.835, -2.319 - ext), 'door_rear')
        plate_fn('G 350 D', (-0.334, 0.835, -2.319 - ext), -1, 0.318)
    else:
        # Side rigging/tool locker on 2-door chassis-cabs (deck-level on crane; under-bed ahead of mid axle on tipper).
        tb_y = 1.350 if crane else 0.900
        tb_z = -1.470 if crane else -0.620
        tb_x_lid = 0.915 if crane else 0.885
        tb_len = 0.580 if crane else 0.460
        m.active = 'body'
        b(INK, (tb_x_lid - 0.150, tb_y, tb_z), (0.285, 0.285, tb_len), 0.010)
        b(STEEL, (tb_x_lid - 0.130, tb_y - 0.010, tb_z), (0.220, 0.012, tb_len - 0.040), 0.003)
        cyl(AMBER, (tb_x_lid - 0.100, tb_y - 0.075, tb_z - 0.110), X, 0.052, 0.085, 16, 0.008)
        m.ring(RED, (tb_x_lid - 0.090, tb_y - 0.075, tb_z + 0.090), X, 0.034, 0.009, 14, 5)
        b(CHROME, (tb_x_lid - 0.090, tb_y + 0.055, tb_z), (0.026, 0.022, tb_len * 0.55), 0.005)
        b(KHAKI, (tb_x_lid - 0.125, tb_y + 0.060, tb_z - 0.130), (0.130, 0.095, 0.140), 0.008)

        tpiv = np.array([tb_x_lid, tb_y - 0.140, tb_z])
        m.part('tool_box', tpiv, 'body')
        m.part('tool_box_axis', tpiv + np.array([0.0, 0.0, -0.1]), 'tool_box')
        m.active = 'tool_box'

        b(GRAPHITE, (tb_x_lid, tb_y, tb_z), (0.028, 0.280, tb_len), 0.008)
        b(CHARCOAL, (tb_x_lid + 0.016, tb_y, tb_z), (0.008, 0.244, tb_len - 0.040), 0.003)
        for hz in (tb_z - tb_len * 0.34, tb_z + tb_len * 0.34):
            cyl(STEEL, (tb_x_lid, tb_y - 0.140, hz), Z, 0.011, 0.072, 10, 0.002)
        b(INK, (tb_x_lid + 0.017, tb_y + 0.088, tb_z), (0.012, 0.068, 0.092), 0.004)
        b(CHROME, (tb_x_lid + 0.026, tb_y + 0.092, tb_z), (0.010, 0.016, 0.064), 0.003)
        cyl(CHROME, (tb_x_lid + 0.024, tb_y + 0.074, tb_z), X, 0.008, 0.012, 10)
        b(RUBBER, (tb_x_lid - 0.016, tb_y, tb_z), (0.008, 0.250, tb_len - 0.035), 0.003)

    m.active = 'body'
