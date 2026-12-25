"""Bolt-on triangular track drives, in final DIGM metres (+X left, +Y up, +Z forward).

Rig carrier_f/r as rigid axles and fr/fl/rr/rl as road wheels. Each carrier
owns two pod_* knuckles. The tyre-sized *physics* wheels spin only short hub
stubs; the knuckles inherit suspension travel but never that wheel spin.
"""
from math import cos, sin, pi, degrees
import re

import numpy as np

from geometry import Model, X, Y, Z, unit


SIDES = ('fr', 'fl', 'rr', 'rl')
RUBBER, PAD, GRIP = '161a1e', '25292c', '323639'
INK, IRON, SLATE, STEEL, ZINC = '101418', '30393e', '465259', '748085', 'aab2ae'
OCHRE = 'c58332'

# The pitch circle touches the *inside* of the belt. Fit an integral number of
# shoes to each of six runs, not just to the whole loop. Consequently a single
# rigid transform per run transports every shoe there. At one pitch all shoes
# are indistinguishable from their neighbours, even at the tangent points.
CROWN, END, SLOPE, SOLE = 3, 4, 7, 12
DEPTH = .048


def _layout():
    # In pitch units: half the sole = projection of one inclined tangent
    # plus the projected difference of the two pitch radii.
    lo, hi = .45, .9
    for _ in range(52):
        a = (lo + hi) / 2
        drive, end = CROWN / (2*a), END / (pi-a)
        if SLOPE*cos(a) + (drive-end)*sin(a) > SOLE/2:
            lo = a
        else:
            hi = a
    a = (lo + hi) / 2
    drive, end = CROWN / (2*a), END / (pi-a)
    pitch = (.503-DEPTH) / (end + SLOPE*sin(a) + (end-drive)*cos(a))
    return a, pitch, pitch*drive, pitch*end


ANGLE, PITCH, DRIVE, IDLER = _layout()
REACH = PITCH * SOLE/2
ROLLER = .105
# Pivots relative to the road hub. The two end wheels and the drive also
# define the three centres of curvature. Numbers are shared with the script.
DROP = .503 - DEPTH
WHEELS = ((0, 0, DRIVE), (IDLER-DROP, REACH, IDLER), (IDLER-DROP, -REACH, IDLER),
          (ROLLER-DROP, -.246, ROLLER), (ROLLER-DROP, 0, ROLLER), (ROLLER-DROP, .246, ROLLER))


def _normal(a):
    return cos(a)*Y + sin(a)*Z


def _runs():
    # (pivot, starting outward normal angle, radius or zero, shoe count).
    # For a straight run the pivot is the starting point on the pitch line.
    nose = (IDLER-DROP)*Y + REACH*Z
    tail = (IDLER-DROP)*Y - REACH*Z
    return ((0*Y, -ANGLE, DRIVE, CROWN),
            (DRIVE*_normal(ANGLE), ANGLE, 0, SLOPE),
            (nose, ANGLE, IDLER, END),
            (nose-IDLER*Y, pi, 0, SOLE),
            (tail, pi, IDLER, END),
            (tail+IDLER*_normal(-ANGLE), -ANGLE, 0, SLOPE))


def _point(run, distance):
    center, start, radius, _ = run
    n = _normal(start + distance/radius if radius else start)
    return center + (radius*n if radius else distance*np.cross(X, n)), n


def _axis(m, name, direction):
    m.part(name+'_axis', m.parts[name][1]+direction*.12, name)
    m.active = name


def _band(m, hub):
    # Continuous vulcanised web: bevelled shoulders, recessed sidewall stripe.
    path = []
    for run in _runs():
        samples = run[3]*5 if run[2] else 1
        for j in range(samples):
            p, n = _point(run, PITCH*run[3]*j/samples)
            path.append((hub+p, n))
    section = [(-.194, 0), (.194, 0), (.2, .005), (.2, .009), (.2, .014),
               (.194, .020), (-.194, .020), (-.2, .014), (-.2, .009), (-.2, .005)]
    for (p, n), (q, v) in zip(path, path[1:]+path[:1]):
        for i, ((x, h), (x1, h1)) in enumerate(zip(section, section[1:]+section[:1])):
            m.face(IRON if i in (3, 7) else RUBBER,
                   [p+x*X+h*n, p+x1*X+h1*n, q+x1*X+h1*v, q+x*X+h*v],
                   (h1-h)*X - (x1-x)*(n+v)/2)


