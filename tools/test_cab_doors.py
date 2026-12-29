"""Offline lupa.lua51 tests for cab.luau, doors_step.luau and crane_step.luau.

No game, audio device, mesh writes or network required.
Run with: python -W error tools/test_cab_doors.py
"""
from importlib import import_module
from math import exp, isclose, isfinite
from pathlib import Path
import unittest

LuaRuntime = import_module('lupa.lua51').LuaRuntime

MOD_DIR = Path(__file__).resolve().parents[1] / 'dq_g350d_45'
CAB_SCRIPT = MOD_DIR / 'cab.luau'
DOORS_SCRIPT = MOD_DIR / 'doors_step.luau'
CRANE_SCRIPT = MOD_DIR / 'crane_step.luau'


def build_cab_rig(missing_parts=(), with_hands=True):
    lua = LuaRuntime(register_eval=False, register_builtins=False)
    runner = lua.execute('''
        return function(missing, with_hands, code)
            local state = {
                running=true, rpm=680, speed=0,
                accel=0, brake=0, throttle=0, braking=false,
                has_hands=with_hands
            }
            local poses = {}
            local hands_obj = {
                lever=function(...)
                    assert(select('#', ...) == 2, 'hands:lever takes 1 arg')
                    local _, name = ...
                    assert(name == 'accelerator', 'unexpected lever: ' .. tostring(name))
                    return state.accel
                end,
                brake=function(...)
                    assert(select('#', ...) == 1, 'hands:brake takes 0 args')
                    return state.brake
                end
            }
            local api = {
                part=function(...)
                    assert(select('#', ...) == 1, 'part takes 1 arg')
                    local name = ...
                    if missing[name] then
                        error('names no part: ' .. tostring(name))
                    end
                    return {
                        turn=function(...)
                            assert(select('#', ...) == 2, 'part:turn takes 1 arg')
                            local _, deg = ...
                            assert(deg == deg and deg ~= math.huge and deg ~= -math.huge, 'non-finite turn')
                            poses[name] = deg
                        end
                    }
                end,
                hands=function(...)
                    assert(select('#', ...) == 0, 'hands takes 0 args')
                    if state.has_hands then return hands_obj end
                    return nil
                end,
                forward_speed=function(...) assert(select('#', ...) == 0); return state.speed end,
                running=function(...) assert(select('#', ...) == 0); return state.running end,
                rpm=function(...) assert(select('#', ...) == 0); return state.rpm end,
                throttle=function(...) assert(select('#', ...) == 0); return state.throttle end,
                braking=function(...) assert(select('#', ...) == 0); return state.braking end
            }
            local env = {machine=api, math=math, pcall=pcall, type=type, tostring=tostring}
            setfenv(assert(loadstring(code)), env)()
            return function(dt, fresh, values)
                for k, v in pairs(values) do state[k] = v end
                env.cab(dt, fresh)
                return poses
            end
        end
    ''')
    missing_tbl = lua.table_from({p: True for p in missing_parts})
    step = runner(missing_tbl, with_hands, CAB_SCRIPT.read_text(encoding='utf8'))

    def run(dt, fresh=False, **vals):
        poses = dict(step(dt, fresh, lua.table_from(vals)))
        for k, v in poses.items():
            assert isfinite(v), (k, v)
        return poses

    return run


