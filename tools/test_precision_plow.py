"""Offline precision plow checks: real step script, independent Lua 5.1 machine mock."""
import unittest
from importlib import import_module
from pathlib import Path

import fleet

LuaRuntime = import_module('lupa.lua51').LuaRuntime

SCRIPT = (Path(__file__).resolve().parents[1] / 'dq_g350d_45' / 'plow_step.luau').read_text('utf8')
MOCK = '''
local s = {input={}, pos={blade_lift=0, ['blade_head.angle']=0, ['blade_head.tilt']=0},
           force=0, engaged=false, locked=false, releases=0, drops=0}
local function sense(value)
    if value == 'fault' then error('sensor fault') end
    return value
end
local grade = {
    engaged=function() return s.engaged end,
    locked=function() return s.locked end,
    error=function() return sense(s.err) end,
    cross_error=function() return sense(s.cross) end,
    let_go=function()
        s.drops=s.drops+1
        if s.stuck then error('delayed release') end
        s.engaged=false
    end,
}
local function record(name, cmd, rate)
    s.calls[name]=(s.calls[name] or 0)+1
    s.out[name]=cmd
    s.rate[name]=rate
end
machine = {
    lever=function(n) return sense(s.input[n] or 0) end,
    joint=function(n) return sense(s.pos[n]) end,
    cut_force=function() return sense(s.force) end,
    release=function(n) s.input[n]=0; s.releases=s.releases+1 end,
    grade=function() return grade end,
    ram=function(n)
        return {ask=function(_, cmd, rate) record(n, cmd, rate) end,
                float=function() record(n, 'float') end}
    end,
}
function tick(dt)
    s.out, s.calls, s.rate = {}, {}, {}
    step(dt)
end
return s
'''


