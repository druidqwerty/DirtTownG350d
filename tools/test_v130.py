"""Offline unit tests for v1.3.0 additions:
- 6th unit: G 350 d 6x6 Heavy Tipper (telescope kinematics, hopper/tailgate, bed_voice)
- 7th unit: G 350 d 4x4 Utility Plow (3x pinned_ram kinematics, grade_hold/screen, plow_step.luau)
- 8th unit: G 350 d Expedition Ramp Trailer (ramp cylinders, tow_eye, trailer_step.luau)
- Fleet-wide live rigid_axle, driveshaft, beam & hydraulic hoses.
"""
from importlib import import_module
from math import cos, isfinite, radians, sin
from pathlib import Path
import sys
import unittest

import numpy as np

if sys.version_info >= (3, 11):
    import tomllib
else:
    from pip._vendor import tomli as tomllib

from check import MOD, check_bindings, decode, table
import fleet

LuaRuntime = import_module('lupa.lua51').LuaRuntime


class TestTipperKinematics(unittest.TestCase):
    def test_4stage_telescope_reaches_full_52deg_dump_without_separation(self):
        car = table('tipper.toml')
        rig = table('tipper_rig.toml')
        frames = car['model']['frames']
        p_base = np.asarray(frames[3]['at'], dtype=float)
        p_top0 = np.asarray(frames[4]['at'], dtype=float)
        hinge = np.asarray(car['joint'][0]['at'], dtype=float)
        r0 = p_top0 - hinge

        tel = rig['telescope'][0]
        self.assertEqual(len(tel['parts']), 4)
        stage_len = float(tel['stage_len'])
        rest_dist = float(np.linalg.norm(p_top0 - p_base))
        self.assertAlmostEqual(rest_dist, stage_len, places=2)

        bed_body = [b for b in car['body'] if b['name'] == 'bed'][0]
        hopper = bed_body['shape'][0]['hopper']
        floor_front = np.array([0.0, hopper['floor_y'] - 0.02, hopper['front_z'] + 0.04]) - hinge

        for deg in (0.0, 15.0, 35.0, 44.0, 52.0):
            # axis = [-1, 0, 0]: +deg rotates +Z forward bed upward (+Y)
            a = radians(deg)
            ca, sa = cos(a), sin(a)
            r_rot = np.array([r0[0], r0[1] * ca + r0[2] * sa, -r0[1] * sa + r0[2] * ca])
            p_top = hinge + r_rot
            dist = float(np.linalg.norm(p_top - p_base))
            self.assertGreater(dist, 0.84, f'Telescope compressed too short at {deg} deg')
            self.assertLess(dist, 4.0 * stage_len - 0.12, f'4-stage telescope separates at {deg} deg')
            # Hoist line must stay strictly IN FRONT OF (+Z) the dump bed floor corner at every dump angle!
            fl_rot = hinge + np.array([0.0, floor_front[1] * ca + floor_front[2] * sa, -floor_front[1] * sa + floor_front[2] * ca])
            t_fl = (fl_rot[1] - p_base[1]) / max(p_top[1] - p_base[1], 1e-6)
            z_hoist_at_fl = p_base[2] + t_fl * (p_top[2] - p_base[2])
            self.assertGreater(z_hoist_at_fl, fl_rot[2] + 0.02, f'Hoist pierces dump bed floor at {deg} deg')

    def test_hopper_tailgate_and_voice_parity(self):
        car = table('tipper.toml')
        bed_body = [b for b in car['body'] if b['name'] == 'bed'][0]
        hopper = bed_body['shape'][0]['hopper']
        tg = car['tailgate'][0]
        self.assertAlmostEqual(tg['foot'][1], hopper['floor_y'] + hopper['lip_rise'], places=4)
        self.assertAlmostEqual(tg['foot'][2], hopper['lip_z'], places=4)
        self.assertAlmostEqual(tg['top'][1], hopper['rail_y'] - 0.02, places=2)
        self.assertTrue(car['container'][0]['sells'])
        for k in ('klonk_pitch', 'bang_from', 'bang_hard'):
            self.assertEqual(car['bed_voice'][0][k], car['jolt_voice'][0][k])


