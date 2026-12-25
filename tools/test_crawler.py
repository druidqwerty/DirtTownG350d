"""Offline mesh/kinematics tests. No game, asset writes, audio or network."""
from importlib import import_module
from math import cos, degrees, radians, sin
from pathlib import Path
import unittest

import numpy as np

import crawler as c
from geometry import Model, X, Y


CENTERS = {'fr': (-1.045, .503, 1.49), 'fl': (1.045, .503, 1.49),
           'rr': (-1.045, .503, -1.425), 'rl': (1.045, .503, -1.425)}
SOURCE = Path(__file__).resolve().parents[1] / 'dq_g350d_45' / 'engine_load.luau'


def built(centers=CENTERS):
    m = Model()
    c.add_pods(m, centers)
    return m


def points(m, name):
    return np.vstack([v[:, :3] for v, _ in m.draws[name, 10]]) + m.parts[name][1]


class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = built()

    def test_rig_and_winding(self):
        m = self.m
        self.assertLessEqual(len(m.parts)-1+20, 250)
        self.assertLessEqual(sum(len(i) for chunks in m.draws.values() for _, i in chunks), 110000)
        self.assertEqual(m.active, 'body')
        for side, center in CENTERS.items():
            pod = 'pod_'+side
            self.assertIsNone(m.parts[side][0])
            self.assertLess(np.ptp(points(m, side)[:, 1]), .15)
            axle = 'carrier_'+side[0]
            self.assertIsNone(m.parts[axle][0])
            np.testing.assert_allclose(m.parts[axle][1], [0, center[1], center[2]])
            self.assertEqual(m.parts[pod][0], axle)
            for part in (pod, side):
                np.testing.assert_allclose(m.parts[part][1], center)
        for (name, slot), chunks in m.draws.items():
            self.assertEqual(slot, 10)
            v = np.vstack([v[i, :6] for v,i in chunks])
            a, b, d = v[:,:,:3].transpose(1,0,2)
            self.assertTrue(np.isfinite(v).all(), name)
            np.testing.assert_allclose(np.linalg.norm(v[:,:,3:], axis=2), 1, atol=1e-5)
            self.assertTrue(((np.cross(b-a, d-a)*v[:,:,3:].mean(axis=1)).sum(axis=1)>0).all(), name)

    def test_repeatable(self):
        other = built(dict(reversed(list(CENTERS.items()))))
        self.assertEqual(list(self.m.parts), list(other.parts))
        self.assertEqual(list(self.m.draws), list(other.draws))
        for key, chunks in self.m.draws.items():
            self.assertEqual(len(chunks), len(other.draws[key]))
            for (v,i), (u,j) in zip(chunks, other.draws[key]):
                self.assertEqual(v.tobytes(), u.tobytes())
                self.assertEqual(i.tobytes(), j.tobytes())

    def test_pitch_and_clearance(self):
        runs = c._runs()
        self.assertEqual(sum(r[3] for r in runs), 37)
        for run, nxt in zip(runs, runs[1:]+runs[:1]):
            np.testing.assert_allclose(c._point(run, run[3]*c.PITCH), c._point(nxt, 0), atol=1e-12)
        for side, center in CENTERS.items():
            v = np.vstack([points(self.m, name) for name, _ in self.m.draws if name.startswith('pod_'+side)])
            np.testing.assert_allclose(np.ptp(v[:,0]), .415, atol=1e-6)
            self.assertGreaterEqual(np.min(abs(v[:,0])), .837)
            self.assertLessEqual(np.ptp(v[:,2]), 1.46)
            self.assertAlmostEqual(v[:,1].min(), 0, places=6)
            self.assertLessEqual(v[:,1].max(), .77)
            x,y,z = (v-[center[0],0,center[2]]).T
            for a in (-28, 0, 28) if side[0]=='f' else (0,):
                t = radians(a)
                self.assertGreater(np.min(abs(center[0]+x*cos(t)+z*sin(t))), .52)
                self.assertLess(np.max(abs(z*cos(t)-x*sin(t))[y>=.7]), .25)


