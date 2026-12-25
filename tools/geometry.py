"""Small indexed hard-surface modeller. X left, Y up, Z forward, all lengths in metres."""
from collections import defaultdict
from math import cos, sin, pi
from pathlib import Path
from struct import pack
import numpy as np

X, Y, Z = np.eye(3)
O = np.zeros(3)
PAINTS = ('bodywork', 'fenders', 'bumpers', 'rack', 'rims')
PAINT = 'bodywork'
FENDERS = 'fenders'
BUMPERS = 'bumpers'
RACK = 'rack'
RIMS = 'rims'
GLASS = 'glass'
LAMP = 'lamp'
BEACON = 'beacon'
MIRROR = 'mirror'

_SPECIAL_SLOTS = {
    GLASS: (5, (74, 103, 118, 92), 92),
    LAMP: (6, (242, 246, 250, 255), 255),
    BEACON: (7, (255, 148, 28, 255), 255),
    MIRROR: (11, (196, 208, 214, 255), 255),
}


def fnv1a_64(data: bytes) -> int:
    h = 0xcbf29ce484222325
    for b in data:
        h = ((h ^ b) * 0x100000001b3) & 0xffffffffffffffff
    return h


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def basis(axis):
    w = unit(np.asarray(axis))
    u = unit(np.cross(Y if abs(w[1]) < 0.9 else Z, w))
    return u, np.cross(w, u), w


def _material(c):
    if isinstance(c, tuple):
        if len(c) != 2 or c[0] not in _SPECIAL_SLOTS:
            raise ValueError(f'Unsupported material tuple: {c!r}')
        tag, hex_rgb = c
        slot, _, alpha = _SPECIAL_SLOTS[tag]
        rgb = bytes.fromhex(hex_rgb)
        if len(rgb) != 3:
            raise ValueError(f'Expected 6-digit hex color, got {hex_rgb!r}')
        return slot, -1, (rgb[0], rgb[1], rgb[2], alpha)
    if c in PAINTS:
        return 0, PAINTS.index(c), (228, 228, 228, 255)
    if c in _SPECIAL_SLOTS:
        slot, rgba, _ = _SPECIAL_SLOTS[c]
        return slot, -1, rgba
    rgb = bytes.fromhex(c)
    if len(rgb) != 3:
        raise ValueError(f'Expected 6-digit hex color, got {c!r}')
    return 10, -1, (rgb[0], rgb[1], rgb[2], 255)


def color(c):
    return _material(c)[2]


def loops(v, closed=True):
    a = np.arange(len(v), dtype=np.int32)
    b = np.roll(a, -1)
    if not closed:
        a, b = a[:-1], b[:-1]
    return np.column_stack((a, b, b + len(v), a, b + len(v), a + len(v))).reshape(-1, 3)