class TestPlowKinematicsAndScript(unittest.TestCase):
    def test_lift_and_angle_cylinders_stay_engaged_across_full_travel(self):
        car = table('plow.toml')
        buf = (MOD / 'plow.mesh').read_bytes()
        parts, geo, _ = decode(buf)

        # 1. Lift cylinder across -13..+16 deg around [-1, 0, 0]
        j_lift = [j for j in car['joint'] if j['name'] == 'blade_lift'][0]
        hinge = np.asarray(j_lift['at'], dtype=float)
        p_b = parts['plow_lift_barrel']
        p_r0 = parts['plow_lift_rod']
        r0 = p_r0 - hinge
        b_len = float((geo['plow_lift_barrel'] - p_b)[:, 2].max())
        r_len = float((geo['plow_lift_rod'] - p_r0)[:, 2].max())
        for deg in (-13.0, 0.0, 16.0):
            a = radians(deg)
            ca, sa = cos(a), sin(a)
            r_rot = np.array([r0[0], r0[1] * ca + r0[2] * sa, -r0[1] * sa + r0[2] * ca])
            dist = float(np.linalg.norm((hinge + r_rot) - p_b))
            self.assertGreater(dist, b_len, f'Lift barrel bottoms out at {deg} deg')
            self.assertGreater(dist, r_len, f'Lift rod pokes through barrel at {deg} deg')
            self.assertGreater(b_len + r_len - dist, 0.002, f'Lift cylinder separates at {deg} deg')

        # 2. Left & right angle cylinders across -24..+24 deg around [0, 1, 0]
        j_head = [j for j in car['joint'] if j['name'] == 'blade_head'][0]
        swiv = np.asarray(j_head['at'], dtype=float)
        for side in ('l', 'r'):
            p_ab = parts[f'plow_ang_{side}_barrel']
            p_ar0 = parts[f'plow_ang_{side}_rod']
            ra0 = p_ar0 - swiv
            bl = float((geo[f'plow_ang_{side}_barrel'] - p_ab)[:, 2].max())
            rl = float((geo[f'plow_ang_{side}_rod'] - p_ar0)[:, 2].max())
            for deg in (-24.0, 0.0, 24.0):
                a = radians(deg)
                ca, sa = cos(a), sin(a)
                ra_rot = np.array([ra0[0] * ca + ra0[2] * sa, ra0[1], -ra0[0] * sa + ra0[2] * ca])
                dist = float(np.linalg.norm((swiv + ra_rot) - p_ab))
                self.assertGreater(dist, bl, f'Angle {side} barrel bottoms at {deg} deg')
                self.assertGreater(dist, rl, f'Angle {side} rod bottoms at {deg} deg')
                self.assertGreater(bl + rl - dist, 0.02, f'Angle {side} separates at {deg} deg')

    def _load_plow_lua(self):
        lua = LuaRuntime(register_eval=False, register_builtins=False)
        state = lua.execute('''
        local s = {
            levers = {
                hood_open = 0, door_l_open = 0, door_r_open = 0, door_rear_open = 0,
                blade_lift = 0, blade_angle = 0, blade_tilt = 0,
                blade_float = 0, blade_center = 0,
            },
            joints = { blade_lift = 0, ["blade_head.angle"] = 0, ["blade_head.tilt"] = 0 },
            vals = { hood_pos = 0, door_l_pos = 0, door_r_pos = 0, door_rear_pos = 0 },
            asks = {},
            floats = {},
            float_calls = 0,
            released = {},
            cut_force = 0.0,
            grade = { engaged = false, locked = false, err = 0.0, cerr = 0.0, let_go_count = 0 },
        }
        machine = {
            lever = function(...) assert(select('#', ...) == 1, "lever takes 1 arg"); local n = ...; return s.levers[n] or 0 end,
            joint = function(...) assert(select('#', ...) == 1, "joint takes 1 arg"); local n = ...; return s.joints[n] or 0 end,
            cut_force = function(...) assert(select('#', ...) == 0, "cut_force takes 0 args"); return s.cut_force end,
            release = function(...) assert(select('#', ...) == 1, "release takes 1 arg"); local n = ...; s.released[n] = (s.released[n] or 0) + 1; s.levers[n] = 0 end,
            grade = function(...)
                assert(select('#', ...) == 1, "grade takes 1 arg")
                return {
                    engaged = function(...) assert(select('#', ...) == 1, "grade:engaged takes 0 args"); return s.grade.engaged end,
                    locked = function(...) assert(select('#', ...) == 1, "grade:locked takes 0 args"); return s.grade.locked end,
                    error = function(...) assert(select('#', ...) == 1, "grade:error takes 0 args"); return s.grade.err end,
                    cross_error = function(...) assert(select('#', ...) == 1, "grade:cross_error takes 0 args"); return s.grade.cerr end,
                    let_go = function(...) assert(select('#', ...) == 1, "grade:let_go takes 0 args"); s.grade.engaged = false; s.grade.let_go_count = s.grade.let_go_count + 1 end,
                }
            end,
            value = function(...)
                assert(select('#', ...) == 1, "value takes 1 arg")
                local n = ...
                return {
                    get = function(...) assert(select('#', ...) == 1, "value:get takes 0 args"); return s.vals[n] or 0 end,
                    set = function(...) assert(select('#', ...) == 2, "value:set takes 1 arg"); local _, v = ...; s.vals[n] = v end,
                }
            end,
            ram = function(...)
                assert(select('#', ...) == 1, "machine.ram takes 1 arg alone (dirttown.exe lua_gettop <= 1)")
                local n = ...
                s.asks[n] = 0
                s.floats[n] = false
                return {
                    ask = function(...)
                        local argc = select('#', ...)
                        assert(argc == 2 or argc == 3, "ram:ask takes 1 or 2 args")
                        local _, v = ...
                        s.asks[n] = v
                        s.floats[n] = false
                    end,
                    float = function(...)
                        assert(select('#', ...) == 1, "ram:float() takes no arguments in Dirt Town 0.2.0")
                        s.floats[n] = true
                        s.float_calls = s.float_calls + 1
                    end,
                }
            end,
        }
        return s
        ''')
        lua.execute((MOD / 'plow_step.luau').read_text('utf8'))
        return state, lua.globals().step

    def test_plow_step_float_autocenter_doors_and_fps_invariance(self):
        s, step = self._load_plow_lua()
        dt = 1 / 60

        # Float enabled in air -> gently lowers first; on ground -> exclusive no-arg ram:float()
        s.levers.blade_float = 1.0
        s.joints.blade_lift = 0.0
        s.cut_force = 0.0
        step(dt)
        self.assertFalse(s.floats.blade_lift_ram)
        self.assertAlmostEqual(s.asks.blade_lift_ram, -0.75, places=4)
        s.cut_force = 500.0
        step(dt)
        self.assertTrue(s.floats.blade_lift_ram)
        self.assertEqual(s.float_calls, 1)

        # Manual lift input releases float latch and drives lift ram
        s.levers.blade_lift = 1.0
        step(dt)
        self.assertFalse(s.floats.blade_lift_ram)
        self.assertEqual(s.released.blade_float, 1)
        self.assertGreater(s.asks.blade_lift_ram, 0.05)

        # Native grade_hold engaged + cross-slope lock drives both lift & tilt rams
        s.levers.blade_lift = 0.0
        s.grade.engaged = True
        s.grade.locked = True
        s.grade.err = 0.05
        s.grade.cerr = -0.04
        step(dt)
        self.assertAlmostEqual(s.asks.blade_lift_ram, 0.5, places=4)
        self.assertAlmostEqual(s.asks.blade_tilt_ram, -0.4, places=4)
        # Manual override releases grade_hold
        s.levers.blade_lift = 0.5
        step(dt)
        self.assertFalse(s.grade.engaged)
        self.assertGreaterEqual(s.grade.let_go_count, 1)

        # Auto-center smoothly drives non-zero angle & tilt back toward 0
        s.levers.blade_lift = 0.0
        s.levers.blade_center = 1.0
        s.joints['blade_head.angle'] = 18.0
        s.joints['blade_head.tilt'] = -6.0
        step(dt)
        self.assertLess(s.asks.blade_angle_ram, -0.9)
        self.assertGreater(s.asks.blade_tilt_ram, 0.9)

        # Near zero -> deadband stops jitter
        s.joints['blade_head.angle'] = 0.1
        s.joints['blade_head.tilt'] = -0.05
        step(dt)
        self.assertEqual(s.asks.blade_angle_ram, 0.0)
        self.assertEqual(s.asks.blade_tilt_ram, 0.0)

        # Co-op door handoff without snap-back
        s.vals.door_l_pos = 0.45
        s.levers.door_l_open = 1.0
        step(dt)
        self.assertAlmostEqual(s.vals.door_l_pos, 0.45 + 1.8 * dt, places=5)

        # Bad dt never yields NaN/inf
        for bad in (0.0, -1.0, float('nan'), float('inf'), float('-inf')):
            step(bad)
            for k in ('blade_lift_ram', 'blade_angle_ram', 'blade_tilt_ram'):
                self.assertTrue(isfinite(s.asks[k]))