def build_doors_rig(initial_values=None):
    lua = LuaRuntime(register_eval=False, register_builtins=False)
    runner = lua.execute('''
        return function(init_vals, code)
            local levers = {hood_open=0, door_l_open=0, door_r_open=0, door_rear_open=0}
            local values = {
                hood_pos=init_vals.hood_pos or 0,
                door_l_pos=init_vals.door_l_pos or 0,
                door_r_pos=init_vals.door_r_pos or 0,
                door_rear_pos=init_vals.door_rear_pos or 0
            }
            local writes = {}
            local api = {
                lever=function(...)
                    assert(select('#', ...) == 1, 'lever takes 1 arg')
                    local name = ...
                    assert(levers[name] ~= nil, 'unknown control: ' .. tostring(name))
                    return levers[name]
                end,
                value=function(...)
                    assert(select('#', ...) == 1, 'value takes 1 arg')
                    local name = ...
                    assert(values[name] ~= nil, 'unknown value: ' .. tostring(name))
                    return {
                        get=function(...) assert(select('#', ...) == 1); return values[name] end,
                        set=function(...)
                            assert(select('#', ...) == 2)
                            local _, v = ...
                            assert(v == v and v ~= math.huge and v ~= -math.huge, 'non-finite value')
                            assert(v >= 0 and v <= 1, 'out-of-range value: ' .. tostring(v))
                            values[name] = v
                            writes[name] = (writes[name] or 0) + 1
                        end
                    }
                end
            }
            local env = {machine=api, math=math, pcall=pcall, type=type, tostring=tostring}
            setfenv(assert(loadstring(code)), env)()
            return function(dt, updates, ext_vals)
                if ext_vals then
                    for k, v in pairs(ext_vals) do values[k] = v end
                end
                for k, v in pairs(updates) do levers[k] = v end
                writes = {}
                env.step(dt)
                return values, writes
            end
        end
    ''')
    step = runner(lua.table_from(initial_values or {}), DOORS_SCRIPT.read_text(encoding='utf8'))

    def run(dt, ext_values=None, **levers):
        vals, writes = step(dt, lua.table_from(levers), lua.table_from(ext_values) if ext_values else None)
        vals_d = dict(vals)
        for k, v in vals_d.items():
            assert isfinite(v) and 0.0 <= v <= 1.0, (k, v)
        return vals_d, dict(writes)

    return run


def build_crane_rig(with_vector=True, with_bears=True):
    lua = LuaRuntime(register_eval=False, register_builtins=False)
    runner = lua.execute('''
        return function(with_vector, with_bears, code)
            local levers = {
                hood_open=0, door_l_open=0, door_r_open=0, door_rear_open=0,
                crane_legs=0, crane_slew=0, crane_boom=0, crane_tele=0, crane_hook=0, fine_work=0
            }
            local pressed = {crane_load=false, close_panels=false}
            local values = {hood_pos=0, door_l_pos=0, door_r_pos=0, door_rear_pos=0}
            local joints = {
                outrigger_l=0, outrigger_r=0, jack_l=0, jack_r=0,
                crane_slew=0, crane_boom=0, crane_tele=0, crane_hoist=0
            }
            local ram_ask = {}
            local ram_float = {}
            local body_state = {
                jack_l={bears=false, contacts={}},
                jack_r={bears=false, contacts={}},
                frame={bears=false, contacts={}}
            }
            local state = {pull=0, bumper_pull=0}
            local toasts = {}

            local api = {
                lever=function(name)
                    assert(levers[name] ~= nil, 'unknown lever: ' .. tostring(name))
                    return levers[name]
                end,
                pressed=function(name)
                    assert(pressed[name] ~= nil, 'unknown press: ' .. tostring(name))
                    return pressed[name]
                end,
                value=function(name)
                    assert(values[name] ~= nil, 'unknown value: ' .. tostring(name))
                    return {
                        get=function(self) return values[name] end,
                        set=function(self, v)
                            assert(v == v and v >= 0 and v <= 1)
                            values[name] = v
                        end
                    }
                end,
                joint=function(name)
                    assert(joints[name] ~= nil, 'unknown joint: ' .. tostring(name))
                    return joints[name]
                end,
                ram=function(...)
                    assert(select('#', ...) == 1, 'machine.ram takes 1 arg alone')
                    local name = ...
                    ram_ask[name] = 0
                    ram_float[name] = false
                    return {
                        ask=function(...)
                            local argc = select('#', ...)
                            assert(argc == 2 or argc == 3, 'ram:ask takes 1 or 2 args')
                            local _, v = ...
                            assert(v == v and v >= -1 and v <= 1, 'bad ram ask: ' .. tostring(v))
                            ram_ask[name] = v
                        end,
                        float=function(...)
                            assert(select('#', ...) == 1, 'ram:float() takes no arguments')
                            ram_float[name] = true
                        end
                    }
                end,
                body=function(name)
                    assert(body_state[name] ~= nil, 'unknown body: ' .. tostring(name))
                    local b = {
                        contacts=function(self)
                            return body_state[name].contacts
                        end
                    }
                    if with_bears then
                        b.bears = function(self, pos, hx, hz)
                            if with_vector then
                                assert(pos ~= nil and type(hx) == 'number' and type(hz) == 'number')
                            end
                            return body_state[name].bears
                        end
                    end
                    return b
                end,
                chain_pull=function(idx)
                    if idx == 5 then return state.pull end
                    if idx == nil then return math.max(state.pull, state.bumper_pull) end
                    return state.bumper_pull
                end,
                toast=function(msg)
                    assert(type(msg) == 'string' and #msg > 0)
                    assert(not string.find(msg, '[%c]'), 'control char in toast')
                    toasts[#toasts + 1] = msg
                end
            }

            local env = {
                machine=api, math=math, string=string,
                pcall=pcall, type=type, tostring=tostring
            }
            if with_vector then
                env.vector = {create=function(x, y, z) return {x=x, y=y, z=z} end}
            end
            setfenv(assert(loadstring(code)), env)()

            return function(dt, opts)
                if opts.levers then for k, v in pairs(opts.levers) do levers[k] = v end end
                if opts.pressed then for k, v in pairs(opts.pressed) do pressed[k] = v end end
                if opts.joints then for k, v in pairs(opts.joints) do joints[k] = v end end
                if opts.pull ~= nil then state.pull = opts.pull end
                if opts.bumper_pull ~= nil then state.bumper_pull = opts.bumper_pull end
                if opts.bears then
                    for k, v in pairs(opts.bears) do body_state[k].bears = v end
                end
                if opts.contacts then
                    for k, v in pairs(opts.contacts) do body_state[k].contacts = v end
                end
                ram_float.hang_x_ram = false
                ram_float.hang_z_ram = false
                local before_toasts = #toasts
                env.step(dt)
                local new_toasts = {}
                for i = before_toasts + 1, #toasts do
                    new_toasts[#new_toasts + 1] = toasts[i]
                end
                return values, ram_ask, ram_float, new_toasts
            end
        end
    ''')
    step = runner(with_vector, with_bears, CRANE_SCRIPT.read_text(encoding='utf8'))

    def run(dt, **opts):
        lua_opts = {}
        for k, v in opts.items():
            if k == 'contacts':
                c_tbl = {}
                for body_name, hits in v.items():
                    c_tbl[body_name] = lua.table_from([
                        lua.table_from({
                            'force': h['force'],
                            'normal': lua.table_from(h['normal']),
                        }) for h in hits
                    ])
                lua_opts[k] = lua.table_from(c_tbl)
            elif isinstance(v, dict):
                lua_opts[k] = lua.table_from(v)
            else:
                lua_opts[k] = v
        vals, asks, floats, toasts = step(dt, lua.table_from(lua_opts))
        return dict(vals), dict(asks), dict(floats), list(toasts.values())

    return run


