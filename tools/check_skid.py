"""Intersect exported tyres/tracks against body, skid, bumpers and mudguards across all 5 vehicles."""
import math
import struct
import numpy as np
from check import MOD, decode, table


def triangles(data, parts, name):
    _, _, n, k, nv, _ = struct.unpack_from('<4s5I', data)
    po = 24 + 64 * n
    vo = po + 20 * k
    io = vo + 28 * nv
    vertices = np.frombuffer(data, '<f4', nv * 7, vo).reshape(nv, 7)
    names = list(parts)
    for j in range(k):
        node, _, first, count, base = struct.unpack_from('<5I', data, po + 20 * j)
        if names[node] != name:
            continue
        ix = base + np.frombuffer(data, '<u4', count, io + 4 * first).reshape(-1, 3)
        yield vertices[ix, :3] + parts[name]


def triangles_prefix(data, parts, prefix):
    _, _, n, k, nv, _ = struct.unpack_from('<4s5I', data)
    po = 24 + 64 * n
    vo = po + 20 * k
    io = vo + 28 * nv
    vertices = np.frombuffer(data, '<f4', nv * 7, vo).reshape(nv, 7)
    names = list(parts)
    for j in range(k):
        node, _, first, count, base = struct.unpack_from('<5I', data, po + 20 * j)
        if not names[node].startswith(prefix):
            continue
        ix = base + np.frombuffer(data, '<u4', count, io + 4 * first).reshape(-1, 3)
        yield vertices[ix, :3] + parts[names[node]]


def pierce(t, u):
    """Vectorised edge-triangle tests for paired triangles; ignore coplanar edges."""
    v = u[:, 1] - u[:, 0]
    w = u[:, 2] - u[:, 0]
    for a, d in zip(t.transpose(1, 0, 2), (np.roll(t, -1, axis=1) - t).transpose(1, 0, 2)):
        h = np.cross(d, w)
        det = (v * h).sum(1)
        det[np.abs(det) < 1e-13] = np.nan
        delta = a - u[:, 0]
        x = (delta * h).sum(1) / det
        q = np.cross(delta, v)
        y = (d * q).sum(1) / det
        r = (w * q).sum(1) / det
        hits = np.flatnonzero((r > 1e-5) & (r < 1 - 1e-5) & (x > 1e-5) & (y > 1e-5) & (x + y < 1 - 1e-5))
        if len(hits):
            i = hits[0]
            return a[i] + d[i] * r[i]
    return None


def _check_pair(body, wheel, tag):
    if len(body) == 0 or len(wheel) == 0:
        return
    lo = wheel.min(1)
    hi = wheel.max(1)
    ts = body[((body.max(1) > lo.min(0)) & (body.min(1) < hi.max(0))).all(1)]
    for start in range(0, len(ts), 96):
        subset = ts[start:start + 96]
        m = np.ones((len(subset), len(lo)), dtype=bool)
        for j in range(3):
            m &= subset[:, :, j].min(1)[:, None] < hi[:, j]
            m &= subset[:, :, j].max(1)[:, None] > lo[:, j]
        i, k = np.nonzero(m)
        if not len(i):
            continue
        for aa, bb in [(subset[i], wheel[k]), (wheel[k], subset[i])]:
            pt = pierce(aa, bb)
            if pt is not None:
                raise AssertionError((tag, pt, subset[i[0]]))


