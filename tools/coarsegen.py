"""Deterministic DIGC v1 coarse-LOD generator from DIGM v4 meshes."""
from pathlib import Path
import struct
import numpy as np
from geometry import fnv1a_64

LEVEL_GRIDS = (0.012, 0.035)
LEVEL_THRESHOLDS = (0.01, 0.05)
SMALL_PRIM_TRIS = 48


def _simplify_prim(verts: np.ndarray, tris: np.ndarray, grid: float) -> np.ndarray:
    """Cluster vertices on a deterministic cubic grid and drop degenerate triangles."""
    if len(tris) <= SMALL_PRIM_TRIS:
        return tris.astype('<u4', copy=False).reshape(-1)

    cells = np.floor(verts.astype(np.float64) / grid + 1e-7).astype(np.int64)
    _, rep_indices, inverse = np.unique(cells, axis=0, return_index=True, return_inverse=True)
    remap = rep_indices[inverse.reshape(-1)].astype(np.uint32)

    mapped = remap[tris]
    keep = (mapped[:, 0] != mapped[:, 1]) & (mapped[:, 1] != mapped[:, 2]) & (mapped[:, 0] != mapped[:, 2])
    out = mapped[keep]
    if len(out) == 0:
        return tris.astype('<u4', copy=False).reshape(-1)

    # Deduplicate identical directed triangles (modulo cyclic vertex rotation) deterministically.
    a, b, c = out[:, 0], out[:, 1], out[:, 2]
    b_min = (b < a) & (b <= c)
    c_min = (c < a) & (c < b)
    rot = np.where(
        b_min[:, None],
        np.column_stack((b, c, a)),
        np.where(c_min[:, None], np.column_stack((c, a, b)), out),
    )
    _, first_idx = np.unique(rot, axis=0, return_index=True)
    first_idx.sort()
    dedup = out[first_idx]
    if len(dedup) == 0:
        return tris.astype('<u4', copy=False).reshape(-1)
    return dedup.astype('<u4', copy=False).reshape(-1)


def write_coarse(mesh_path: Path, out_path: Path) -> Path:
    mesh_path = Path(mesh_path)
    out_path = Path(out_path)
    buf = mesh_path.read_bytes()
    mesh_hash = fnv1a_64(buf)

    tag, ver, nparts, ndraw, nv, ni = struct.unpack_from('<4s5I', buf, 0)
    if tag != b'DIGM' or ver != 4 or ndraw == 0:
        raise ValueError(f'Expected valid DIGM v4 mesh, got tag={tag!r} ver={ver} ndraw={ndraw}')

    po = 24 + 64 * nparts
    vo = po + 20 * ndraw
    io = vo + 28 * nv
    raw_verts = np.frombuffer(buf, '<f4', nv * 7, vo).reshape(nv, 7)
    draws = [struct.unpack_from('<5I', buf, po + 20 * i) for i in range(ndraw)]

    prims: list[tuple[np.ndarray, np.ndarray, int]] = []
    keep_full = set()
    for j, (node, _, first, count, base) in enumerate(draws):
        # Thin screen lettering and the vehicle outline collapse on a 35 mm
        # grid. Retain the face with its already-unsimplified moving segments.
        label = struct.unpack_from('<32s', buf, 24 + 64 * node)[0].rstrip(b'\0')
        if label == b'cab_dial_field':
            keep_full.add(j)
        stop = draws[j + 1][4] if j + 1 < ndraw else nv
        max_local = stop - base
        if max_local <= 0 or count == 0 or count % 3 != 0:
            raise ValueError(f'Invalid DIGM primitive {j}: base={base} stop={stop} count={count}')
        verts = raw_verts[base:stop, :3]
        tris = np.frombuffer(buf, '<u4', count, io + 4 * first).reshape(-1, 3)
        if int(tris.max()) >= max_local:
            raise ValueError(f'Local index out of bounds in primitive {j}')
        prims.append((verts, tris, max_local))

    runs: list[bytes] = []
    index_chunks: list[bytes] = []
    total_indices = 0

    for grid in LEVEL_GRIDS:
        for j, (verts, tris, max_local) in enumerate(prims):
            idx = tris.reshape(-1) if j in keep_full else _simplify_prim(verts, tris, grid)
            assert idx.size > 0 and idx.size % 3 == 0 and int(idx.max()) < max_local
            runs.append(struct.pack('<II', total_indices, int(idx.size)))
            index_chunks.append(idx.tobytes())
            total_indices += int(idx.size)

    header = struct.pack(
        '<4sIQIIIff',
        b'DIGC',
        1,
        mesh_hash,
        len(LEVEL_GRIDS),
        ndraw,
        total_indices,
        LEVEL_THRESHOLDS[0],
        LEVEL_THRESHOLDS[1],
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(header + b''.join(runs) + b''.join(index_chunks))
    return out_path
