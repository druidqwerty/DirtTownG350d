"""Low-profile, cab-only speed repeater. Original geometry, no textures or fonts.

Lay out artwork in millimetres, right/up from the centre of the LCD. The dark
plate hides the indicators in their rest pose. Each indicator is one draw
and one half-turn, irrespective of how many strokes make up its symbol.
"""
from itertools import pairwise
from math import cos, radians, sin

import numpy as np
from geometry import X, Y, Z

# The pod sits on the instrument hood, below the sight line to the bonnet.
FACE = np.array([0.434, 1.424, 0.592])
PITCH = radians(28)
UP = Y * cos(PITCH) + Z * sin(PITCH)
IN = Z * cos(PITCH) - Y * sin(PITCH)
AXES = (X, UP, IN)
ICE = 'a2f9ff'
AMBER = 'ffae31'
MINT = '5cf2ba'


def _point(x, y, depth=0.0):
    return FACE + (-x * X + y * UP + depth * IN) * 0.001


def _stroke(x0, y0, x1, y1, width=1.8, tip=0.0):
    """One convex stroke; chamfer the ends of a segment display."""
    a, b = np.array([x0, y0]), np.array([x1, y1])
    direction = (b - a) / np.linalg.norm(b - a)
    side = direction[::-1] * [-1, 1] * (width / 2)
    if not tip:
        return [a - side, b - side, b + side, a + side]
    inset = direction * tip
    return [a, a + inset - side, b - inset - side, b, b - inset + side, a + inset + side]


def _path(points, width):
    return [_stroke(x0, y0, x1, y1, width) for (x0, y0), (x1, y1) in pairwise(points)]


def _disc(x, y, r):
    return [(x + cos(radians(i)) * r, y + sin(radians(i)) * r) for i in range(0, 360, 30)]


def _print(m, colour, polygons, depth=-0.24):
    for polygon in polygons:
        m.face(colour, [_point(x, y, depth) for x, y in polygon], -IN)


def _indicator(m, suffix, colour, polygons):
    name = 'cab_dial_' + suffix
    cx, cy = np.concatenate(polygons).mean(axis=0)
    pivot = _point(cx, cy)
    m.part(name, pivot, 'body')
    for polygon in polygons:
        # Mirror the desired lit face across the hinge. cab.luau turns it
        # out of the housing by 180 degrees; no continuous animation here.
        m.face(colour, [_point(x, 2 * cy - y, 1.15) for x, y in polygon], IN)
    m.part(name + '_axis', pivot + 0.05 * X, name)


def _digit(x):
    # Clockwise from the top, then the middle bar. Leave a break at each joint.
    a, b = x - 9, x + 9
    return [
        _stroke(a + 0.4, 18, b - 0.4, 18, 3.6, 1.8),
        _stroke(b, 17.4, b, 0.6, 3.6, 1.8),
        _stroke(b, -0.6, b, -17.4, 3.6, 1.8),
        _stroke(b - 0.4, -18, a + 0.4, -18, 3.6, 1.8),
        _stroke(a, -17.4, a, -0.6, 3.6, 1.8),
        _stroke(a, 0.6, a, 17.4, 3.6, 1.8),
        _stroke(a + 0.6, 0, b - 0.6, 0, 3.6, 1.8),
    ]


def add_field_display(m):
    # A rubber saddle and a turned-back, stepped bezel. The very bottom
    # overlaps the existing hood rather than floating above its curved edge.
    m.part('cab_field_mount', FACE, 'body')
    m.box('161b1f', (0.434, 1.382, 0.605), (0.202, 0.023, 0.081), 0.006)
    m.box('20272d', _point(0, 0, 26), (0.218, 0.076, 0.048), 0.009, axes=AXES)
    m.box('596770', _point(0, 0, 5), (0.205, 0.065, 0.008), 0.003, axes=AXES)
    m.part('cab_dial_field', FACE, 'body')
    # The front of the LCD and the indicator hinges share the zero-depth plane.
    m.box('0b1920', _point(0, 0, 2), (0.200, 0.060, 0.004), 0.0015, axes=AXES)
    for x in (-56, 42):
        _print(m, '36515d', [_stroke(x, -21, x, 21, 1.0)])
    # Roof silhouette, nose at the top. Each side of the icon corresponds
    # to a different replicated position, including the tool locker at rear.
    _print(m, '69848b', _path([(-86, -12), (-86, 9), (-83, 13), (-71, 13),
                               (-68, 9), (-68, -12), (-86, -12)], 1.8))
    _print(m, '69848b', [_stroke(-84, 6, -70, 6, 3.0), _stroke(-84, -7, -70, -7, 2.4)])
    # KM/H, drawn with simple paths so the same glyphs ship on every OS.
    for points in (
        [(49, 5), (49, 16)], [(56, 16), (49, 10), (56, 5)],
        [(60, 5), (60, 16), (65, 10), (70, 16), (70, 5)],
        [(73, 4), (78, 17)], [(82, 5), (82, 16)], [(90, 5), (90, 16)], [(82, 10), (90, 10)],
    ):
        _print(m, 'a1c5ca', _path(points, 1.6))
    _print(m, '36515d', [_stroke(48, 0, 91, 0, 0.9)])
    digits = [('tens', _digit(-4)), ('ones', _digit(24))]
    hundred = _digit(-32)[1:3]
    _print(m, '152c35', hundred + digits[0][1] + digits[1][1])
    _indicator(m, 'hundred', ICE, hundred)
    for place, bars in digits:
        for index, bar in enumerate(bars, start=1):
            _indicator(m, f'{place}{index}', ICE, [bar])
    reverse = _path([(-48, -9), (-48, 9), (-39, 9), (-36, 6), (-36, 2), (-39, -1), (-48, -1)], 2.8)
    _indicator(m, 'reverse', AMBER, reverse + [_stroke(-43, -1, -36, -9, 2.8)])
    trailer = _path([(59, -13), (59, -6), (86, -6), (86, -13), (52, -13)], 2.0)
    _indicator(m, 'tow', MINT, trailer + [_disc(74, -17, 3.0), _disc(82, -17, 3.0), _disc(52, -13, 1.8)])
    for label, line in (
        ('hood', (-86, 18, -68, 18)), ('left', (-87, 8, -95, -3)),
        ('right', (-67, 8, -59, -3)), ('rear', (-86, -17, -68, -17)),
    ):
        _indicator(m, 'ajar_' + label, AMBER, [_stroke(*line, 3.3)])
    m.active = 'body'
