"""Offline geometry, config, rig and Luau step tests for G 350 d 6x6 Recovery Crane.

No game launch, no asset overwrites, no network. Runs directly against
tools/crane_kit.py, tools/geometry.py, tools/fleet.py and dq_g350d_45/crane_step.luau.
"""
from dataclasses import dataclass
from importlib import import_module
from math import cos, radians, sin
from pathlib import Path
import struct
import sys
import tempfile
import unittest

import numpy as np

if sys.version_info >= (3, 11):
    import tomllib
else:
    from pip._vendor import tomli as tomllib

import crane_kit as ck
import fleet
from geometry import (
    Model, O, PAINTS, PAINT, FENDERS, BUMPERS, RACK, GLASS, LAMP, BEACON,
)
import taillights


CRANE_STEP_PATH = Path(__file__).resolve().parents[1] / 'dq_g350d_45' / 'crane_step.luau'


@dataclass(frozen=True)
class CraneSpecStub:
    """Matches the v1.2.0 Spec fields for dq_g350d_crane even before fleet.py integrates it."""
    file: str = 'crane'
    id: str = 'dq_g350d_crane'
    label: str = 'G 350 d 6x6 | Recovery Crane'
    paint: tuple[float, float, float] = (0.840, 0.560, 0.120)
    lift: float = 0.170
    radius: float = 0.475
    width: float = 0.340
    track: float = 1.790
    pressure: int = 150
    mass: int = 4950
    diff: float = 6.40
    first: float = 7.60
    top_speed: float = 22.0
    steer: int = 34
    travel: float = 0.338
    spring: float = 1.90
    extension: float = 1.18
    pods: bool = False
    crane: bool = True

    @property
    def axles(self):
        return [('front', 1.49), ('middle', -1.425), ('rear', -1.425 - self.extension)]

    @property
    def centers(self):
        return {
            name[0] + side: (s * self.track / 2.0, self.radius, z)
            for name, z in self.axles
            for side, s in (('r', -1), ('l', 1))
        }

    @property
    def rig(self):
        return 'crane_rig.toml'

    @property
    def pin(self):
        return [0, 0.595, -2.575 - self.extension]

    @property
    def winch(self):
        return [0, 0.502 + self.lift, 2.324]

    @property
    def widen(self):
        return max(0.0, (self.track + self.width) / 2.0 - 0.964)

    @property
    def wheelbase(self):
        return self.axles[0][1] - self.axles[-1][1]


SPEC = CraneSpecStub()


def _part_world_points(m: Model, part_name: str) -> np.ndarray:
    chunks = []
    for store in (m.paint_draws, m.draws):
        for (p, _), draw_chunks in store.items():
            if p == part_name:
                for v, _ in draw_chunks:
                    chunks.append(v[:, :3])
    assert chunks, f'No vertices found for part {part_name}'
    return np.vstack(chunks) + m.parts[part_name][1]


def _decode_digm(buf: bytes):
    tag, ver, nparts, ndraw, nv, ni = struct.unpack_from('<4s5I', buf)
    assert (tag, ver) == (b'DIGM', 4)
    po = 24 + 64 * nparts
    vo = po + 20 * ndraw
    io = vo + 28 * nv
    tail = io + 4 * ni
    ncolors = struct.unpack_from('<I', buf, tail)[0]
    assert tail + 4 + 32 * ncolors + 4 * ndraw == len(buf)
    colors = [
        buf[tail + 4 + 32 * j: tail + 36 + 32 * j].split(b'\0')[0].decode('ascii')
        for j in range(ncolors)
    ]
    paints = struct.unpack_from(f'<{ndraw}i', buf, tail + 4 + 32 * ncolors)
    draws = [struct.unpack_from('<5I', buf, po + 20 * j) for j in range(ndraw)]
    nodes = [
        buf[24 + 64 * j: 56 + 64 * j].split(b'\0')[0].decode('ascii')
        for j in range(nparts)
    ]
    return nodes, draws, colors, paints, nv, ni


class CraneGeometryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = Model()
        cls.ret = ck.add_crane_superstructure(cls.m, SPEC)

    def test_root_parts_pivots_and_state(self):
        m = self.m
        dy = SPEC.lift
        self.assertEqual(self.ret, 'body')
        self.assertEqual(m.active, 'body')
        np.testing.assert_allclose(m.offset, O)

        expected_roots = {
            'outrigger_l': (0.88, 0.78 + dy, -0.68),
            'outrigger_r': (-0.88, 0.78 + dy, -0.68),
            'jack_l': (0.92, 0.72 + dy, -0.68),
            'jack_r': (-0.92, 0.72 + dy, -0.68),
            'crane_turret': (0.0, 1.32 + dy, -0.72),
            'crane_boom': (0.0, 2.02 + dy, -0.72),
            'crane_tele': (0.0, 2.02 + dy, -2.55),
            'crane_hang_x': (0.0, 1.96 + dy, -3.25),
            'crane_hang_z': (0.0, 1.96 + dy, -3.25),
            'crane_hook': (0.0, 1.62 + dy, -3.25),
        }
        for name, pivot in expected_roots.items():
            self.assertIn(name, m.parts)
            parent, actual = m.parts[name]
            self.assertIsNone(parent, f'{name} must be a root part (parent=None) for [[body]]')
            np.testing.assert_allclose(actual, pivot, atol=1e-6)

        expected_children = {
            'crane_cyl_barrel': 'crane_turret',
            'crane_cyl_rod': 'crane_boom',
            'crane_cable_base': 'crane_tele',
            'crane_cable_barrel': 'crane_tele',
            'crane_cable_shaft': 'crane_tele',
            'crane_cable_end': 'crane_hook',
        }
        for child, expected_parent in expected_children.items():
            self.assertIn(child, m.parts)
            self.assertEqual(m.parts[child][0], expected_parent)

    def test_normals_winding_and_no_slot_collisions(self):
        m = self.m
        # Check every single triangle in both paint_draws (slot 0) and draws (non-zero slots).
        self.assertTrue(m.paint_draws, 'Expected paintable zones in m.paint_draws')
        self.assertTrue(m.draws, 'Expected material draws in m.draws')

        seen_paint_keys = set()
        for (name, paint_idx), chunks in m.paint_draws.items():
            self.assertIn(name, m.parts)
            self.assertGreaterEqual(paint_idx, 0)
            self.assertLess(paint_idx, len(PAINTS))
            self.assertNotIn((name, paint_idx), seen_paint_keys)
            seen_paint_keys.add((name, paint_idx))
            self._check_chunks(f'{name}[paint:{PAINTS[paint_idx]}]', chunks)

        seen_slot_keys = set()
        used_slots = set()
        for (name, slot), chunks in m.draws.items():
            self.assertIn(name, m.parts)
            self.assertNotEqual(slot, 0, 'Slot 0 must stay exclusively in paint_draws')
            self.assertIn(slot, (5, 6, 7, 10, 11))
            self.assertNotIn((name, slot), seen_slot_keys)
            seen_slot_keys.add((name, slot))
            used_slots.add(slot)
            self._check_chunks(f'{name}[slot:{slot}]', chunks)

        # Must exercise GLASS (5), LAMP (6), BEACON (7), and matte/metal (10)
        self.assertTrue({5, 6, 7, 10}.issubset(used_slots))
        # Must exercise PAINT, FENDERS, BUMPERS, RACK paint zones on body
        body_paint_indices = {idx for (p, idx) in m.paint_draws if p == 'body'}
        for zone in (PAINT, FENDERS, BUMPERS, RACK):
            self.assertIn(PAINTS.index(zone), body_paint_indices)

    def _check_chunks(self, label, chunks):
        for v, idx in chunks:
            self.assertGreater(idx.size, 0, label)
            self.assertEqual(idx.size % 3, 0, label)
            tris = v[idx.reshape(-1, 3), :6]
            self.assertTrue(np.isfinite(tris).all(), f'Non-finite vertex/normal in {label}')
            norms = np.linalg.norm(tris[:, :, 3:], axis=2)
            np.testing.assert_allclose(norms, 1.0, atol=1e-5, err_msg=label)
            a, b, c = tris[:, :, :3].transpose(1, 0, 2)
            winding = (np.cross(b - a, c - a) * tris[:, :, 3:].mean(axis=1)).sum(axis=1)
            self.assertTrue((winding > 0).all(), f'Inverted or degenerate winding in {label}')

    def test_boom_cylinder_and_hook_geometry(self):
        m = self.m
        dy = SPEC.lift
        # Boom lift cylinder geometry stays engaged and never pokes through across 0..70 deg
        p_barrel = m.parts['crane_cyl_barrel'][1]
        p_rod = m.parts['crane_cyl_rod'][1]
        p_pivot = m.parts['crane_boom'][1]
        r0 = p_rod - p_pivot

        barrel_local = np.vstack([v[:, :3] for v, _ in m.draws['crane_cyl_barrel', 10]])
        rod_local = np.vstack([v[:, :3] for v, _ in m.draws['crane_cyl_rod', 10]])
        barrel_len = float(barrel_local[:, 2].max())
        rod_len = float(rod_local[:, 2].max())

        for deg in (0.0, 35.0, 70.0):
            a = radians(deg)
            ca, sa = cos(a), sin(a)
            # Rotate around +X axis (right-hand rule raises rear-pointing -Z boom upward)
            r_rot = np.array([r0[0], r0[1] * ca - r0[2] * sa, r0[1] * sa + r0[2] * ca])
            dist = float(np.linalg.norm((p_pivot + r_rot) - p_barrel))
            self.assertGreater(dist, barrel_len, f'Barrel exceeds pin distance at {deg} deg')
            self.assertGreater(dist, rod_len, f'Rod pokes past barrel pivot at {deg} deg')
            self.assertGreater(barrel_len + rod_len - dist, 0.15, f'Cylinder separates at {deg} deg')

        # Unit-length hoist cable shaft spans local Z = 0.0..1.0 for [[cylinder]] stretching
        shaft_local = np.vstack([v[:, :3] for v, _ in m.draws['crane_cable_shaft', 10]])
        self.assertAlmostEqual(float(shaft_local[:, 2].min()), 0.0, places=4)
        self.assertAlmostEqual(float(shaft_local[:, 2].max()), 1.0, places=4)

        # Hook throat surrounds [0.0, 1.46 + dy, -3.25]
        hook_pts = _part_world_points(m, 'crane_hook')
        throat = np.array([0.0, 1.46 + dy, -3.25])
        dists = np.linalg.norm(hook_pts - throat, axis=1)
        self.assertLess(dists.min(), 0.08)
        self.assertLess(hook_pts[:, 1].min(), throat[1] - 0.04)
        self.assertGreater(hook_pts[:, 1].max(), throat[1] + 0.20)

        # Jack pad ground clearance at rest, reach below ground at 0.95 m travel,
        # and continuous telescopic overlap inside outrigger barrel with zero air gap.
        for side in ('l', 'r'):
            jack_pts = _part_world_points(m, f'jack_{side}')
            out_pts = _part_world_points(m, f'outrigger_{side}')
            y_min = float(jack_pts[:, 1].min())
            y_max = float(jack_pts[:, 1].max())
            out_y_min = float(out_pts[:, 1].min())
            out_y_max = float(out_pts[:, 1].max())
            self.assertGreater(y_min, 0.65)
            self.assertLess(y_min - 0.95, -0.10)
            self.assertLess(y_max, out_y_max + 0.01)
            self.assertGreater(y_max - 0.95, out_y_min + 0.03)

        # HQ hitch pin top sits at [0, 0.698, -3.755]
        body_pts = _part_world_points(m, 'body')
        pin_cap = np.array([0.0, 0.595 + 0.101, SPEC.pin[2]])
        self.assertLess(float(np.linalg.norm(body_pts - pin_cap, axis=1).min()), 0.005)

    def test_digm_v4_export_and_determinism(self):
        m2 = Model()
        ck.add_crane_superstructure(m2, SPEC)
        with tempfile.TemporaryDirectory() as td:
            p1 = Path(td) / 'c1.mesh'
            p2 = Path(td) / 'c2.mesh'
            self.m.save(p1)
            m2.save(p2)
            b1 = p1.read_bytes()
            b2 = p2.read_bytes()
            self.assertEqual(b1, b2)
            nodes, draws, colors, paints, nv, ni = _decode_digm(b1)
            self.assertEqual(colors, list(PAINTS))
            self.assertGreater(nv, 1000)
            self.assertEqual(ni % 3, 0)
            # Ensure no duplicate (node, slot, paint_area) primitive collisions
            prim_keys = [(nodes[n], slot, paints[i]) for i, (n, slot, _, _, _) in enumerate(draws)]
            self.assertEqual(len(prim_keys), len(set(prim_keys)))


