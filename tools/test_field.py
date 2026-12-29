"""Execute the packed Luau against a strict shared driver / instrument harness."""
import unittest
from importlib import import_module

from check import MOD, table
from fleet import FLEET

LuaRuntime = import_module('lupa.lua51').LuaRuntime
PANELS = ('hood', 'door_l', 'door_r', 'door_rear')
LAMPS = ('hood', 'left', 'right', 'rear')
SEGMENTS = ('123456', '23', '12457', '12347', '2367', '13467', '134567', '123', '1234567', '123467')


def rig(script='doors_step.luau'):
    lua = LuaRuntime(register_eval=False, register_builtins=False)
    s = lua.execute('''
        local s = {values={hood_pos=0,door_l_pos=0,door_r_pos=0,door_rear_pos=0},
                   toggles={},releases={},poses={},speed=0,attached=false}
        machine = {
            pressed=function(...)
                assert(select('#',...)==1)
                return (...)=='close_panels' and s.close==true
            end,
            lever=function(...)
                assert(select('#',...)==1)
                if s.badLever==(...) then error('lever offline') end
                return s.toggles[(...)] or 0
            end,
            release=function(...)
                assert(select('#',...)==1)
                local key=...
                s.releases[key]=(s.releases[key] or 0)+1
                s.toggles[key]=0
            end,
            value=function(...)
                assert(select('#',...)==1)
                local key=...
                assert(s.values[key]~=nil)
                return {
                    get=function(...)
                        assert(select('#',...)==1)
                        if s.badGet==key then error('position offline') end
                        return s.values[key]
                    end,
                    set=function(...)
                        assert(select('#',...)==2)
                        if s.badSet==key then error('write fault') end
                        local _,v=...
                        assert(v>=0 and v<=1)
                        s.values[key]=v
                    end
                }
            end,
            part=function(...)
                assert(select('#',...)==1)
                local name=...
                return {turn=function(...)
                    assert(select('#',...)==2)
                    local _, angle=...
                    s.poses[name]=angle
                end}
            end,
            forward_speed=function(...) assert(select('#',...)==0); return s.speed end,
            towing=function(...) assert(select('#',...)==0); return s.attached end,
            running=function() return true end,
            rpm=function() return 1800 end,
        }
        return s
    ''')
    lua.execute((MOD / script).read_text('utf8'))
    lua.execute((MOD / 'cab.luau').read_text('utf8'))
    return s, lua.globals().step, lua.globals().cab


