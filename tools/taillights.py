"""W464 Station Wagon rear combination lights, in the unlifted body frame.

Shape references: Mercedes-Benz G GmbH, BA06 rear/side dimension drawings and
BG_G_BA06_CGI_04. The mouldings, reflector cuts and fasteners are procedural.
X is left; lens profiles use millimetres, with depth increasing towards -Z.
"""
import numpy as np

from geometry import LAMP, Z, loops, unit


_UPPER_X, _UPPER_Y = 704, 840
_LOWER_X, _LOWER_Y = 585, 621
_BUMPER = 2363


def _round_rect(width, height, radius, steps=4):
    """CCW contour with true circular corners, independent of extrusion depth."""
    x, y = width / 2 - radius, height / 2 - radius
    corners = np.array([(x, y), (-x, y), (-x, -y), (x, -y)])
    angle = (np.arange(4)[:, None] + np.linspace(0, 1, steps + 1)) * np.pi / 2
    arcs = np.stack((np.cos(angle), np.sin(angle)), axis=-1)
    return (corners[:, None] + radius * arcs).reshape(-1, 2)


def _guide(radius, outer):
    """One half of the racetrack; the clear outboard C ends at the same seam
    on both straight runs. The red section occupies the other two thirds.
    """
    turn = 1 if outer else -1
    a = np.linspace(-np.pi / 2, np.pi / 2, 13)
    arc = np.column_stack((94 + radius * np.cos(a), radius * np.sin(a))) * turn
    return np.vstack(((47, -radius * turn), arc, (47, radius * turn)))


def _mould(m, side, x, y, sections, cap=None, closed=True):
    """Loft consecutive profiles, keeping smooth corners but crisp lip edges.
    Each colour belongs to the band leading *to* its profile. Open profiles
    join at the red/clear seam. Mirroring reverses both normals and winding.
    """
    def points(contour, depth):
        return np.column_stack((side * (x + contour[:, 0]), y + contour[:, 1],
                                np.full(len(contour), -depth))) * .001

    _, depth, contour = sections[0]
    prev = points(contour, depth)
    ids = loops(prev, closed)
    if side == 1:
        ids = ids[:, ::-1]
    if cap:
        m.face('101419', prev, Z)
    for colour, depth, contour in sections[1:]:
        curr = points(contour, depth)
        edges = unit(np.roll(curr, -1, axis=0) - curr)
        tangent = edges + np.roll(edges, 1, axis=0)
        if not closed:
            tangent[0], tangent[-1] = edges[0], edges[-2]
        normals = side * unit(np.cross(curr - prev, tangent))
        m.add(colour, np.vstack((prev, curr)), np.vstack((normals, normals)), ids)
        prev = curr
    if cap:
        m.face(cap, prev, -Z)


def _flute(m, x, y, depth, half_width, half_height, shade, glint):
    """One triangular prism in the reflector face, with closed end cuts."""
    left, ridge, right = np.array([(x-half_width, y, -depth), (x, y, -depth-2),
                                   (x+half_width, y, -depth)]) * .001
    h = np.array([0., half_height * .001, 0.])
    for a, b, colour in ((left, ridge, shade), (ridge, right, glint)):
        m.face(colour, [a-h, a+h, b+h, b-h], -Z)
    for dy in (h, -h):
        m.face(shade, [left+dy, ridge+dy, right+dy], dy)