def _shoe(m, p, n):
    t = np.cross(X, n)
    axes = (X, n, t)
    # Thin wide plates with clipped outer corners, staggered chevron blocks,
    # a central ice rib and exposed end pins. The running face is crowned so
    # the corners clear the ground even as they leave the small idler.
    m.box(PAD, p+.023*n, (.398, .012, .076), axes=axes)
    for s in (-1, 1):
        m.box(PAD, p+s*.195*X+.022*n, (.021, .016, .058), axes=axes)
        # Pin flats rotate with the shoe, including across a run boundary.
        pin = p+s*.2075*X+.022*n
        rim = [pin+.007*(cos(i*pi/4)*n+sin(i*pi/4)*t) for i in range(8)]
        m.face(STEEL, rim, s*X)
        for j, v in enumerate(rim):
            u = rim[j-1]
            m.face(SLATE, [u, v, v-.002*s*X, u-.002*s*X], v-pin)
        for x0, x1, z0, z1 in ((.015, .112, -.019, .015), (.121, .199, .014, -.009)):
            # Shear the top across the shoe and rake the leading/trailing edges.
            bottom = [p+s*x*X+.028*n+(z+e*.021)*t
                      for x,z,e in ((x0,z0,-1),(x1,z1,-1),(x1,z1,1),(x0,z0,1))]
            top = [p+s*x*X+.045*n+(z+e*.013)*t
                   for x,z,e in ((x0,z0,-1),(x1,z1,-1),(x1,z1,1),(x0,z0,1))]
            m.face(GRIP, top, n)
            for j in range(4):
                m.face(PAD, [bottom[j-1], bottom[j], top[j], top[j-1]],
                       np.cross(n, bottom[j]-bottom[j-1])*s)
    for s in (-1, 1):
        m.face(GRIP, [p+x*X+h*n+z*s*t for x,h,z in
                      ((-.011,.029,.025),(.011,.029,.025),(.011,.048,0),(-.011,.048,0))], n)
        m.face(PAD, [p+.011*s*X+h*n+z*t for h,z in ((.029,-.025),(.029,.025),(.048,0))], s*X)
    m.box(IRON, p-.009*n, (.035, .024, .034), axes=axes)


def _belt(m, pod, hub):
    _band(m, hub)
    for j, run in enumerate(_runs()):
        name = f'{pod}_run{j}'
        m.part(name, hub+run[0], pod)
        if run[2]:
            _axis(m, name, X)
        for i in range(run[3]):
            point, normal = _point(run, i*PITCH)
            _shoe(m, hub+point, normal)


def _wheel(m, p, out, r, drive):
    # Split rubber rollers leave a central guide channel; the driven wheel
    # has an open spoke web, steel crown and paired dogs instead of rubber.
    for side in (-1, 1):
        a = side*out
        m.lathe(IRON if drive else RUBBER, p, a,
                [(.061,.76*r), (.061,r-.009), (.069,r), (.148,r),
                 (.157,r-.009), (.157,.79*r), (.149,.76*r)], 28 if drive else 20)
        m.lathe(SLATE, p, a, [(.083,.66*r), (.083,.78*r), (.156,.8*r),
                               (.161,.755*r), (.143,.67*r)], 24 if drive else 16)
        if drive:
            for i in range(7):
                n = _normal(i*2*pi/7)
                m.beam(IRON, p+.118*a+.044*n, p+.129*a+.144*n,
                       .042, .043, side=X)
                for da in (0, pi/7):
                    v = _normal(i*2*pi/7+da)
                    m.box(STEEL, p+.058*a+(r-.013)*v, (.023,.022,.036),
                          axes=(X, v, np.cross(X,v)))
        else:
            m.cylinder(IRON, p+.119*a, X, .7*r, .024, 18)
    m.cylinder(INK, p, X, .041 if not drive else .065, .286, 20)
    m.cylinder(SLATE, p+.146*out, X, .056 if drive else .036, .035, 16, .004)
    m.cylinder(INK, p+.167*out, X, .038 if drive else .021, .012, 16, .002)
    for i in range(7 if drive else 5):
        n = _normal(i*2*pi/(7 if drive else 5))
        if not drive:
            m.cylinder(INK, p+.132*out+.525*r*n, X, r*.094, .003, 8)
        m.cylinder(ZINC, p+.166*out+(.046 if drive else .029)*n, X, .0055, .009, 6)
    # Asymmetric witness mark makes slow rotation readable from either side.
    m.box(OCHRE, p+.162*out+.731*r*Y, (.004,.011,.023))