class Model:
    def __init__(self):
        self.parts = {}
        self.draws = defaultdict(list)
        self.paint_draws = defaultdict(list)
        # Absolute draw coordinates are authored relative to the active assembly.
        self.offset = np.zeros(3)
        self.part('body', O, None)

    def part(self, name, pivot, parent: str | None='body'):
        assert name not in self.parts and len(name) <= 31
        self.parts[name] = (parent, np.asarray(pivot)+self.offset)
        self.active = name

    def add(self, c, xyz, normals, indices):
        slot, paint_idx, rgba = _material(c)
        idx = np.asarray(indices, dtype='<u4')
        if idx.size == 0:
            return
        assert idx.size % 3 == 0
        pos = np.asarray(xyz) + self.offset - self.parts[self.active][1]
        data = np.empty((len(pos), 7), dtype='<f4')
        data[:, :3] = pos
        data[:, 3:6] = normals
        # SIMD/FMA paths can leave different signed zeroes and ~1e-16 residues.
        # Canonicalize just the XYZ/normal lanes, never the packed colour word.
        components = data[:, :6]
        components[np.abs(components) < 1e-10] = 0.0
        data.view('u1')[:, -4:] = rgba
        if slot == 0:
            self.paint_draws[self.active, paint_idx].append((data, idx))
        else:
            self.draws[self.active, slot].append((data, idx))

    def scale_part(self, name, scale):
        s = np.asarray(scale, dtype=np.float64)
        for store in (self.draws, self.paint_draws):
            for (part, _), chunks in store.items():
                if part != name:
                    continue
                for vertices, _ in chunks:
                    vertices[:, :3] *= s
                    vertices[:, 3:6] = unit(vertices[:, 3:6] / s)
                    components = vertices[:, :6]
                    components[np.abs(components) < 1e-10] = 0.0

    def face(self, c, vertices, out=None):
        v = np.array(vertices)
        n = unit(np.cross(v[1]-v[0], v[2]-v[0]))
        if out is not None and np.dot(n, out) < 0:
            v, n = v[::-1], -n
        self.add(c, v, n, [(0, i-1, i) for i in range(2, len(v))])

    def box(self, c, center, size, r: float=0, axes=(X, Y, Z)):
        """A box with tangent edge bevels; axes must be a right-handed triad."""
        h = np.asarray(size) * .5
        r = min(r, min(h)*.93)
        a = np.asarray(axes)
        assert np.linalg.det(a) > .99 and min(h)>0
        if not r:
            q = np.array([[-1,-1,-1], [1,-1,-1], [1,1,-1], [-1,1,-1],
                          [-1,-1,1], [1,-1,1], [1,1,1], [-1,1,1]])
            sides = [[3,2,1,0],[4,5,6,7],[0,1,5,4],[2,3,7,6],[1,2,6,5],[3,0,4,7]]
            p = (q[sides].reshape(-1,3)*h) @ a + center
            n = np.repeat(np.array([-Z,Z,-Y,Y,X,-X]) @ a, 4, axis=0)
            i = np.array([[0,1,2],[0,2,3]])[None,:,:]+np.arange(6)[:,None,None]*4
            self.add(c,p,n,i.reshape(-1,3)); return
        grid = [np.array([-e, -e+r, e-r, e]) for e in h]
        vs, ns, ids = [], [], []
        for j in range(3):
            k,l=(j+1)%3,(j+2)%3
            for s in [-1,1]:
                points = np.empty((16,3))
                points[:,j]=s*h[j]
                points[:,k]=np.tile(grid[k],4)
                points[:,l]=np.repeat(grid[l],4)*s
                core = np.clip(points, -h+r, h-r)
                normal = unit(points-core)
                start = 16*len(vs)
                vs.append((core+normal*r)@a+center); ns.append(normal@a)
                for z in (0,4,8):
                    for x in (0,1,2):
                        b=start+x+z
                        ids.extend([(b,b+1,b+5),(b,b+5,b+4)])
        self.add(c,np.vstack(vs),np.vstack(ns),ids)

    def lathe(self, c, center, axis, profile, n=28):
        """Closed section in (axial, radial) coordinates; outside goes from - to +."""
        a,b,w=basis(axis)
        theta = np.arange(n)[:,None]*2*pi/n
        radial = np.cos(theta)*a+np.sin(theta)*b
        ids = loops(radial)
        for (d,r),(e,t) in zip(profile,profile[1:]+profile[:1]):
            if (not r and not t) or (r==t and d==e): continue
            v1, v2 = center+d*w+r*radial, center+e*w+t*radial
            norm=unit((e-d)*radial-(t-r)*w)
            tri = ids if r*t else ids[1::2] if not r else ids[::2]
            self.add(c, np.vstack((v1,v2)), np.vstack((norm,norm)),tri)

    def cylinder(self,c,center,axis,r,length,n=20,bevel: float=0):
        d=length/2
        edge = [(-d,0),(-d,r-bevel),(-d+bevel,r),(d-bevel,r),(d,r-bevel),(d,0)]
        self.lathe(c,center,axis,edge,n)

    def tube(self,c,points,r,n=10):
        p=np.array(points)
        dirs=unit(np.diff(p,axis=0))
        normals=unit(np.vstack((dirs[0],dirs[1:]+dirs[:-1],dirs[-1])))
        u=basis(normals[0])[0]
        t=np.arange(n)[:,None]*2*pi/n
        ids=loops(t)
        previous=None
        for j,w in enumerate(normals):
            u=unit(u-np.dot(u,w)*w)
            v=np.cross(w,u)
            ray=np.cos(t)*u+np.sin(t)*v
            q=p[j]+r*ray
            if previous is not None:
                prev, pn = previous
                self.add(c,np.vstack((prev,q)),np.vstack((pn,ray)),ids)
            else: self.face(c,q,-w)
            previous=q,ray
        assert previous is not None
        self.face(c,previous[0],normals[-1])

    def ring(self,c,center,axis,r,wire,n=36,m=8):
        self.lathe(c,center,axis,[(wire*sin(2*pi*i/m),r+wire*cos(2*pi*i/m)) for i in range(m)],n)

    def beam(self,c,start,end,width,depth=None,side=X,r: float=0):
        p,q=np.asarray(start),np.asarray(end)
        w=unit(q-p); v=unit(np.cross(w,side)); u=np.cross(v,w)
        self.box(c,.5*(p+q),(width,depth or width,np.linalg.norm(q-p)),r,(u,v,w))

    def save(self, path):
        path = Path(path)
        names = list(self.parts)
        nodes = []
        prim = []
        vertices = []
        indices = []
        paints = []
        nv = ni = 0
        for name, (parent, pivot) in self.parts.items():
            local = pivot - self.parts[parent][1] if parent else pivot
            nodes.append(pack('<32si7f', name.encode(), names.index(parent) if parent else -1, *local, 0, 0, 0, 1))
        for (part, paint_idx), chunks in self.paint_draws.items():
            base = nv
            start = ni
            for v, i in chunks:
                vertices.append(v.tobytes())
                indices.append((i + (nv - base)).astype('<u4').tobytes())
                nv += len(v)
                ni += i.size
            count = ni - start
            if count == 0:
                continue
            assert count % 3 == 0
            prim.append(pack('<5I', names.index(part), 0, start, count, base))
            paints.append(pack('<i', paint_idx))
        for (part, slot), chunks in self.draws.items():
            base = nv
            start = ni
            for v, i in chunks:
                vertices.append(v.tobytes())
                indices.append((i + (nv - base)).astype('<u4').tobytes())
                nv += len(v)
                ni += i.size
            count = ni - start
            if count == 0:
                continue
            assert count % 3 == 0
            prim.append(pack('<5I', names.index(part), slot, start, count, base))
            paints.append(pack('<i', -1))
        header = pack('<4s5I', b'DIGM', 4, len(nodes), len(prim), nv, ni)
        paint_table = pack('<I', len(PAINTS)) + b''.join(pack('<32s', p.encode('ascii')) for p in PAINTS)
        path.write_bytes(header + b''.join(nodes + prim + vertices + indices + [paint_table] + paints))
        print(f'{len(nodes)} parts, {len(prim)} draws, {nv} vertices, {ni//3} triangles, {path.stat().st_size} bytes')
