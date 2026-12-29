"""Recovery crane regressions: in-memory fleet config and real controller via Lua 5.1."""
import unittest
from importlib import import_module

import fleet
import taillights
from test_crane import CRANE_LUA_MOCK, CRANE_STEP_PATH, tomllib

LuaRuntime = import_module('lupa.lua51').LuaRuntime

AXES = (('crane_slew', 'slew_ram', -1), ('crane_boom', 'boom_ram', 1),
        ('crane_tele', 'tele_ram', 1), ('crane_hook', 'hoist_ram', -1))
SUPPORTS = ('outrigger_l', 'outrigger_r', 'jack_l', 'jack_r')


def rig(before_load=''):
    lua = LuaRuntime(register_eval=False, register_builtins=False)
    s = lua.execute(CRANE_LUA_MOCK)
    lua.globals().s = s
    lua.execute(before_load)
    lua.execute(CRANE_STEP_PATH.read_text('utf8'))
    s.joints.crane_boom, s.joints.crane_tele, s.joints.crane_hoist = 35, 1, 2
    s.joints.outrigger_l = s.joints.outrigger_r = 0.85
    return lua, s, lua.globals().step


class PrecisionCraneTest(unittest.TestCase):
    def test_generated_controls_and_recovery_index(self):
        spec = next(item for item in fleet.FLEET if item.crane)
        vehicle = fleet.vehicle(spec, taillights.lamp_points())
        config = tomllib.loads(fleet.text_table(vehicle))
        controls = config['control']
        self.assertEqual([c['name'] for c in controls], [
            'accelerator', 'steer', 'stop', 'handbrake', 'couple', 'reel', 'range', 'outlet',
            'hood_open', 'door_l_open', 'door_r_open', 'door_rear_open', 'crane_legs', 'crane_slew',
            'crane_boom', 'crane_tele', 'crane_hook', 'crane_load', 'fine_work', 'close_panels',
        ])
        self.assertEqual((controls[-2]['kind'], controls[-2]['key']), ('hold', 'Y'))
        self.assertEqual(config['recovery'][4]['body'], 'crane_hook')

    def test_precision_proportional_both_directions_and_no_coasting(self):
        for level in (1, -1, 0.4, -0.4, 2, -2):
            _, s, step = rig()
            s.levers.fine_work = s.levers.crane_legs = 1
            step(0.2)
            for lever, ram, sign in AXES:
                self.assertEqual(s.asks[ram], 0)
                s.levers[lever] = level
            step(0.2)
            for lever, ram, sign in AXES:
                self.assertAlmostEqual(s.asks[ram], sign * 0.3 * max(-1, min(1, level)))
                s.levers[lever] = 0
            self.assertEqual((s.asks.jack_l_ram, s.asks.jack_r_ram), (1, 1))
            s.levers.fine_work = 0
            step(1 / 240)
            for _, ram, _ in AXES:
                self.assertEqual(s.asks[ram], 0)

    def test_switch_under_full_input_is_rate_limited(self):
        for fps in (15, 60, 240):
            _, s, step = rig()
            for lever, _, _ in AXES:
                s.levers[lever] = 1
            step(0.2)
            for fine, target in ((1, 0.3), (0, 1)):
                s.levers.fine_work = fine
                for _ in range(fps // 4):
                    prev = dict(s.asks.items())
                    step(1 / fps)
                    for _, ram, sign in AXES:
                        old = prev[ram] * sign
                        new = s.asks[ram] * sign
                        self.assertAlmostEqual(new, old + max(-1 / fps / .18, min(1 / fps / .18, target - old)))
                for _, ram, sign in AXES:
                    self.assertAlmostEqual(s.asks[ram], sign * target)

    def test_limits_and_missing_axis_sample(self):
        _, s, step = rig()
        s.levers.fine_work = 1
        for lever, _, _ in AXES:
            s.levers[lever] = 1
        s.joints.crane_slew, s.joints.crane_boom = -175, 70
        s.joints.crane_tele, s.joints.crane_hoist = 2.15, 0
        step(.2)
        for _, ram, _ in AXES:
            self.assertEqual(s.asks[ram], 0)
        s.joints.crane_boom = float('nan')
        step(.01)
        self.assertEqual(s.asks.boom_ram, 0)
        s.joints.crane_boom = 35
        step(.01)
        self.assertAlmostEqual(s.asks.boom_ram, .01 / .18)

    def test_bad_mode_dt_or_travel_cannot_drive_crane(self):
        _, s, step = rig('''
            local original=machine.lever
            machine.lever=function(n)
                if s.failed and n=='fine_work' then error('switch unavailable') end
                return original(n)
            end
        ''')
        s.levers.fine_work = s.levers.crane_legs = s.levers.crane_boom = 1
        step(.2)
        self.assertEqual(s.asks.boom_ram, .3)
        s.failed = True
        step(.2)
        self.assertEqual(s.asks.boom_ram, 0)
        self.assertEqual(s.asks.jack_l_ram, 1)
        s.failed = False
        for invalid in (-500, 500, float('inf')):
            s.joints.crane_boom = invalid
            step(.2)
            self.assertEqual(s.asks.boom_ram, 0)
        s.joints.crane_boom = -.000002
        for invalid in (0, -.1, float('nan'), float('inf')):
            step(.2)
            self.assertEqual(s.asks.boom_ram, .3)
            step(invalid)
            self.assertEqual(s.asks.boom_ram, 0)
            self.assertEqual(s.asks.jack_l_ram, 0)

    def test_failed_support_sample_cancels_previous_commands(self):
        for name in SUPPORTS:
            for direction in (-1, 1):
                lua, s, step = rig()
                s.levers.crane_legs = direction
                for fault in ('return nil', 'error("sensor")', 'return 0/0', 'return math.huge',
                              'return "bad"', 'return -1', 'return 2'):
                    with self.subTest(name=name, direction=direction, fault=fault):
                        lua.execute('machine.joint = function(n) return s.joints[n] end')
                        step(.02)
                        self.assertEqual(s.asks.jack_l_ram if direction > 0 else s.asks.outrigger_l_ram, direction)
                        lua.execute(f'machine.joint = function(n) if n == "{name}" then {fault} end return s.joints[n] end')
                        step(.02)
                        for joint in SUPPORTS:
                            self.assertEqual(s.asks[joint + '_ram'], 0)

    def test_pad_faults_stop_only_affected_jack_and_recover(self):
        for sensor, fault in [('contacts', 'return nil'), ('contacts', 'error("contacts")'),
                              ('contacts', 'return {42}'), ('contacts', 'return {{force=0/0, normal_y=1}}'),
                              ('contacts', 'return {{force=3000, normal={}}}'),
                              ('bears', 'error("bears")'), ('bears', 'return 0')]:
            with self.subTest(sensor=sensor, fault=fault):
                _, s, step = rig(f'''
                    local body = machine.body
                    machine.body = function(n)
                        local pad = body(n)
                        local read = pad.{sensor}
                        if n == 'jack_l' then pad.{sensor} = function(...)
                            if s.failed then {fault} end
                            return read(...)
                        end end
                        return pad
                    end
                ''')
                s.levers.crane_legs = 1
                for failed in (False, True, False):
                    s.failed = failed
                    step(.02)
                    self.assertEqual(s.asks.jack_l_ram, 0 if failed else 1)
                    self.assertEqual(s.asks.jack_r_ram, 1)

    def test_contacts_alone_and_float_rounding(self):
        lua, s, step = rig('local body=machine.body; machine.body=function(n) local p=body(n); p.bears=nil; return p end')
        s.joints.outrigger_l = 0.8500000238
        s.levers.crane_legs = 1
        s.contacts.jack_l = lua.eval('{{force=1500, normal_y=1}, {force=1200, normal={0,1,0}}}')
        step(.02)
        self.assertEqual((s.asks.jack_l_ram, s.asks.jack_r_ram), (0, 1))

    def test_unavailable_hook_never_uses_bumper_or_consumes_cooldown(self):
        for fault in ('error("hook")', 'return nil', 'return false', 'return 0/0', 'return math.huge'):
            lua, s, step = rig()
            s.bumper_pull_n = 60000
            lua.execute(f'''local pull = machine.chain_pull
                machine.chain_pull = function(i)
                    if i ~= 5 then s.aggregate = true; return pull(i) end
                    if s.failed then {fault} end
                    return pull(i)
                end''')
            s.failed = True
            step(.02)
            self.assertEqual(len(s.toasts), 0)
            s.pressed.crane_load = True
            step(.02)
            self.assertIn('unavailable', s.toasts[1])
            self.assertIsNone(s.aggregate)
            s.failed = s.pressed.crane_load = False
            s.chain_pull_n = 32000
            step(.02)
            self.assertIn('overload', s.toasts[2])


if __name__ == '__main__':
    unittest.main()