def _cradle(m, hub, out):
    # Inboard triangular fork and outboard tension link in the split rollers.
    knee = hub-.208*Y
    m.beam(IRON, knee-.423*Z, knee+.423*Z, .094, .067, r=.009)
    m.beam(SLATE, hub-.032*Y, knee, .094, .124, r=.011)
    for s in (-1, 1):
        tip = hub+(IDLER-DROP)*Y+s*REACH*Z
        anchor = knee+.324*s*Z
        m.beam(SLATE, hub, anchor, .092, .059, r=.008)
        m.beam(IRON, anchor, tip, .087, .059, r=.009)
        m.beam(SLATE, anchor-.057*s*Z, hub+(ROLLER-DROP)*Y+.246*s*Z, .077, .047, r=.005)
        m.cylinder(INK, anchor, X, .043, .102, 16)
        m.cylinder(STEEL, anchor+.054*out, X, .026, .012, 10)
        m.cylinder(ZINC, anchor+.063*out, X, .013, .009, 6)
        # Hydraulic track adjuster above the roller beam, visible through the web.
        start = hub-.102*Y+.181*s*Z+.069*out
        end = tip+.074*Y-.061*s*Z+.069*out
        d = end-start
        m.cylinder(STEEL, (start+end)/2, unit(d), .015, np.linalg.norm(d), 12)
        m.cylinder(IRON, start+d*.29, unit(d), .026, np.linalg.norm(d)*.60, 14, .003)
        m.cylinder(OCHRE, start+d*.56, unit(d), .027, .012, 14)
        m.beam(IRON, end, tip+.042*out, .032, .034)
        m.beam(IRON, start, knee+.18*s*Z, .032, .032)
        # The visible trailing link is outside the rotating rim, not welded to
        # it. Its pivot boss spans the channel to meet the inboard fork.
        pivot = anchor+.182*out
        eye = tip+.182*out
        m.cylinder(IRON, anchor+.103*out, X, .029, .157, 16)
        m.beam(SLATE, eye, pivot, .016, .055, side=X, r=.004)
        m.beam(STEEL, eye+.22*(pivot-eye)+.009*out, eye+.75*(pivot-eye)+.009*out,
               .004, .011, side=X)
        for pin in (eye, pivot):
            m.cylinder(IRON, pin, X, .037, .026, 18, .004)
            m.cylinder(STEEL, pin+.014*out, X, .024, .006, 16)
            m.cylinder(INK, pin+.019*out, X, .014, .006, 6)
        m.cylinder(OCHRE, pivot+.023*out, X, .008, .004, 8)
    m.beam(IRON, knee, hub+(ROLLER-DROP)*Y, .088, .05, r=.005)


def _carrier(m, axle, middle, span):
    m.part('carrier_'+axle, middle, None)
    m.cylinder(INK, middle, X, .061, span-.235, 18, .006)
    m.cylinder(IRON, middle, Z, .132, .213, 22, .036)
    m.cylinder(SLATE, middle, X, .092, .336, 16, .016)
    target = np.array((0, .625, .22 if axle=='f' else -.22))
    m.cylinder(INK, (middle+target)/2, unit(target-middle), .043, np.linalg.norm(target-middle), 12)
    for s in (-1, 1):
        spring = middle+s*.456*X
        m.box(IRON, spring+.048*Y, (.135,.058,.164), .007)
        m.cylinder(INK, spring+.134*Y, Y, .039, .174, 12)
        for i in range(5):
            m.ring(SLATE, spring+(.08+.03*i)*Y, Y, .055, .009, 14, 5)
        m.cylinder(IRON, middle+s*(span/2-.183)*X, X, .077, .097, 16, .008)


def add_pods(model: Model, centers):
    """Add the full track running gear. Input coordinates are not scaled again."""
    hubs = {side: np.asarray(centers[side], dtype=float) for side in SIDES}
    for axle in ('f', 'r'):
        right, left = hubs[axle+'r'], hubs[axle+'l']
        _carrier(model, axle, (right+left)/2, left[0]-right[0])
    for side in SIDES:
        hub, out = hubs[side], X if side[1]=='l' else -X
        model.part(side, hub, None)
        model.cylinder(IRON, hub-.097*out, X, .054, .164, 18, .008)
        pod = 'pod_'+side
        model.part(pod, hub, 'carrier_'+side[0])
        if side[0]=='f':
            _axis(model, pod, Y)
        _cradle(model, hub, out)
        _belt(model, pod, hub)
        for i, (y, z, r) in enumerate(WHEELS):
            p = hub+y*Y+z*Z
            name = f'{pod}_wheel{i}'
            model.part(name, p, pod)
            _axis(model, name, X)
            _wheel(model, p, out, r, i==0)
    model.active = 'body'