class CraneConfigAndRigTest(unittest.TestCase):
    def _build_patched(self):
        d = fleet.vehicle(SPEC, taillights.lamp_points())
        # Simulate v1.2.0 controls present in vehicle_template.toml before crane patch
        d['control'].extend([
            {'name': 'outlet', 'label': 'Trailer hydraulics', 'kind': 'axis',
             'ends': ['lower', 'raise'], 'key': 'O / I'},
            {'name': 'hood_open', 'label': 'Hood', 'kind': 'toggle', 'key': 'H'},
            {'name': 'door_l_open', 'label': 'Left door', 'kind': 'toggle', 'key': 'N'},
            {'name': 'door_r_open', 'label': 'Right door', 'kind': 'toggle', 'key': 'M'},
            {'name': 'door_rear_open', 'label': 'Rear door', 'kind': 'toggle', 'key': 'B'},
        ])
        return ck.crane_vehicle_patch(d, SPEC)

    def test_vehicle_patch_schema_and_toml_roundtrip(self):
        d = self._build_patched()
        dy = SPEC.lift

        # TOML serialization roundtrip must be lossless
        text = fleet.text_table(d)
        parsed = tomllib.loads(text)
        self.assertEqual(parsed['scripts']['step'], 'crane_step.luau')
        self.assertEqual(parsed['deck'], {'body': 'frame'})
        self.assertEqual(
            [f['body'] for f in parsed['model']['frames']],
            ['frame', 'crane_turret', 'crane_boom', 'crane_tele', 'crane_hook'],
        )
        self.assertEqual(parsed['warning_light']['part'], 'body')
        np.testing.assert_allclose(parsed['warning_light']['at'], [0.0, 2.25 + dy, 0.18])

        # 1 root frame + 10 movable bodies
        bodies = {b['name']: b for b in parsed['body']}
        self.assertEqual(len(bodies), 11)

        posed_names = ('outrigger_l', 'outrigger_r', 'jack_l', 'jack_r')
        forbidden_posed_body_keys = {
            'mass', 'center_of_mass', 'inertia', 'inertia_box',
            'friction', 'damping', 'solver', 'soil', 'grip',
        }
        for name in posed_names:
            self.assertFalse(
                forbidden_posed_body_keys & set(bodies[name]),
                f'Posed body {name} must not define Jolt mass/inertia/damping fields',
            )
        for name in ('outrigger_l', 'outrigger_r'):
            self.assertFalse(bodies[name]['shape'][0]['ground'])
        for name in ('jack_l', 'jack_r'):
            self.assertTrue(bodies[name]['shape'][0]['ground'])

        dynamic_names = ('crane_turret', 'crane_boom', 'crane_tele',
                         'crane_hang_x', 'crane_hang_z', 'crane_hook')
        for name in dynamic_names:
            b = bodies[name]
            self.assertGreater(b['mass'], 0)
            self.assertIn('inertia_box', b)
            self.assertIn('damping', b)

        # 10 joints, hinge stop spans <= 350 deg and holding 0 at rest
        joints = {j['name']: j for j in parsed['joint']}
        self.assertEqual(len(joints), 10)
        for name in posed_names:
            self.assertTrue(joints[name].get('posed'))
            self.assertEqual(joints[name]['kind'], 'slider')
        for j in joints.values():
            if j['kind'] == 'hinge':
                self.assertLessEqual(j['max_deg'] - j['min_deg'], 350.0)
                self.assertLessEqual(j['min_deg'], 0.0)
                self.assertGreaterEqual(j['max_deg'], 0.0)
            else:
                self.assertLessEqual(j['min'], 0.0)
                self.assertGreaterEqual(j['max'], 0.0)

        # 10 rams on pump = "hydraulics"; posed rams without force/relief/inertia
        self.assertTrue(any(p['name'] == 'hydraulics' for p in parsed['pump']))
        rams = {r['name']: r for r in parsed['ram']}
        self.assertEqual(len(rams), 10)
        for name in ('outrigger_l_ram', 'outrigger_r_ram', 'jack_l_ram', 'jack_r_ram'):
            r = rams[name]
            self.assertEqual(r['pump'], 'hydraulics')
            for bad in ('force', 'relief', 'inertia', 'damping', 'float_relief'):
                self.assertNotIn(bad, r)
        for name in ('hang_x_ram', 'hang_z_ram'):
            self.assertEqual(rams[name]['float_relief'], 40)

        # Recovery hook on crane_hook
        hook_rec = [r for r in parsed['recovery'] if r.get('body') == 'crane_hook']
        self.assertEqual(len(hook_rec), 1)
        np.testing.assert_allclose(hook_rec[0]['at'], [0.0, 1.46 + dy, -3.25])
        self.assertFalse(hook_rec[0]['drawn'])

        # Frame collision boxes clear HQ hitch pin [0, 0.595, -3.755]
        _, pin_y, pin_z = SPEC.pin
        for box in bodies['frame']['shape']:
            self.assertGreater(box['radius'], 0)
            self.assertLess(box['radius'], min(box['box']))
            bot = np.subtract(box['at'], box['box'])
            if bot[2] < pin_z + 0.21:
                self.assertGreater(bot[1], pin_y + 0.21)

    def test_controls_and_panels_validator_rules(self):
        d = self._build_patched()
        controls = {c['name']: c for c in d['control']}
        self.assertEqual(controls['outlet']['key'], 'PageUp / PageDown')
        self.assertEqual(controls['door_r_open']['key'], 'V')
        self.assertEqual(controls['door_rear_open']['key'], 'G')
        self.assertEqual(controls['door_rear_open']['label'], 'Tool locker')
        self.assertEqual(controls['crane_legs']['key'], 'X / Z')
        self.assertEqual(controls['crane_slew']['key'], 'Left / Right')
        self.assertEqual(controls['crane_boom']['key'], 'Up / Down')
        self.assertEqual(controls['crane_tele']['key'], 'L / J')
        self.assertEqual(controls['crane_hook']['key'], 'I / K')
        self.assertEqual(controls['crane_load']['key'], 'U')
        self.assertEqual(controls['crane_load']['kind'], 'press')

        # Zero individual key collisions (splitting "A / B" pairs into key tokens)
        used_tokens = {}
        for c in d['control']:
            if 'key' not in c:
                self.assertEqual(c['kind'], 'select')
                continue
            for tok in [t.strip().lower() for t in c['key'].split('/')]:
                self.assertNotIn(
                    tok, used_tokens,
                    f'Key {tok!r} collides between {used_tokens.get(tok)} and {c["name"]}',
                )
                used_tokens[tok] = c['name']

        # Panel validator rules: max 4 panels, unique controls across panels, <= 1 axis/hold per panel
        panels = {p['name']: p for p in d['panel']}
        self.assertLessEqual(len(d['panel']), 4)
        self.assertIn('panel_crane_l', panels)
        self.assertIn('panel_crane_r', panels)
        self.assertIn('door_rear_open', panels['panel_crane_l']['controls'])
        self.assertIn('door_r_open', panels['panel_crane_r']['controls'])
        claimed = {}
        for pname, panel in panels.items():
            self.assertGreater(panel['reach'], 0.5)
            held_count = 0
            for cname in panel['controls']:
                self.assertIn(cname, controls)
                self.assertNotIn(cname, claimed, f'Control {cname} duplicated on {pname}')
                claimed[cname] = pname
                if controls[cname]['kind'] in ('axis', 'hold'):
                    held_count += 1
            self.assertLessEqual(held_count, 1, f'Panel {pname} has >1 axis/hold control')

    def test_rig_rows_match_model_and_frames(self):
        m = Model()
        ck.add_crane_superstructure(m, SPEC)
        d = self._build_patched()
        rig = ck.crane_rig_rows(SPEC)
        self.assertIn('pinned_ram', rig)
        self.assertEqual(len(rig['pinned_ram']), 1)
        n_frames = len(d['model']['frames'])
        for row in rig['pinned_ram']:
            barrel, rod = row['barrel'], row['rod']
            self.assertIn(barrel, m.parts)
            self.assertIn(rod, m.parts)
            self.assertNotEqual(barrel, rod)
            self.assertNotEqual(m.parts[barrel][0], rod)
            self.assertNotEqual(m.parts[rod][0], barrel)
            self.assertGreaterEqual(row['frame'], 0)
            self.assertLess(row['frame'], n_frames)
            self.assertIn(row['up'], ('x', 'y', 'z'))
        self.assertIn('cylinder', rig)
        self.assertEqual(len(rig['cylinder']), 1)
        cyl = rig['cylinder'][0]
        cyl_parts = [cyl['base'], cyl['end'], cyl['barrel'], cyl['shaft']]
        self.assertEqual(len(cyl_parts), len(set(cyl_parts)))
        for p in cyl_parts:
            self.assertIn(p, m.parts)
        self.assertAlmostEqual(cyl['barrel_length_m'], 0.04, places=6)
        self.assertEqual(cyl['pin_axis'], [1.0, 0.0, 0.0])