class TestCabController(unittest.TestCase):
    def test_fps_invariance_and_scales(self):
        for fps in (15, 30, 60, 120, 240):
            tick = build_cab_rig()
            dt = 1.0 / fps
            # 1 second of steady throttle, brake, 70 km/h (19.444... m/s), 2250 rpm
            speed_ms = 70.0 / 3.6
            p = {}
            for _ in range(fps):
                p = tick(dt, fresh=False, accel=0.8, brake=0.5, speed=speed_ms, rpm=2250.0, running=True)
            k_p = 1.0 - exp(-1.0 / 0.08)
            k_g = 1.0 - exp(-1.0 / 0.12)
            self.assertAlmostEqual(p['cab_pedal_throttle'], 0.8 * 18.0 * k_p, places=5)
            self.assertAlmostEqual(p['cab_pedal_brake'], 0.5 * 18.0 * k_p, places=5)
            self.assertAlmostEqual(p['cab_needle_speed'], 0.5 * 270.0 * k_g, places=5)
            self.assertAlmostEqual(p['cab_needle_rev'], 0.5 * 270.0 * k_g, places=5)

    def test_fresh_instant_sync_and_reverse(self):
        tick = build_cab_rig()
        # Entering cab with fresh=True snaps instantly to target (including reverse sign abs).
        p = tick(1 / 60, fresh=True, accel=-0.75, brake=1.0, speed=-140.0 / 3.6, rpm=4500.0, running=True)
        self.assertAlmostEqual(p['cab_pedal_throttle'], 0.75 * 18.0, places=9)
        self.assertAlmostEqual(p['cab_pedal_brake'], 18.0, places=9)
        self.assertAlmostEqual(p['cab_needle_speed'], 270.0, places=9)
        self.assertAlmostEqual(p['cab_needle_rev'], 270.0, places=9)

        # Engine off drives tachometer smoothly to 0 even if raw rpm is non-zero.
        p_off = tick(1 / 60, fresh=True, accel=0.0, brake=0.0, speed=0.0, rpm=3000.0, running=False)
        self.assertAlmostEqual(p_off['cab_needle_rev'], 0.0, places=9)

    def test_missing_parts_no_hands_and_bad_inputs(self):
        tick = build_cab_rig(missing_parts=('cab_needle_rev', 'cab_pedal_brake'), with_hands=False)
        p = tick(1 / 60, fresh=True, throttle=-0.5, braking=True, speed=70.0 / 3.6, rpm=2250.0, running=True)
        self.assertIn('cab_pedal_throttle', p)
        self.assertIn('cab_needle_speed', p)
        self.assertNotIn('cab_needle_rev', p)
        self.assertNotIn('cab_pedal_brake', p)
        self.assertAlmostEqual(p['cab_pedal_throttle'], 9.0, places=6)
        self.assertAlmostEqual(p['cab_needle_speed'], 135.0, places=6)

        # Bad dt and NaN/inf inputs never corrupt state or raise.
        full = build_cab_rig()
        prev = full(1 / 60, fresh=True, accel=0.5, brake=0.5, speed=20.0, rpm=2000.0, running=True)
        for bad_dt in (0.0, -0.5, float('nan'), float('inf'), float('-inf')):
            cur = full(bad_dt, fresh=False, accel=0.0, brake=0.0, speed=0.0, rpm=0.0, running=True)
            self.assertEqual(cur, prev)
        for bad_val in (float('nan'), float('inf'), float('-inf'), -999.0, 99999.0):
            cur = full(1 / 60, fresh=False, accel=bad_val, brake=bad_val, speed=bad_val, rpm=bad_val, running=True)
            self.assertTrue(0.0 <= cur['cab_pedal_throttle'] <= 18.0)
            self.assertTrue(0.0 <= cur['cab_pedal_brake'] <= 18.0)
            self.assertTrue(0.0 <= cur['cab_needle_speed'] <= 270.0)
            self.assertTrue(0.0 <= cur['cab_needle_rev'] <= 270.0)