def render_script(centers, base_source: str) -> str:
    """Wrap the existing mixer so its early returns never stop a coasting belt."""
    mixer, count = re.subn(r'(?m)^function\s+render\s*\(\s*dt\s*\)',
                           'local function mixEngine(dt)', base_source)
    if count != 1:
        raise ValueError('expected exactly one render(dt) controller')
    rows = []
    for side in SIDES:
        x, _, z = centers[side]
        rows.append(f'    pod("pod_{side}", {x:.12g}, {z:.12g}, {str(side[0]=="f").lower()})')
    # Decimal constants are computed from the same contact geometry as the mesh.
    motions = []
    for j, (_, a, radius, _) in enumerate(_runs()):
        if radius:
            motions.append(f'    p.runs[{j+1}]:turn(ds * {degrees(1/radius):.12g})')
        else:
            dy = 0.0 if a == pi else -sin(a)
            motions.append(f'    p.runs[{j+1}]:slide(vector.create(0, ds * {dy:.12g}, ds * {cos(a):.12g}))')
    rates = ', '.join(f'{degrees(1/r):.12g}' for _, _, r in WHEELS)
    pod_rows = ',\n'.join(rows)
    updates = '\n'.join(motions)
    return mixer.rstrip() + f'''

-- Render-only: derive the path under each hub from chassis motion. Neither
-- steering nor belt slip writes to physics, controls or replicated values.
local chassis = machine.body("frame")
local stepLength = {PITCH:.12g}
local degreesPerMetre = {{{rates}}}
local function pod(name, x, z, front)
    local p = {{x=x, z=z, phase=0, runs={{}}, wheels={{}}, rotation={{}}, angle=0}}
    if front then p.knuckle = machine.part(name) end
    for i=1,{len(_runs())} do p.runs[i] = machine.part(name.."_run"..(i-1)) end
    for i=1,#degreesPerMetre do
        p.wheels[i] = machine.part(name.."_wheel"..(i-1))
        p.rotation[i] = 0
    end
    return p
end
local gear = {{
{pod_rows}
}}

local function advance(p, metres)
    p.phase = (p.phase + metres) % stepLength
    local ds = p.phase
{updates}
    for i=1,#degreesPerMetre do
        p.rotation[i] = (p.rotation[i] + degreesPerMetre[i] * metres) % 360
        p.wheels[i]:turn(p.rotation[i])
    end
end

local function finite(v)
    if v ~= v or math.abs(v) > 1000 then return 0 end
    return v
end

local function clamp01(v)
    v = finite(v)
    if v < 0 then return 0 end
    if v > 1 then return 1 end
    return v
end

function render(dt)
    mixEngine(dt)
    if not (dt > 0) or machine.stream_held() then return end
    dt = math.min(dt, 0.25)
    local velocity = chassis:velocity()
    local forward = finite(vector.dot(velocity, chassis:forward()))
    local left = -finite(vector.dot(velocity, chassis:right()))
    local yaw = finite(vector.dot(chassis:spin(), chassis:up()))
    local thr = finite(machine.throttle())
    local can_slip = false
    if machine.running() and machine.braking ~= nil then
        local br = machine.braking()
        if not br or br == 0 then
            can_slip = math.abs(thr) > 0.12
        end
    end
    local load_share = 0
    if can_slip then
        load_share = clamp01(machine.drive_load())
    end
    for i=1,#gear do
        local p = gear[i]
        local speed = forward - yaw * p.x
        if p.knuckle then
            local across = left + yaw * p.z
            -- The rolling direction is an unoriented line, so reverse does
            -- not flip the knuckle 180 degrees. Hold angle at rest.
            if math.abs(speed) > 0.05 then
                local target = math.atan(across / speed)
                target = math.max(-math.rad(28), math.min(math.rad(28), target))
                local limit = 1.35 * dt
                p.angle = p.angle + math.min(limit, math.max(-limit, target - p.angle))
            end
            p.knuckle:turn(math.deg(p.angle))
            speed = speed * math.cos(p.angle) + across * math.sin(p.angle)
        end
        local belt_speed = speed
        if can_slip and math.abs(speed) < 0.8 then
            local fade = 1.0 - math.abs(speed) / 0.8
            belt_speed = belt_speed + thr * (0.35 + 0.65 * load_share) * fade * 1.4
        end
        advance(p, belt_speed * dt)
    end
end
'''