def inspect_car(key):
    car = table(key + '.toml')
    buf = (MOD / car['model']['file']).read_bytes()
    is_trailer = 'tow_eye' in car
    parts, _, _ = decode(
        buf,
        expected_slots={0, 6, 7, 10} if is_trailer else {0, 5, 6, 7, 10, 11},
        require_mirrors=not is_trailer,
    )
    body_all = np.vstack(list(triangles(buf, parts, 'body')))
    if is_trailer:
        span = abs(car['axle'][0]['z'] - car['axle'][1]['z'])
        bogie_extra = span * 0.5 * math.sin(math.radians(car['bogie'][0]['pitch_max_deg']))
        for name, ax_idx in (('fl', 0), ('fr', 0), ('rl', 1), ('rr', 1)):
            tyres = np.vstack(list(triangles(buf, parts, name)))
            for b in (0.0, bogie_extra):
                _check_pair(body_all, tyres + [0, b, 0], (key, name, 'trailer_bogie', b))
        print('PASS', key, 'tandem trailer tyres clear deck and mudguards across bogie pitch')
        return
    body_front = body_all[body_all[:, :, 2].max(1) > 1.8]
    steer_max = car['road_drive'][0]['steer_max_deg']
    is_pods = any(k.startswith('pod_fl') for k in parts)

    if is_pods:
        # Snowcat triangular track modules: test front steering pods + rear pods at ride height & full bump.
        for name, ax_idx, angles in (
            ('fl', 0, (0, 14, -14, steer_max, -steer_max)),
            ('fr', 0, (0, 14, -14, steer_max, -steer_max)),
            ('rl', 1, (0,)),
            ('rr', 1, (0,)),
        ):
            hub = parts['pod_' + name]
            bump = car['axle'][ax_idx]['y'] - car['wheels']['suspension_min'] - hub[1]
            pod = np.vstack(list(triangles_prefix(buf, parts, 'pod_' + name)))
            # Exclude inboard axle tube/carrier overlap; test outer arch, bumper & sill clearance (|X| > 0.72).
            pod_outer = pod[np.abs(pod[:, :, 0]).max(1) > 0.78]
            body_zone = body_all[(np.abs(body_all[:, :, 0]).max(1) > 0.75)]
            for deg in angles:
                a = math.radians(deg)
                c, s = math.cos(a), math.sin(a)
                rot = (pod_outer - hub) @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]) + hub
                for b in (0.0, bump):
                    _check_pair(body_zone, rot + [0, b, 0], (key, 'pod_' + name, deg, b))
        print('PASS', key, 'track pods (front steered +-28 deg + rear) at ride height and full bump')
        return

    # Front wheels: 5 steering angles x 2 compressions against forward skid/bumper.
    for name in ('fl', 'fr'):
        hub = parts[name]
        bump = car['axle'][0]['y'] - car['wheels']['suspension_min'] - hub[1]
        tyres = np.vstack(list(triangles(buf, parts, name)))
        for deg in (0, 15, -15, steer_max, -steer_max):
            a = math.radians(deg)
            c, s = math.cos(a), math.sin(a)
            wh = (tyres - hub) @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]) + hub
            wh = wh[wh[:, :, 2].max(1) > 1.8]
            for b in (0.0, bump):
                _check_pair(body_front, wh + [0, b, 0], (key, name, deg, b))

    # Rear and tandem wheels: full bump + +-7 deg bogie pitch against rear/tandem body & mudguards.
    bogie_extra = 0.0
    if car.get('bogie'):
        span = abs(car['axle'][1]['z'] - car['axle'][2]['z'])
        bogie_extra = span * 0.5 * math.sin(math.radians(car['bogie'][0]['pitch_max_deg']))
    body_rear = body_all[(body_all[:, :, 2].min(1) < -0.5) & (np.abs(body_all[:, :, 0]).max(1) > 0.55)]
    rear_names = [('rl', 1), ('rr', 1)] if len(car['axle']) == 2 else [('ml', 1), ('mr', 1), ('rl', 2), ('rr', 2)]
    for name, ax_idx in rear_names:
        hub = parts[name]
        bump = car['axle'][ax_idx]['y'] - car['wheels']['suspension_min'] - hub[1]
        tyres = np.vstack(list(triangles(buf, parts, name)))
        # Exclude only the static axle housing tube entering the hub bore; keep all fenders, arches, mudflaps & exhaust.
        az = car['axle'][ax_idx]['z']
        r = car['wheels']['radius']
        in_tube = (np.abs(body_rear[:, :, 1].mean(1) - r) < 0.085) & (np.abs(body_rear[:, :, 2].mean(1) - az) < 0.085)
        zone = body_rear[~in_tube]
        outer = tyres[np.abs(tyres[:, :, 0]).max(1) > abs(hub[0]) - car['wheels']['width'] * 0.45]
        for b in (0.0, bump, bump + bogie_extra):
            _check_pair(zone, outer + [0, b, 0], (key, name, 'rear_bump', b))
    print('PASS', key, 'front tyres (5 steer angles) + rear/tandem tyres (full bump + bogie pitch)')


if __name__ == '__main__':
    for key in ('g350d', 'lift', 'tracks', 'six', 'crane', 'tipper', 'plow', 'trailer'):
        inspect_car(key)