CRANE_LUA_MOCK = '''
local state = {
    levers = {
        hood_open = 0, door_l_open = 0, door_r_open = 0, door_rear_open = 0,
        crane_legs = 0, crane_slew = 0, crane_boom = 0, crane_tele = 0, crane_hook = 0,
    },
    pressed = { crane_load = false },
    joints = {
        outrigger_l = 0, outrigger_r = 0, jack_l = 0, jack_r = 0,
        crane_slew = 0, crane_boom = 0, crane_tele = 0,
        crane_hang_x = 0, crane_hang_z = 0, crane_hoist = 0,
    },
    door_vals = { hood_pos = 0, door_l_pos = 0, door_r_pos = 0, door_rear_pos = 0 },
    asks = {},
    floats = {},
    bears = { jack_l = false, jack_r = false },
    bears_calls = {},
    contacts = { jack_l = {}, jack_r = {} },
    chain_pull_n = 0,
    bumper_pull_n = 0,
    last_chain_pull_idx = nil,
    toasts = {},
}

vector = {
    create = function(x, y, z) return { x = x, y = y, z = z } end
}

local function make_body(name)
    return {
        bears = function(self, pos, hx, hz)
            state.bears_calls[name] = { pos = pos, hx = hx, hz = hz }
            return state.bears[name] == true
        end,
        contacts = function(self)
            return state.contacts[name] or {}
        end,
    }
end

local function make_ram(name)
    state.asks[name] = 0
    state.floats[name] = false
    return {
        ask = function(...)
            local argc = select('#', ...)
            assert(argc == 2 or argc == 3, "ram:ask takes 1 or 2 args on " .. name)
            local _, v = ...
            assert(v == v and v >= -1.0001 and v <= 1.0001, "invalid ram ask on " .. name)
            state.asks[name] = v
        end,
        float = function(...)
            assert(select('#', ...) == 1, "ram:float() takes no arguments on " .. name)
            state.floats[name] = true
        end,
    }
end

local function make_value(name)
    return {
        get = function(...) assert(select('#', ...) == 1, "value:get takes 0 args"); return state.door_vals[name] or 0 end,
        set = function(...)
            assert(select('#', ...) == 2, "value:set takes 1 arg")
            local _, v = ...
            assert(v == v and v >= 0 and v <= 1, "invalid value on " .. name)
            state.door_vals[name] = v
        end,
    }
end

machine = {
    lever = function(...) assert(select('#', ...) == 1, "lever takes 1 arg"); local name = ...; return state.levers[name] or 0 end,
    pressed = function(...) assert(select('#', ...) == 1, "pressed takes 1 arg"); local name = ...; return state.pressed[name] == true end,
    joint = function(...) assert(select('#', ...) == 1, "joint takes 1 arg"); local name = ...; return state.joints[name] or 0 end,
    ram = function(...) assert(select('#', ...) == 1, "machine.ram takes 1 arg alone"); local name = ...; return make_ram(name) end,
    body = function(...) assert(select('#', ...) == 1, "body takes 1 arg"); local name = ...; return make_body(name) end,
    value = function(...) assert(select('#', ...) == 1, "value takes 1 arg"); local name = ...; return make_value(name) end,
    chain_pull = function(...)
        local argc = select('#', ...)
        assert(argc <= 1, "chain_pull takes 0 or 1 arg")
        local idx = ...
        state.last_chain_pull_idx = idx
        if idx == 5 then return state.chain_pull_n end
        if idx == nil then return math.max(state.chain_pull_n, state.bumper_pull_n) end
        return state.bumper_pull_n
    end,
    toast = function(...) assert(select('#', ...) == 1, "toast takes 1 arg"); local msg = ...; state.toasts[#state.toasts + 1] = tostring(msg) end,
}

return state
'''