class PrecisionPlow(unittest.TestCase):
    def setUp(self):
        lua = LuaRuntime(register_eval=False, register_builtins=False)
        self.s = lua.execute(MOCK)
        lua.execute(SCRIPT)
        self.step = lua.globals().tick
        self.keys = self.s.input

    def tick(self, dt=1/60):
        self.step(dt)
        names = ('blade_lift_ram', 'blade_angle_ram', 'blade_tilt_ram')
        self.assertEqual(dict(self.s.calls), dict.fromkeys(names, 1))
        return tuple(self.s.out[n] for n in names)

    def test_controls_append_only(self):
        car = fleet.vehicle(next(s for s in fleet.FLEET if s.plow), [])
        controls = car['control']
        original = [
            'accelerator', 'steer', 'stop', 'handbrake', 'couple', 'range', 'outlet',
            'hood_open', 'door_l_open', 'door_r_open', 'door_rear_open',
            'blade_lift', 'blade_angle', 'blade_tilt', 'blade_float', 'blade_center',
        ]
        start = len(original)
        self.assertEqual([c['name'] for c in controls[:start]], original)
        self.assertEqual([(c['name'], c['kind'], c['key']) for c in controls[start:start+3]],
                         [('fine_work', 'hold', 'Y'), ('blade_left', 'hold', 'I'), ('blade_right', 'hold', 'K')])
        self.assertEqual(controls[start-1]['key'], 'U')
        for key in 'YIK':
            self.assertEqual(sum(key in c.get('key', '').split(' / ') for c in controls), 1)

    def test_manual_precision_clamps_existing_ramp_and_scales_analog(self):
        k = self.keys
        k.blade_lift, k.blade_angle, k.blade_tilt = 1, -1, 1
        self.assertEqual(self.tick(.25), (1, -1, 1))
        k.fine_work = 1
        self.assertEqual(self.tick(1/240), (.3, -.3, .3))
        k.blade_lift, k.blade_angle, k.blade_tilt = -.5, .5, -.5
        for cmd, expected in zip(self.tick(.25), (-.15, .15, -.15)):
            self.assertAlmostEqual(cmd, expected)
        k.fine_work = 0
        self.assertEqual(self.tick(.25), (-.5, .5, -.5))

    def test_targets_follow_nominal_rates_without_overshoot(self):
        for fps in (4, 15, 30, 60, 144, 240):
            for key, target in [('blade_left', 20), ('blade_right', -20), ('blade_center', 0)]:
                with self.subTest(fps=fps, key=key):
                    self.keys[key] = 1
                    angle = 24 if target < 0 else -24
                    tilt = 8
                    yaw = roll = None
                    for frame in range(3 * fps):
                        self.s.pos['blade_head.angle'] = angle
                        self.s.pos['blade_head.tilt'] = tilt
                        _, yaw, roll = self.tick(1/fps)
                        self.assertLessEqual(abs(yaw), 1)
                        self.assertGreaterEqual(yaw * (target-angle), 0)
                        self.assertLessEqual(abs(yaw)*24/fps, abs(target-angle)+1e-9)
                        angle += yaw*24/fps
                        tilt += roll*12/fps
                        if frame+1 == fps:
                            self.assertAlmostEqual(angle, 0, delta=2.3)
                    self.assertAlmostEqual(angle, target, delta=.3)
                    self.assertAlmostEqual(tilt, 0 if target == 0 else 8, delta=.2)
                    self.assertEqual((yaw, roll), (0, 0))
                    self.keys[key] = 0

    def test_release_reverse_conflict_and_manual_override(self):
        k = self.keys
        k.blade_left = k.fine_work = 1
        self.assertEqual(self.tick(), (0, 1, 0))
        k.blade_right = 1
        self.assertEqual(self.tick(), (0, 0, 0))
        k.blade_left = 0
        self.assertEqual(self.tick(), (0, -1, 0))
        k.blade_angle = .2
        self.assertAlmostEqual(self.tick()[1], .06)
        k.blade_angle = 0
        self.assertEqual(self.tick(), (0, -1, 0))
        k.blade_right = 0
        self.assertEqual(self.tick(1/240), (0, 0, 0))
        self.s.pos['blade_head.angle'], self.s.pos['blade_head.tilt'] = 14, -6
        k.blade_center = k.blade_left = 1
        self.assertEqual(self.tick(), (0, -1, 1))
        k.blade_center = k.blade_left = 0
        self.assertEqual(self.tick(1/240), (0, 0, 0))

    def test_float_grade_and_stuck_release(self):
        s, k = self.s, self.keys
        k.fine_work = k.blade_left = k.blade_float = 1
        s.engaged = s.locked = s.stuck = True
        s.err, s.cross = .08, -.06
        self.assertEqual(self.tick(), (-.75, 1, 0))
        s.force = 100
        self.assertEqual(self.tick(), ('float', 1, 0))
        k.blade_lift = .2
        self.assertEqual(self.tick(), (.06, 1, 0))
        self.assertEqual(s.releases, 1)
        k.blade_lift = 0
        self.assertEqual(self.tick(), (.8, 1, -.6))
        self.assertEqual(dict(s.rate), {'blade_lift_ram': 1, 'blade_tilt_ram': 1})
        k.blade_center = 1
        self.assertEqual(self.tick(), (.8, 0, -.6))
        k.blade_tilt = .2
        self.assertEqual(self.tick(), (0, 0, .06))
        self.assertEqual(s.drops, 4)

    def test_switch_faults_do_not_accelerate_or_choose_a_side(self):
        k = self.keys
        k.blade_lift = k.blade_angle = k.blade_tilt = k.fine_work = 1
        self.assertEqual(self.tick(.25), (.3, .3, .3))
        for fault in ('fault', 'broken', float('nan'), -5, 9):
            k.fine_work = fault
            self.assertEqual(self.tick(.25), (0, 0, 0))
        k.fine_work = k.blade_lift = k.blade_angle = k.blade_tilt = 0
        k.blade_left = k.blade_right = 1
        for key in ('blade_left', 'blade_right'):
            k[key] = 'fault'
            self.assertEqual(self.tick(), (0, 0, 0))
            k[key] = 1
        k.blade_left, k.blade_center = 0, 'fault'
        self.assertEqual(self.tick(), (0, 0, 0))
        k.blade_center = 1
        for pos in (24.000002, -24.000002):
            self.s.pos['blade_head.angle'] = pos
            self.assertEqual(self.tick()[1], -1 if pos > 0 else 1)

    def test_faults_do_not_drive_actuators(self):
        s, k = self.s, self.keys
        k.blade_left = k.blade_float = 1
        self.assertEqual(self.tick(), (-.75, 1, 0))
        for bad in (None, 'fault', 'bad', float('nan'), float('inf'), -float('inf'), -500):
            s.pos['blade_head.angle'] = s.pos.blade_lift = bad
            self.assertEqual(self.tick(), (0, 0, 0))
            s.pos.blade_lift = 0
            s.force = bad
            self.assertEqual(self.tick(), (0, 0, 0))
            s.force = 0
        s.pos['blade_head.angle'] = 0
        for dt in (0, -1, float('nan'), float('inf')):
            self.assertEqual(self.tick(dt), (0, 0, 0))
        k.blade_angle = 'fault'
        self.assertEqual(self.tick(), (0, 0, 0))
        k.blade_angle = k.blade_left = k.blade_float = 0
        s.engaged = s.locked = True
        s.err, s.cross = 'fault', float('nan')
        self.assertEqual(self.tick(), (0, 0, 0))


if __name__ == '__main__':
    unittest.main()