class TestTrailerKinematicsAndScript(unittest.TestCase):
    def test_ramp_beam_sweep(self):
        """Certify clearance against the actual full-width DIGM beam, not the collision proxy."""
        from check_skid import triangles
        car = table('trailer.toml')
        hinge, = [j for j in car['joint'] if j['name'] == 'ramps']
        self.assertEqual(hinge['axis'], [1, 0, 0])
        pivot = np.array(hinge['at'])
        buf = (MOD / car['model']['file']).read_bytes()
        parts, _, _ = decode(buf, expected_slots={0, 6, 7, 10}, require_mirrors=False)
        np.testing.assert_allclose(parts['ramps'], pivot, atol=1e-6)
        body = np.concatenate(list(triangles(buf, parts, 'body')))
        beam = body[(np.ptp(body[:, :, 0], axis=1) > 2.0) &
                    (body[:, :, 1].max(1) < .76) & (body[:, :, 2].max(1) < -2.20)]
        self.assertGreaterEqual(len(beam), 8)
        np.testing.assert_allclose(beam[:, :, 1:].min((0, 1)), [.57, -2.35], atol=1e-6)
        np.testing.assert_allclose(beam[:, :, 1:].max((0, 1)), [.75, -2.21], atol=1e-6)
        # Project the convex beam along X. Each side triangle gives an outward
        # supporting plane. Ignoring the end caps only enlarges the obstacle.
        a, b, c = beam.transpose(1, 0, 2)
        normals = np.cross(b - a, c - a)[:, 1:]
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        profile = (beam - pivot)[:, :, 1:].reshape(-1, 2)
        limits = (profile @ normals.T).max(0)
        ramp = np.concatenate(list(triangles(buf, parts, 'ramps'))) - pivot
        self.assertTrue(ramp[:, :, 0].min() < -.8 and ramp[:, :, 0].max() > .8)
        # Points farther along the ramp than the beam's bounding radius cannot collide.
        radius = np.linalg.norm(profile, axis=1).max()
        yz = ramp[ramp[:, :, 1].min(1) < radius + .01, :, 1:]
        steps = int(np.ceil((hinge['max_deg'] - hinge['min_deg']) * 4))
        self.assertGreaterEqual(steps, 480)
        # Between samples, bound motion of each triangle by radius * half step.
        margin = np.linalg.norm(yz, axis=2).max(1) * radians(.125)
        worst = float('inf')
        for deg in np.linspace(hinge['max_deg'], hinge['min_deg'], steps + 1):
            ca, sa = cos(radians(deg)), sin(radians(deg))
            rotated = yz @ np.array([[ca, sa], [-sa, ca]])
            # Long stringers may clear a corner without clearing either adjacent
            # face plane. Also test the plane parallel to the moving tread.
            tread_gap = yz[:, :, 1].min(1) - (profile @ [-sa, ca]).max()
            gaps = np.maximum(((rotated @ normals.T).min(1) - limits).max(1), tread_gap) - margin
            worst = min(worst, float(gaps.min()))
            self.assertGreater(gaps.min(), .001, f'Ramp / light beam clearance at {deg} degrees')
        print(f'PASS ramp beam: {steps+1} poses, continuous clearance >= {worst*1000:.2f} mm')

    def test_ramp_cylinders_and_ground_contact(self):
        car = table('trailer.toml')
        buf = (MOD / 'trailer.mesh').read_bytes()
        parts, geo, _ = decode(buf, expected_slots={0, 6, 7, 10}, require_mirrors=False)
        hinge = np.asarray([j for j in car['joint'] if j['name'] == 'ramps'][0]['at'], dtype=float)

        for side in ('l', 'r'):
            p_b = parts[f'ramp_cyl_{side}_barrel']
            p_r0 = parts[f'ramp_cyl_{side}_rod']
            r0 = p_r0 - hinge
            bl = float((geo[f'ramp_cyl_{side}_barrel'] - p_b)[:, 2].max())
            rl = float((geo[f'ramp_cyl_{side}_rod'] - p_r0)[:, 2].max())
            for deg in (0.0, -60.0, -120.0):
                # axis = [+1, 0, 0]
                a = radians(deg)
                ca, sa = cos(a), sin(a)
                r_rot = np.array([r0[0], r0[1] * ca - r0[2] * sa, r0[1] * sa + r0[2] * ca])
                dist = float(np.linalg.norm((hinge + r_rot) - p_b))
                self.assertGreater(dist, bl, f'Ramp cyl {side} bottoms at {deg} deg')
                self.assertGreater(dist, rl, f'Ramp cyl {side} rod bottoms at {deg} deg')
                self.assertGreater(bl + rl - dist, 0.10, f'Ramp cyl {side} separates at {deg} deg')

        # At -120 deg lowered, ramp tip reaches below Y = 0 so yields=True presses cleanly on terrain
        ramp_pts = geo['ramps'] - hinge
        tip_y0 = float(ramp_pts[:, 1].max())
        a = radians(-120.0)
        tip_y_down = hinge[1] + tip_y0 * cos(a)
        self.assertLess(tip_y_down, 0.0)

    def test_trailer_step_auto_retract_and_manual_override(self):
        lua = LuaRuntime(register_eval=False, register_builtins=False)
        s = lua.execute('''
        local s = { coupled = false, leg = 0, jack_pos = 0.30, ask = 0 }
        machine = {
            coupled = function(...) assert(select('#', ...) == 0, "coupled takes 0 args"); return s.coupled end,
            lever = function(...) assert(select('#', ...) == 1, "lever takes 1 arg"); local n = ...; return n == 'leg' and s.leg or 0 end,
            joint = function(...) assert(select('#', ...) == 1, "joint takes 1 arg"); local n = ...; return n == 'jack' and s.jack_pos or 0 end,
            ram = function(...)
                assert(select('#', ...) == 1, "machine.ram takes 1 arg alone (dirttown.exe lua_gettop <= 1)")
                return {
                    ask = function(...)
                        local argc = select('#', ...)
                        assert(argc == 2 or argc == 3, "ram:ask takes 1 or 2 args")
                        local _, v = ...
                        s.ask = v
                    end,
                }
            end,
        }
        return s
        ''')
        lua.execute((MOD / 'trailer_step.luau').read_text('utf8'))
        step = lua.globals().step

        # Uncoupled: idle
        step(1 / 60)
        self.assertEqual(s.ask, 0.0)

        # Couple to G 350 d -> landing jack retracts automatically (-1.0)
        s.coupled = True
        step(1 / 60)
        self.assertEqual(s.ask, -1.0)

        # Manual crank input overrides auto-retract
        s.ask = 0.0
        s.leg = 1.0
        step(1 / 60)
        self.assertEqual(s.ask, 0.0)

        # Uncouple and re-couple re-arms auto-retract
        s.leg = 0.0
        s.coupled = False
        step(1 / 60)
        s.coupled = True
        step(1 / 60)
        self.assertEqual(s.ask, -1.0)


    def test_jack_telemetry_faults_and_end_stop(self):
        lua = LuaRuntime(register_eval=False, register_builtins=False)
        s = lua.execute('''
        local s = {coupled=true, leg=0, jack=0.3}
        machine = {
            ram=function(name)
                assert(name == 'jack_ram')
                return {ask=function(_, v) s.ask=v end}
            end,
            coupled=function() assert(not s.fault); return s.coupled end,
            lever=function(name) assert(name == 'leg'); return s.leg end,
            joint=function(name) assert(name == 'jack'); return s.jack end,
        }
        return s
        ''')
        lua.execute((MOD / 'trailer_step.luau').read_text('utf8'))

        def tick(expected):
            s.ask = None  # No request must leave the native hand lever in control.
            lua.globals().step(1 / 60)
            self.assertEqual(s.ask, expected)

        tick(-1)
        s.leg = -1
        tick(None)
        s.leg = 0
        s.fault = True
        tick(None)
        s.fault = False
        tick(None)  # A failed read is NOT a detach / reattach event.
        s.coupled = False
        tick(None)
        s.coupled = True
        tick(-1)
        for field in ('jack', 'leg'):
            original = s[field]
            for bad in (None, float('nan'), float('inf'), -float('inf')):
                s[field] = bad
                tick(None)
            s[field] = original
            tick(-1)
        s.jack = 0.002
        tick(0)
        s.jack = 0.1
        tick(None)