class TestDoorsStepController(unittest.TestCase):
    def test_fps_invariance_open_and_close(self):
        for fps in (15, 30, 60, 120, 240):
            tick = build_doors_rig()
            dt = 1.0 / fps
            # Run for 0.25 s opening hood and right door; rate is 1.8 / s -> 0.45.
            steps = round(0.25 * fps)
            actual_t = steps * dt
            vals, writes = {}, {}
            for _ in range(steps):
                vals, writes = tick(dt, hood_open=1.0, door_r_open=1.0, door_l_open=0.0, door_rear_open=0.0)
            self.assertEqual(set(writes), {'hood_pos', 'door_l_pos', 'door_r_pos', 'door_rear_pos'})
            self.assertAlmostEqual(vals['hood_pos'], 1.8 * actual_t, places=5)
            self.assertAlmostEqual(vals['door_r_pos'], 1.8 * actual_t, places=5)
            self.assertEqual(vals['door_l_pos'], 0.0)
            self.assertEqual(vals['door_rear_pos'], 0.0)

            # Finish opening to exact 1.0, then close back to exact 0.0.
            for _ in range(fps):
                vals, _ = tick(dt, hood_open=1.0, door_l_open=1.0, door_r_open=1.0, door_rear_open=1.0)
            for key in ('hood_pos', 'door_l_pos', 'door_r_pos', 'door_rear_pos'):
                self.assertAlmostEqual(vals[key], 1.0, places=9)
            for _ in range(fps):
                vals, _ = tick(dt, hood_open=0.0, door_l_open=0.0, door_r_open=0.0, door_rear_open=0.0)
            for key in ('hood_pos', 'door_l_pos', 'door_r_pos', 'door_rear_pos'):
                self.assertAlmostEqual(vals[key], 0.0, places=9)

    def test_saved_state_and_bad_inputs(self):
        # Restoring an open hood from save does not snap back to 0.
        tick = build_doors_rig(initial_values={'hood_pos': 1.0, 'door_rear_pos': 0.5})
        vals, _ = tick(1 / 60, hood_open=1.0, door_rear_open=1.0)
        self.assertAlmostEqual(vals['hood_pos'], 1.0, places=9)
        self.assertAlmostEqual(vals['door_rear_pos'], 0.5 + 1.8 / 60.0, places=6)

        # Co-op ownership handoff: external mutation of replicated [[value]] mid-session must not snap back.
        v_handoff, _ = tick(1 / 60, ext_values={'door_l_pos': 0.60}, door_l_open=0.0)
        self.assertAlmostEqual(v_handoff['door_l_pos'], 0.60 - 1.8 / 60.0, places=6)

        for bad in (0.0, -1.0, float('nan'), float('inf'), float('-inf')):
            v2, _ = tick(bad, hood_open=bad, door_l_open=bad)
            self.assertTrue(0.0 <= v2['hood_pos'] <= 1.0)
            self.assertTrue(0.0 <= v2['door_l_pos'] <= 1.0)