MOCK = '''
local s = {running=true, held=false, calls=0, load=0, fwd=0, left=0, yaw=0, thr=0.8, brk=false}
local poses, parts = {}, {}
local function vec(x,y,z) return {x=x,y=y,z=z} end
vector = {create=vec, dot=function(a,b) return a.x*b.x + a.y*b.y + a.z*b.z end}
local frame = {
    forward=function() return vec(0,0,1) end, right=function() return vec(-1,0,0) end,
    up=function() return vec(0,1,0) end, spin=function() return vec(0,s.yaw,0) end,
    velocity=function() return vec(s.left,0,s.fwd) end
}
machine = {
    body=function(key) assert(key=='frame'); return frame end,
    part=function(key)
        assert(not parts[key]); parts[key]=true
        return {turn=function(self,a) poses[key]=a end, slide=function(self,v) poses[key]=v end}
    end,
    voice=function(key)
        assert(key=='six')
        return {load=function(self,a) assert(a>=0 and a<=1); s.calls=s.calls+1; s.load=a end}
    end,
    running=function() return s.running end, stream_held=function() return s.held end,
    drive_load=function() return .7 end, throttle=function() return s.thr end,
    braking=function() return s.brk end,
    rpm=function() return 2100 end, forward_speed=function() return s.fwd end,
    is_copy=function() return false end
}
return s, poses, parts
'''