def _combination(m, side):
    x, y = _UPPER_X, _UPPER_Y
    # Stamped recess, black gasket and raised ruby lens edge. This extends
    # past the corner panel but stops short of the bumper and door hinges.
    _mould(m, side, x, y, [
        (None,             2270, _round_rect(300, 119, 17)),
        ('101419',         2278, _round_rect(304, 123, 19)),
        ('2a3035',         2284, _round_rect(302, 121, 18)),
        ('101419',         2287, _round_rect(296, 115, 16)),
        ((LAMP, '640d18'), 2300, _round_rect(292, 112, 17)),
        ((LAMP, 'b21522'), 2307, _round_rect(286, 108, 19)),
        ((LAMP, 'e02d33'), 2310, _round_rect(280, 102, 23)),
    ], cap=(LAMP, '8f101c'))

    # A continuous optical loop, not stacked rectangular bulbs. The clear
    # return has a warm inner filter and a pale, polished outer edge.
    for outer in (False, True):
        bands = [(None, None, 2310, 45), ('c71d29', 'a17b64', 2313, 44),
                 ('fa4641', 'f5f3e8', 2316, 39), ('d0192a', 'e1e1d7', 2317, 32),
                 ('bd0d22', 'ecae68', 2316, 20), ('8d0c18', 'ad623d', 2313, 16),
                 ('68101b', '806155', 2310, 15)]
        _mould(m, side, x, y, [
            (None if red is None else (LAMP, clear if outer else red), d, _guide(r, outer))
            for red, clear, d, r in bands
        ], closed=False)

    # Central retroreflector with two end cells and a fine prismatic insert.
    _mould(m, side, x, y, [
        (None,             2309, _round_rect(215, 29, 14)),
        ((LAMP, '71101d'), 2313, _round_rect(213, 27, 13)),
        ((LAMP, 'fa483f'), 2316, _round_rect(207, 21, 10)),
    ], cap=(LAMP, 'ce2027'))
    for offset in (-54, 54):
        m.box('88101b', (side * (x + offset) * .001, y * .001, -2.3165), (.003, .020, .002))
    for u in range(-90, 91, 6):
        if abs(u) != 54:  # Leave the two cell dividers clear.
            _flute(m, side * (x + u), y, 2316, 2.4, 7, (LAMP, 'e83330'), (LAMP, 'fb5343'))


def _bumper_light(m, side):
    # Left rear fog lamp, right reversing lamp. Both sit in identical
    # black rubber pockets with two exposed recessed fixing screws.
    x, y, d = _LOWER_X, _LOWER_Y, _BUMPER
    fog = side == 1
    rim, bevel, lens, prism = (('74101a', 'bd1723', 'e32c2b', 'fd5450') if fog else
                               ('63747a', 'a9b7bc', 'd2dfe1', 'f2f3ed'))
    opt = (lambda h: h) if fog else (lambda h: (LAMP, h))
    _mould(m, side, x, y, [
        (None,       d-4, _round_rect(147, 85, 19)),
        ('101419',   d+3, _round_rect(147, 85, 19)),
        ('343b40',   d+6, _round_rect(141, 79, 16)),
        ('101419',   d+6, _round_rect(133, 71, 13)),
        (opt(rim),   d+8, _round_rect(129, 67, 13)),
        (opt(bevel), d+11, _round_rect(120, 59, 12)),
    ], cap=opt(lens))
    for offset in (-54, 54):
        centre = np.array([side * (x + offset), y, -d-11]) * .001
        m.cylinder(rim, centre, -Z, .0056, .002, 10)
        m.cylinder('9fa9ac', centre - .001*Z, -Z, .0037, .002, 6)
    for i in range(-5, 6):
        _flute(m, side * x + 8*i, y, d + 11, 3, 20 - .4*i*i, opt(bevel), opt(prism))


# Trailer: all four lenses share one beam (rear face Z = -2.350).
# Shift each mould from its station wagon datum, keeping the seals 5 mm inside.
TRAILER_COMBINATION = (-0.044, -0.200, -0.075)
TRAILER_AUXILIARY = (-0.265, 0.019, 0.014)


def _offset(delta, side):
    x, y, z = delta
    return np.array([side * x, y, z])


def add_lights(m, *, trailer=False):
    """Keep the housings and emitters on the same body, not the bed or ramps."""
    m.active = 'body'
    base = m.offset
    for side in (1, -1):
        if trailer:
            m.offset = base + _offset(TRAILER_COMBINATION, side)
        _combination(m, side)
        if trailer:
            m.offset = base + _offset(TRAILER_AUXILIARY, side)
        _bumper_light(m, side)
    m.offset = base


def lamp_points(*, trailer=False):
    """Dirt Town [[lamp]] emitters just outside the respective lenses.
    The red bumper fog lens is passive, not a second reversing or tail light.
    """
    lights = []
    for side in (1, -1):
        at = (side * (_UPPER_X - 44) / 1000, _UPPER_Y / 1000, -2.320)
        if trailer:
            at = tuple(at + _offset(TRAILER_COMBINATION, side))
        lights.append(('tail', at))
    if not trailer:  # Only the powered units have a reversing circuit.
        lights.append(('backup', (-_LOWER_X / 1000, _LOWER_Y / 1000, -(_BUMPER + 15) / 1000)))
    return lights