class TestCraneStepController(unittest.TestCase):
    def test_outrigger_sequence_extend_and_retract(self):
        for with_vec in (True, False):
            tick = build_crane_rig(with_vector=with_vec, with_bears=True)
            # Extend beams first; jacks must stay at 0 until both beams > 0.82 m.
            _, asks, floats, _ = tick(
                1 / 60,
                levers={'crane_legs': 1.0},
                joints={'outrigger_l': 0.40, 'outrigger_r': 0.84, 'jack_l': 0.0, 'jack_r': 0.0},
            )
            self.assertTrue(floats['hang_x_ram'] and floats['hang_z_ram'])
            self.assertGreater(asks['outrigger_l_ram'], 0.9)
            self.assertLess(asks['outrigger_r_ram'], 0.5)  # soft braking near 0.85 m
            self.assertEqual(asks['jack_l_ram'], 0.0)
            self.assertEqual(asks['jack_r_ram'], 0.0)

            # Once both beams > 0.82 m, jacks descend; bears() triggers +0.035 m preload stroke then stops.
            _, asks, _, _ = tick(
                1 / 60,
                levers={'crane_legs': 1.0},
                joints={'outrigger_l': 0.85, 'outrigger_r': 0.85, 'jack_l': 0.30, 'jack_r': 0.30},
                bears={'jack_l': True, 'jack_r': False},
            )
            self.assertEqual(asks['outrigger_l_ram'], 0.0)
            self.assertEqual(asks['outrigger_r_ram'], 0.0)
            self.assertGreater(asks['jack_l_ram'], 0.0)
            self.assertLessEqual(asks['jack_l_ram'], 0.51)
            self.assertGreater(asks['jack_r_ram'], 0.5)

            _, asks, _, _ = tick(
                1 / 60,
                levers={'crane_legs': 1.0},
                joints={'outrigger_l': 0.85, 'outrigger_r': 0.85, 'jack_l': 0.335, 'jack_r': 0.30},
                bears={'jack_l': True, 'jack_r': False},
            )
            self.assertEqual(asks['jack_l_ram'], 0.0)
            self.assertGreater(asks['jack_r_ram'], 0.5)

            # Reset preload targets by briefly retracting before testing contacts() path.
            tick(1 / 60, levers={'crane_legs': -1.0}, joints={'outrigger_l': 0.85, 'outrigger_r': 0.85, 'jack_l': 0.30, 'jack_r': 0.30})

            # Right jack stops individually when vertical contact force > 2500 N.
            _, asks, _, _ = tick(
                1 / 60,
                levers={'crane_legs': 1.0},
                joints={'outrigger_l': 0.85, 'outrigger_r': 0.85, 'jack_l': 0.30, 'jack_r': 0.40},
                bears={'jack_l': False, 'jack_r': False},
                contacts={
                    'jack_l': [{'force': 3000.0, 'normal': {'x': 1.0, 'y': 0.5, 'z': 0.0}}],  # 1500 N vertical -> keeps going
                    'jack_r': [{'force': 2800.0, 'normal': {'x': 0.0, 'y': 0.95, 'z': 0.0}}],  # 2660 N vertical -> stops!
                },
            )
            self.assertGreater(asks['jack_l_ram'], 0.5)
            self.assertEqual(asks['jack_r_ram'], 0.0)

            # Retract: jacks must rise to <= 0.02 m before beams retract.
            _, asks, _, _ = tick(
                1 / 60,
                levers={'crane_legs': -1.0},
                joints={'outrigger_l': 0.85, 'outrigger_r': 0.85, 'jack_l': 0.25, 'jack_r': 0.01},
            )
            self.assertLess(asks['jack_l_ram'], -0.5)
            self.assertEqual(asks['outrigger_l_ram'], 0.0)
            self.assertEqual(asks['outrigger_r_ram'], 0.0)

            _, asks, _, _ = tick(
                1 / 60,
                levers={'crane_legs': -1.0},
                joints={'outrigger_l': 0.85, 'outrigger_r': 0.85, 'jack_l': 0.01, 'jack_r': 0.01},
            )
            self.assertLess(asks['outrigger_l_ram'], -0.5)
            self.assertLess(asks['outrigger_r_ram'], -0.5)

    def test_crane_ease_doors_and_telemetry(self):
        tick = build_crane_rig(with_vector=True, with_bears=False)
        # First frame of full boom/slew input must ease smoothly (~0.18 s ramp), not jump to 1.
        vals, asks1, floats1, toasts1 = tick(
            1 / 60,
            levers={'hood_open': 1.0, 'door_rear_open': 1.0, 'crane_slew': 1.0, 'crane_boom': 1.0, 'crane_tele': 1.0, 'crane_hook': -1.0},
            pull=15000.0,
        )
        self.assertTrue(floats1['hang_x_ram'] and floats1['hang_z_ram'])
        self.assertAlmostEqual(vals['hood_pos'], 1.8 / 60.0, places=6)
        self.assertAlmostEqual(vals['door_rear_pos'], 1.8 / 60.0, places=6)
        self.assertLess(-0.15, asks1['slew_ram'])
        self.assertLess(asks1['slew_ram'], -0.05)
        self.assertAlmostEqual(asks1['hoist_ram'], asks1['boom_ram'], places=6)
        self.assertEqual(toasts1, [])  # 15 kN (~1529 kg) is below 2800 kg overload

        # After 0.25 s eased axes reach full command (slew Left -> -1, hook lower -1 -> hoist +1).
        asks_full = asks1
        for _ in range(15):
            _, asks_full, _, _ = tick(1 / 60, levers={'crane_slew': 1.0, 'crane_boom': 1.0, 'crane_tele': 1.0, 'crane_hook': -1.0}, pull=15000.0, bumper_pull=60000.0)
        self.assertAlmostEqual(asks_full['slew_ram'], -1.0, places=6)
        self.assertAlmostEqual(asks_full['boom_ram'], 1.0, places=6)
        self.assertAlmostEqual(asks_full['hoist_ram'], 1.0, places=6)

        # Pressing crane_load reads recovery index #5 (15 kN), ignoring 60 kN bumper tow.
        _, _, _, load_toasts = tick(1 / 60, pressed={'crane_load': True}, pull=15000.0, bumper_pull=60000.0)
        self.assertEqual(len(load_toasts), 1)
        expected_kg = 15000.0 / 9.81
        self.assertEqual(load_toasts[0], f'Crane hook load: {expected_kg / 1000.0:.2f} t ({expected_kg:.0f} kg)')

        # Overload (> 2800 kg, e.g. 32 kN = 3262 kg) emits toast at most once every 4 seconds.
        _, _, _, ov1 = tick(1 / 60, pressed={'crane_load': False}, pull=32000.0)
        self.assertEqual(len(ov1), 1)
        self.assertIn('overload', ov1[0].lower())
        spam = []
        for _ in range(230):  # ~3.83 s < 4.0 s
            _, _, _, t_new = tick(1 / 60, pressed={'crane_load': False}, pull=32000.0)
            spam.extend(t_new)
        self.assertEqual(spam, [])
        # Cross 4.0 s cooldown -> second warning fires.
        later = []
        for _ in range(20):
            _, _, _, t_new = tick(1 / 60, pressed={'crane_load': False}, pull=32000.0)
            later.extend(t_new)
        self.assertEqual(len(later), 1)

        # Bad dt and NaN pull never crash or emit non-finite values.
        for bad in (0.0, -1.0, float('nan'), float('inf'), float('-inf')):
            vals_b, asks_b, _, _ = tick(
                bad,
                levers={'crane_legs': bad, 'crane_slew': bad, 'crane_boom': bad},
                joints={'outrigger_l': bad, 'jack_l': bad, 'crane_boom': bad},
                pull=bad,
            )
            for v in vals_b.values():
                self.assertTrue(isfinite(v) and 0.0 <= v <= 1.0)
            for v in asks_b.values():
                self.assertTrue(isfinite(v) and -1.0 <= v <= 1.0)


if __name__ == '__main__':
    unittest.main()