class TestExportedBindings(unittest.TestCase):
    def test_bad_axis_swapped_inputs_and_stale_parameters(self):
        spec = next(s for s in fleet.FLEET if s.plow)
        car = table('plow.toml')
        check_bindings(spec, car)
        rams = {r['name']: r for r in car['ram']}
        rams['blade_angle_ram']['joint'] = 'blade_head.tilt'
        with self.assertRaisesRegex(AssertionError, 'ram targets'):
            check_bindings(spec, car)
        rams['blade_angle_ram']['joint'] = 'blade_head.angle'
        rams['blade_tilt_ram']['ask'] = 'blade_lift.value'
        with self.assertRaisesRegex(AssertionError, 'native demands'):
            check_bindings(spec, car)
        rams['blade_tilt_ram']['ask'] = 'blade_tilt.value'
        car['wheels']['mass'] += 1
        with self.assertRaisesRegex(AssertionError, 'stale vehicle table'):
            check_bindings(spec, car)


class TestFleetWideDriveshafts(unittest.TestCase):
    def test_driveshafts_never_bottom_or_separate_across_suspension_travel(self):
        for spec in fleet.FLEET:
            if spec.pods or spec.trailer:
                continue
            buf = (MOD / (spec.file + '.mesh')).read_bytes()
            parts, geo, _ = decode(buf)
            rig = table(spec.rig)
            for ds in rig['driveshaft']:
                pa = parts[ds['tube']]
                pb = parts[ds['slip']]
                t_len = float((geo[ds['tube']] - pa)[:, 2].max())
                s_len = float((geo[ds['slip']] - pb)[:, 2].max())
                dist = float(np.linalg.norm(pb - pa))
                self.assertGreater(dist, t_len, f"{spec.file} {ds['tube']} longer than pin span")
                self.assertGreater(dist, s_len, f"{spec.file} {ds['slip']} longer than pin span")
                self.assertGreater(t_len + s_len - dist, 0.05, f"{spec.file} {ds['tube']} insufficient spline overlap")


if __name__ == '__main__':
    unittest.main()
