"""Walkable hull (.walk.toml) generator for Dirt Town G 350 d variants."""
from pathlib import Path
from geometry import fnv1a_64

MIN_THICKNESS = 0.05


def _fmt(v: float) -> str:
    r = round(float(v), 4)
    if abs(r) < 1e-9:
        r = 0.0
    return f'{r:.4f}'.rstrip('0').rstrip('.') if '.' in f'{r:.4f}' else f'{r:.4f}'


def _box_points(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> list[float]:
    if x1 - x0 < MIN_THICKNESS - 1e-9 or y1 - y0 < MIN_THICKNESS - 1e-9 or z1 - z0 < MIN_THICKNESS - 1e-9:
        raise ValueError(f'Hull box thinner than {MIN_THICKNESS} m: ({x0}..{x1}, {y0}..{y1}, {z0}..{z1})')
    pts: list[float] = []
    for x in (x0, x1):
        for y in (y0, y1):
            for z in (z0, z1):
                pts.extend((x, y, z))
    return pts


def write_walk(mesh_path: Path, out_path: Path, spec) -> Path:
    mesh_path = Path(mesh_path)
    out_path = Path(out_path)
    mesh_hash = f'{fnv1a_64(mesh_path.read_bytes()):016x}'

    lift = float(getattr(spec, 'lift', 0.0))
    ext = float(getattr(spec, 'extension', 0.0))
    crane = bool(getattr(spec, 'crane', False))
    tipper = bool(getattr(spec, 'tipper', False))
    trailer = bool(getattr(spec, 'trailer', False))
    cab_only = crane or tipper

    if trailer:
        import trailer_kit
        hulls = [_box_points(*dims) for dims in trailer_kit.trailer_walk_hulls()]
    else:
        step_z0 = -0.22 if cab_only else -0.82
        hulls = [
            # Front bumper
            _box_points(-0.94, 0.94, 0.54 + lift, 0.82 + lift, 2.04, 2.27),
            # Hood
            _box_points(-0.85, 0.85, 1.22 + lift, 1.33 + lift, 0.84, 2.10),
            # Left running board (+X)
            _box_points(0.77, 0.97, 0.46 + lift, 0.54 + lift, step_z0, 0.80),
            # Right running board (-X)
            _box_points(-0.97, -0.77, 0.46 + lift, 0.54 + lift, step_z0, 0.80),
            # Rear bumper
            _box_points(-0.93, 0.93, 0.51 + lift, 0.73 + lift, -2.37 - ext, -2.18 - ext),
        ]

        if not cab_only:
            # Roof and expedition rack
            hulls.append(_box_points(-0.82, 0.82, 2.04 + lift, 2.16 + lift, -2.16 - ext, 0.58))
            # Roof-mounted spare wheel
            hulls.append(_box_points(-0.42, 0.42, 2.15 + lift, 2.43 + lift, -1.62, -0.78))
        elif crane:
            # 2-door cab roof only (stops cleanly at rear bulkhead Z = -0.25, clear of open crane turret)
            hulls.append(_box_points(-0.82, 0.82, 1.96 + lift, 2.06 + lift, -0.25, 0.56))
            # Rear steel cargo platform [deck] (flush with top Y = 1.19 + lift, Z = -3.45..-1.10)
            hulls.append(_box_points(-0.92, 0.92, 1.14 + lift, 1.19 + lift, -3.45, -1.10))
        else:
            # 2-door tipper cab roof + sub-frame service deck step behind cab
            hulls.append(_box_points(-0.82, 0.82, 1.96 + lift, 2.06 + lift, -0.25, 0.56))
            hulls.append(_box_points(-0.88, 0.88, 1.00 + lift, 1.08 + lift, -0.82, -0.34))

    lines = [f'mesh_hash = "{mesh_hash}"']
    for pts in hulls:
        coords = ', '.join(_fmt(v) for v in pts)
        lines.extend((
            '[[hull]]',
            'body = 0',
            'part = "body"',
            f'points = [{coords}]',
        ))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(('\n'.join(lines) + '\n').encode('utf8'))
    return out_path