class Animation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = built()
        cls.script = c.render_script(CENTERS, SOURCE.read_text(encoding='utf8'))

    def rig(self):
        lua = import_module('lupa.lua51').LuaRuntime(register_eval=False, register_builtins=False)
        state, poses, parts = lua.execute(MOCK)
        lua.execute(self.script)
        self.assertEqual(self.script.count('function render('), 1)
        self.assertIsNone(lua.globals().step)
        self.assertEqual(len(list(parts)), 50)
        for name in parts:
            self.assertIn(name, self.m.parts)
            if name+'_axis' in self.m.parts:
                p = self.m.parts[name][1]
                np.testing.assert_allclose(self.m.parts[name+'_axis'][1]-p, (.12*Y if len(name)==6 else .12*X))
        return state, poses, lua.globals().render

    def test_wrap_and_reverse(self):
        s, p, tick = self.rig()
        s.thr = 0.0
        s.fwd = c.PITCH * .75
        tick(.1)
        self.assertGreater(s.load, 0)
        for side in CENTERS:
            pod = 'pod_'+side
            self.assertAlmostEqual(p[pod+'_run3'].z, -.075*c.PITCH)
            for i,(_,_,r) in enumerate(c.WHEELS):
                self.assertAlmostEqual(p[pod+'_wheel'+str(i)], degrees(.075*c.PITCH/r))
        s.fwd = -s.fwd
        s.running = False
        tick(.2)
        self.assertEqual(s.load, 0)
        self.assertAlmostEqual(p.pod_fr_run3.z, -.925*c.PITCH)
        self.assertAlmostEqual(p.pod_rr_wheel1, 360-degrees(.075*c.PITCH/c.IDLER))
        s.held = True
        tick(.2)
        s.held = False
        for dt in (0, -1, float('nan')):
            tick(dt)
        self.assertEqual(s.calls, 6)
        self.assertAlmostEqual(p.pod_fr_run3.z, -.925*c.PITCH)

    def test_wheelspin_creep(self):
        s, p, tick = self.rig()
        # Stationary under throttle in mud/snow: tracks visually creep forward.
        s.fwd = 0.0
        s.thr = 0.85
        s.brk = False
        tick(.05)
        self.assertLess(p.pod_fr_run3.z, -0.04)
        self.assertGreater(p.pod_fr_wheel0, 10.0)
        # While braking, wheelspin stops cleanly.
        before = p.pod_fr_run3.z
        s.brk = True
        tick(.05)
        self.assertAlmostEqual(p.pod_fr_run3.z, before)

    def test_every_shoe_continuous_at_wrap(self):
        s, p, tick = self.rig()
        s.thr = 0.0
        runs = c._runs()
        # Compare every actual mesh vertex across the cyclic permutation, not
        # just mathematical pitch points. Includes straight-to-arc handoffs.
        s.fwd = c.PITCH*(1-1e-8)*10
        tick(.1)
        old, new = [], []
        for j, run in enumerate(runs):
            name = 'pod_fr_run'+str(j)
            v = points(self.m, name)
            old.extend(v.reshape(run[3], -1, 3))
            if run[2]:
                pivot = self.m.parts[name][1]
                a = radians(p[name]); ca, sa = cos(a), sin(a)
                v = (v-pivot) @ np.array([[1,0,0],[0,ca,sa],[0,-sa,ca]]) + pivot
            else:
                delta = p[name]
                v = v + [delta.x, delta.y, delta.z]
            new.extend(v.reshape(run[3], -1, 3))
        np.testing.assert_allclose(new, old[1:]+old[:1], atol=2e-7, rtol=0)

    def test_moving_envelope(self):
        # Sweep the actual engine poses for a full pitch. Rotation of the
        # idlers must not send a grouser through the ground at bottom dead centre.
        s, p, tick = self.rig()
        s.thr = 0.0
        s.fwd = c.PITCH
        segments = []
        for j, run in enumerate(c._runs()):
            name = 'pod_fl_run'+str(j)
            pivot = self.m.parts[name][1]
            segments.append((name, run[2], pivot, points(self.m, name)-pivot))
        for _ in range(64):
            tick(1/64)
            belt = []
            for name, radius, pivot, v in segments:
                if radius:
                    a = radians(p[name]); ca, sa = cos(a), sin(a)
                    belt.append(v @ np.array([[1,0,0],[0,ca,sa],[0,-sa,ca]]) + pivot)
                else:
                    d = p[name]
                    belt.append(v + pivot + [d.x, d.y, d.z])
            x,y,z = (np.vstack(belt)-[1.045,0,1.49]).T
            self.assertGreaterEqual(y.min(), -1e-6)
            self.assertLessEqual(y.max(), .77)
            self.assertLessEqual(np.ptp(z), 1.46)
            for t in (radians(28), radians(-28)):
                self.assertGreater(np.min(1.045+x*cos(t)+z*sin(t)), .52)
                self.assertLess(np.max(abs(z*cos(t)-x*sin(t))[y>=.7]), .25)

    def test_frame_rate_and_cornering(self):
        for fps in (15, 60, 240):
            s, p, tick = self.rig()
            s.fwd, s.yaw, s.left = 3.3, .21, .21*1.425
            for _ in range(fps):
                tick(1/fps)
            self.assertLess(0, p.pod_fr)
            self.assertGreater(p.pod_fl, p.pod_fr)
            self.assertIsNone(p.pod_rl)
            for side in ('rr','rl'):
                distance = s.fwd - s.yaw*CENTERS[side][0]
                self.assertAlmostEqual(p['pod_'+side+'_run3'].z, -(distance%c.PITCH))
                self.assertAlmostEqual(p['pod_'+side+'_wheel0'], degrees(distance/c.DRIVE)%360)
            self.assertEqual(s.calls, fps)
            s.left = 50
            tick(.25); tick(.25)
            self.assertAlmostEqual(p.pod_fr, 28)
            s.fwd = s.yaw = s.left = 0
            tick(.25)
            self.assertAlmostEqual(p.pod_fr, 28)

    def test_reject_ambiguous_mixer(self):
        for source in ('', 'function render(dt) end\nfunction render(dt) end'):
            with self.assertRaises(ValueError):
                c.render_script(CENTERS, source)


if __name__ == '__main__':
    unittest.main()