class CraneStepLuauTest(unittest.TestCase):
    def _load_runtime(self):
        self.assertTrue(CRANE_STEP_PATH.is_file(), f'Missing {CRANE_STEP_PATH}')
        lua = import_module('lupa.lua51').LuaRuntime(register_eval=False, register_builtins=False)
        state = lua.execute(CRANE_LUA_MOCK)
        lua.execute(CRANE_STEP_PATH.read_text('utf8'))
        step_fn = lua.globals().step
        self.assertIsNotNone(step_fn)
        return lua, state, step_fn

    def _integrate(self, state, dt):
        # Integrate simulated physical joints from ram commands
        rates = {
            ('outrigger_l', 'outrigger_l_ram', 0.0, 0.85): 0.45,
            ('outrigger_r', 'outrigger_r_ram', 0.0, 0.85): 0.45,
            ('jack_l', 'jack_l_ram', 0.0, 0.95): 0.35,
            ('jack_r', 'jack_r_ram', 0.0, 0.95): 0.35,
            ('crane_slew', 'slew_ram', -175.0, 175.0): 26.0,
            ('crane_boom', 'boom_ram', 0.0, 70.0): 16.0,
            ('crane_tele', 'tele_ram', 0.0, 2.15): 0.55,
            ('crane_hoist', 'hoist_ram', 0.0, 5.20): 0.75,
        }
        for (jname, rname, lo, hi), rate in rates.items():
            nxt = state.joints[jname] + state.asks[rname] * rate * dt
            state.joints[jname] = max(lo, min(hi, nxt))

    def test_load_telemetry_and_overload_warning(self):
        _, s, step = self._load_runtime()

        # 0 N hook load even while towing 60 kN from bumper recovery eye (#1..#4): must query index 5 and stay 0.00 t
        s.chain_pull_n = 0.0
        s.bumper_pull_n = 60000.0
        s.pressed.crane_load = True
        step(1 / 60)
        s.pressed.crane_load = False
        self.assertEqual(s.last_chain_pull_idx, 5)
        toasts = list(s.toasts.values())
        self.assertEqual(len(toasts), 1)
        self.assertIn('0.00 t', toasts[0])
        self.assertIn('0 kg', toasts[0])

        # 15 kN load (~1529 kg, 1.53 t): safe load, no automatic overload warning
        s.chain_pull_n = 15000.0
        for _ in range(30):
            step(1 / 60)
        self.assertEqual(len(list(s.toasts.values())), 1)
        s.pressed.crane_load = True
        step(1 / 60)
        s.pressed.crane_load = False
        toasts = list(s.toasts.values())
        self.assertEqual(len(toasts), 2)
        self.assertIn('1.53 t', toasts[1])

        # 32 kN load (~3262 kg > 2800 kg): triggers overload toast, throttled by 4 s cooldown
        s.chain_pull_n = 32000.0
        step(1 / 60)
        toasts = list(s.toasts.values())
        self.assertEqual(len(toasts), 3)
        self.assertIn('overload', toasts[2].lower())

        # During next 3 seconds: no spam
        for _ in range(180):
            step(1 / 60)
        self.assertEqual(len(list(s.toasts.values())), 3)

        # After > 4 s total: triggers again
        for _ in range(90):
            step(1 / 60)
        self.assertEqual(len(list(s.toasts.values())), 4)

    def test_outrigger_sequence_bears_and_contacts(self):
        lua, s, step = self._load_runtime()
        dt = 1 / 60

        # Extend: beams must extend before jacks move
        s.levers.crane_legs = 1.0
        step(dt)
        self.assertGreater(s.asks.outrigger_l_ram, 0.5)
        self.assertGreater(s.asks.outrigger_r_ram, 0.5)
        self.assertEqual(s.asks.jack_l_ram, 0.0)
        self.assertEqual(s.asks.jack_r_ram, 0.0)

        # Run until beams pass 0.82 m and jacks begin lowering
        for _ in range(180):
            step(dt)
            self._integrate(s, dt)
            if s.joints.outrigger_l > 0.82 and s.joints.outrigger_r > 0.82:
                break
        step(dt)
        self.assertGreater(s.asks.jack_l_ram, 0.5)
        self.assertGreater(s.asks.jack_r_ram, 0.5)

        # Ground jack_l via bears(): verify item-space rest coords (±0.92, 0.765, -0.68) and +0.035 m preload stroke
        self._integrate(s, 0.5)
        jl_touch = s.joints.jack_l
        s.bears.jack_l = True
        step(dt)
        self.assertAlmostEqual(s.bears_calls.jack_l.pos.x, 0.92, places=4)
        self.assertAlmostEqual(s.bears_calls.jack_l.pos.y, 0.765, places=4)
        self.assertAlmostEqual(s.bears_calls.jack_l.pos.z, -0.68, places=4)
        self.assertAlmostEqual(s.bears_calls.jack_r.pos.x, -0.92, places=4)
        self.assertAlmostEqual(s.bears_calls.jack_r.pos.y, 0.765, places=4)
        self.assertAlmostEqual(s.bears_calls.jack_r.pos.z, -0.68, places=4)
        self.assertGreater(s.asks.jack_l_ram, 0.0)
        self.assertLessEqual(s.asks.jack_l_ram, 0.51)
        self.assertGreater(s.asks.jack_r_ram, 0.5)
        # Integrate preload stroke (~0.035 m) until jack_l seats firmly and stops
        for _ in range(30):
            step(dt)
            self._integrate(s, dt)
        self.assertEqual(s.asks.jack_l_ram, 0.0)
        self.assertGreaterEqual(s.joints.jack_l - jl_touch, 0.032)
        self.assertGreater(s.asks.jack_r_ram, 0.1)

        # Ground jack_r via contacts() vertical force > 2500 N -> jack_r stops too
        s.contacts.jack_r = lua.eval('{{ force = 3200, normal = { x = 0, y = 0.95, z = 0 } }}')
        step(dt)
        self.assertEqual(s.asks.jack_r_ram, 0.0)

        # Retract: jacks must retract before beams move inward
        s.bears.jack_l = False
        s.contacts.jack_r = lua.eval('{}')
        s.levers.crane_legs = -1.0
        step(dt)
        self.assertLess(s.asks.jack_l_ram, -0.1)
        self.assertLess(s.asks.jack_r_ram, -0.1)
        self.assertEqual(s.asks.outrigger_l_ram, 0.0)
        self.assertEqual(s.asks.outrigger_r_ram, 0.0)

        # Run until fully stowed
        for _ in range(360):
            step(dt)
            self._integrate(s, dt)
        self.assertLessEqual(s.joints.jack_l, 0.01)
        self.assertLessEqual(s.joints.jack_r, 0.01)
        self.assertLessEqual(s.joints.outrigger_l, 0.02)
        self.assertLessEqual(s.joints.outrigger_r, 0.02)

    def test_doors_coexistence_and_free_hook_float(self):
        _, s, step = self._load_runtime()
        dt = 1 / 60

        # Open hood, both cab doors and tool locker while slewing left (+1), raising boom (+1), lowering hook (-1)
        s.levers.hood_open = 1.0
        s.levers.door_l_open = 1.0
        s.levers.door_r_open = 1.0
        s.levers.door_rear_open = 1.0
        s.levers.crane_slew = 1.0
        s.levers.crane_boom = 1.0
        s.levers.crane_tele = 1.0
        s.levers.crane_hook = -1.0

        for _ in range(60):
            step(dt)
            self._integrate(s, dt)

        # All 4 doors fully open (~0.56 s at 1.8/s)
        for vname in ('hood_pos', 'door_l_pos', 'door_r_pos', 'door_rear_pos'):
            self.assertAlmostEqual(s.door_vals[vname], 1.0, places=5)

        # Crane joints moved in expected directions & hook gimbal floats freely
        self.assertTrue(s.floats.hang_x_ram)
        self.assertTrue(s.floats.hang_z_ram)
        self.assertLess(s.joints.crane_slew, -15.0)
        self.assertGreater(s.joints.crane_boom, 10.0)
        self.assertGreater(s.joints.crane_tele, 0.3)
        self.assertGreater(s.joints.crane_hoist, 0.4)

        # Raising hook (+1, I) retracts crane_hoist back toward 0
        hoist_low = s.joints.crane_hoist
        s.levers.crane_hook = 1.0
        for _ in range(30):
            step(dt)
            self._integrate(s, dt)
        self.assertLess(s.joints.crane_hoist, hoist_low - 0.1)

        # Co-op ownership handoff: external door value mutation must not snap back
        s.door_vals.door_l_pos = 0.5
        s.levers.door_l_open = 1.0
        step(dt)
        self.assertAlmostEqual(s.door_vals.door_l_pos, 0.5 + 1.8 * dt, places=5)

        # Close doors while keeping crane idle
        s.levers.hood_open = 0.0
        s.levers.door_l_open = 0.0
        s.levers.door_r_open = 0.0
        s.levers.door_rear_open = 0.0
        for _ in range(60):
            step(dt)
        for vname in ('hood_pos', 'door_l_pos', 'door_r_pos', 'door_rear_pos'):
            self.assertAlmostEqual(s.door_vals[vname], 0.0, places=5)

    def test_fps_invariance_and_nan_safety(self):
        final_doors = {}
        for fps in (15, 60, 240):
            _, s, step = self._load_runtime()
            s.levers.hood_open = 1.0
            s.levers.crane_boom = 0.8
            s.levers.crane_legs = 1.0
            for _ in range(fps):
                step(1.0 / fps)
                self._integrate(s, 1.0 / fps)
            final_doors[fps] = s.door_vals.hood_pos
            self.assertAlmostEqual(s.door_vals.hood_pos, 1.0, places=5)
            self.assertGreater(s.joints.crane_boom, 8.0)

            # Edge dt values: 0, negative, NaN, inf, huge spike
            for bad_dt in (0.0, -1.0, float('nan'), float('inf'), float('-inf'), 10.0):
                step(bad_dt)
            for k in ('outrigger_l_ram', 'outrigger_r_ram', 'jack_l_ram', 'jack_r_ram',
                      'slew_ram', 'boom_ram', 'tele_ram', 'hoist_ram'):
                self.assertTrue(np.isfinite(s.asks[k]), f'Non-finite ram ask {k} at {fps} FPS')
            for k in ('hood_pos', 'door_l_pos', 'door_r_pos', 'door_rear_pos'):
                self.assertTrue(np.isfinite(s.door_vals[k]), f'Non-finite door value {k} at {fps} FPS')

        self.assertEqual(final_doors[15], final_doors[60])
        self.assertEqual(final_doors[60], final_doors[240])


if __name__ == '__main__':
    unittest.main()