class FieldDisplayTest(unittest.TestCase):
    def test_all_digits_in_both_directions(self):
        s, _, cab = rig()
        for sign in (-1, 1):
            for speed in range(141):
                s.speed = sign * speed / 3.6
                cab(1/60, speed == 0)
                self.assertEqual(s.poses.cab_dial_reverse, 180 if speed and sign < 0 else 0)
                self.assertEqual(s.poses.cab_dial_hundred, 180 if speed >= 100 else 0)
                for place, divisor in [('tens', 10), ('ones', 1)]:
                    digits = '' if divisor == 10 and speed < 10 else SEGMENTS[(speed // divisor) % 10]
                    for segment in range(1, 8):
                        angle = s.poses[f'cab_dial_{place}{segment}']
                        self.assertEqual(angle, 180 if str(segment) in digits else 0, (speed, place, segment))
        # Synchronize the damped analogue needle as well before comparing.
        cab(0, True)
        previous = dict(s.poses)
        s.speed = 500
        cab(0, True)
        self.assertEqual(s.poses.cab_needle_speed, 270)
        self.assertEqual(dict(s.poses), previous)

    def test_crawl_hysteresis_resync_and_loss(self):
        s, _, cab = rig()
        for speed, fresh, reverse in [(-.49, True, 0), (-.52, False, 0), (-.61, False, 180),
                                      (-.49, False, 180), (-.49, True, 0), (3, False, 0)]:
            s.speed = speed / 3.6
            cab(1/60, fresh)
            self.assertEqual(s.poses.cab_dial_reverse, reverse)
        for invalid in (float('nan'), float('inf'), -float('inf'), 'bad', None):
            s.speed = invalid
            cab(.02, False)
            self.assertTrue(all(v == 0 for k, v in s.poses.items() if k.startswith('cab_dial_')))
        s.speed = -0.15  # fresh sample: -0.54 km/h rounds to 1
        cab(.02, False)
        self.assertEqual(s.poses.cab_dial_reverse, 180)

    def test_all_panel_lamps_and_tow_are_independent(self):
        s, _, cab = rig()
        for bits in range(32):
            s.attached = bool(bits & 16)
            for i, prefix in enumerate(PANELS):
                s['values'][prefix + '_pos'] = 0.25 if bits & (1 << i) else 0
            cab(.05, False)
            self.assertEqual(s.poses.cab_dial_tow, 180 if s.attached else 0)
            for i, suffix in enumerate(LAMPS):
                self.assertEqual(s.poses['cab_dial_ajar_' + suffix], 180 if bits & (1 << i) else 0)
        s.badGet = 'hood_pos'
        for fresh in (False, True):
            cab(.05, fresh)
            self.assertEqual(s.poses.cab_dial_ajar_hood, 180)
        s.badGet = None
        s['values'].hood_pos = 0
        cab(.05, False)
        self.assertEqual(s.poses.cab_dial_ajar_hood, 0)

    def test_home_on_every_exported_machine_and_next_manual_open(self):
        for spec in FLEET:
            unit = table(spec.file + '.toml')
            if spec.trailer:
                self.assertNotIn('close_panels', [row['name'] for row in unit['control']])
                continue
            with self.subTest(unit=spec.id):
                self.assertEqual(unit['scripts']['cab'], 'cab.luau')
                self.assertEqual(unit['control'][-1]['key'], 'Home')
                self.assertEqual(unit['control'][-1]['kind'], 'press')
                panel, = [p for p in unit['panel'] if 'close_panels' in p['controls']]
                self.assertEqual(panel['name'], 'panel_door_l')
                s, step, cab = rig(unit['scripts']['step'])
                for key in PANELS:
                    s.toggles[key + '_open'] = 1
                s.toggles.handbrake = 1
                s.toggles.blade_float = 1
                for _ in range(3):
                    step(.2)
                self.assertEqual(list(s['values'].values()), [1] * 4)
                s.close = True
                step(.1)
                s.close = False
                self.assertEqual(dict(s.releases), {key + '_open': 1 for key in PANELS})
                for position in s['values'].values():
                    self.assertAlmostEqual(position, .82)
                cab(.1, True)
                self.assertEqual(s.poses.cab_dial_ajar_rear, 180)
                for _ in range(5):
                    step(.1)
                cab(.1, False)
                self.assertEqual(list(s['values'].values()), [0] * 4)
                self.assertEqual(s.poses.cab_dial_ajar_rear, 0)
                s.toggles.door_l_open = 1
                step(.1)
                self.assertAlmostEqual(s['values'].door_l_pos, .18)

    def test_bad_door_sensor_or_write_only_skips_that_panel(self):
        for name in ('doors_step.luau', 'crane_step.luau', 'plow_step.luau'):
            s, step, _ = rig(name)
            for key in PANELS:
                s['values'][key + '_pos'] = .7
            s.badLever, s.badGet, s.badSet = 'hood_open', 'door_l_pos', 'door_r_pos'
            step(.1)
            self.assertEqual(s['values'].hood_pos, .7)
            self.assertEqual(s['values'].door_l_pos, .7)
            self.assertEqual(s['values'].door_r_pos, .7)
            self.assertAlmostEqual(s['values'].door_rear_pos, .52)
            s.badLever = s.badGet = s.badSet = None
            s['values'].door_l_pos = .4  # new owner provides an updated position
            step(.1)
            self.assertAlmostEqual(s['values'].door_l_pos, .22)


class TrailerAssistTest(unittest.TestCase):
    def setUp(self):
        lua = LuaRuntime(register_eval=False, register_builtins=False)
        self.s = lua.execute('''
            local s = {coupled=true, leg=0, distance=.45}
            machine = {
                ram=function(name)
                    assert(name=='jack_ram')
                    return {ask=function(_, v) s.request=v end}
                end,
                lever=function() return s.leg end,
                joint=function() return s.distance end,
                coupled=function() if s.lost then error('offline') end; return s.coupled end,
            }
            return s
        ''')
        lua.execute((MOD/'trailer_step.luau').read_text('utf8'))
        self.step = lua.globals().step

    def tick(self, dt=1/60) -> float | None:
        self.s.request = None
        self.step(dt)
        value = self.s['request']
        return None if value is None else float(value)

    def test_manual_override_on_same_tick_as_dropout(self):
        self.assertEqual(self.tick(), -1)
        self.s.lost, self.s.leg = True, 1
        self.assertIsNone(self.tick())
        self.s.lost, self.s.leg = False, 0
        self.assertIsNone(self.tick())
        self.s.coupled = False
        self.assertIsNone(self.tick())
        self.s.coupled = True
        self.assertEqual(self.tick(), -1)

    def test_manual_at_first_unknown_sample_requires_a_real_detach(self):
        self.s.lost, self.s.leg = True, -1
        self.assertIsNone(self.tick())
        self.s.lost, self.s.leg = False, 0
        self.assertIsNone(self.tick())
        self.s.coupled = False
        self.assertIsNone(self.tick())
        self.s.coupled = True
        self.assertEqual(self.tick(), -1)

    def test_invalid_hitch_or_travel_cannot_move_jack(self):
        for faulty in (None, 0, 1, -1, 'no', float('nan')):
            self.s.coupled = faulty
            self.assertIsNone(self.tick())
        self.s.coupled = True
        for faulty in (-1, 4, .452, float('nan')):
            self.s.distance = faulty
            self.assertIsNone(self.tick())
        self.s.distance = .02
        self.assertEqual(self.tick(), -.5)

    def test_soft_landing_through_native_stroke(self):
        rate = next(r['rate'] for r in table('trailer.toml')['ram'] if r['name'] == 'jack_ram')
        for fps in (15, 30, 60, 120, 240):
            self.s.coupled = False
            self.tick()
            self.s.coupled, self.s.distance = True, .45
            last = -1
            for _ in range(4 * fps):
                command = self.tick(1 / fps)
                if command is None:
                    self.fail('automatic retraction dropped out before the end stop')
                self.assertLessEqual(last, command)
                self.assertLessEqual(command, 0)
                if command == 0:
                    break
                last = command
                self.s.distance += rate * command / fps
            self.assertAlmostEqual(last, -.12)
            self.assertTrue(0 <= self.s.distance <= .002)
            self.assertIsNone(self.tick())


if __name__ == '__main__':
    unittest.main()
