-- Adjust only the native engine mix. No physics, timers, random pitch or extra loops.
local diesel = machine.voice("six")
local demand = 0
local function unit(x)
    if x ~= x then return 0 end
    return math.min(1, math.max(0, x))
end

local function mixEngine(dt)
    if not machine.running() or machine.stream_held() then
        demand = 0
        diesel:load(0)
        return
    end

    local pull = unit(machine.drive_load())
    local revs = unit((machine.rpm() - 680) / 3120)
    local pedal = unit(math.abs(machine.throttle()))
    local speed = unit(math.abs(machine.forward_speed()) / 4)
    -- A short pedal response, then torque takes over. On overrun, let the
    -- driveline be heard without the full combustion bark of a loaded climb.
    local target = math.max(0.93 * pull, pedal * (0.64 - 0.10 * revs))
    if machine.is_copy() then
        target = math.min(target, pull + 0.06)
    elseif pedal < 0.035 then
        target = math.min(target, 0.09 + 0.16 * revs) + 0.055 * speed * revs
    end

    -- Quicker on tip-in, softer on lift and gear changes. Independent of FPS.
    local tau = 0.105
    if target < demand then tau = 0.225 end
    local elapsed = math.min(0.25, unit(dt))
    demand = demand + (target - demand) * (1 - math.exp(-elapsed / tau))
    diesel:load(unit(demand))
end

-- Render-only: derive the path under each hub from chassis motion. Neither
-- steering nor belt slip writes to physics, controls or replicated values.
local chassis = machine.body("frame")
local stepLength = 0.0861942979155
local degreesPerMetre = {287.87809902, 414.12201128, 414.12201128, 545.674090601, 545.674090601, 545.674090601}
local function pod(name, x, z, front)
    local p = {x=x, z=z, phase=0, runs={}, wheels={}, rotation={}, angle=0}
    if front then p.knuckle = machine.part(name) end
    for i=1,6 do p.runs[i] = machine.part(name.."_run"..(i-1)) end
    for i=1,#degreesPerMetre do
        p.wheels[i] = machine.part(name.."_wheel"..(i-1))
        p.rotation[i] = 0
    end
    return p
end
local gear = {
    pod("pod_fr", -1.045, 1.49, true),
    pod("pod_fl", 1.045, 1.49, true),
    pod("pod_rr", -1.045, -1.425, false),
    pod("pod_rl", 1.045, -1.425, false)
}

local function advance(p, metres)
    p.phase = (p.phase + metres) % stepLength
    local ds = p.phase
    p.runs[1]:turn(ds * 287.87809902)
    p.runs[2]:slide(vector.create(0, ds * -0.604879564769, ds * 0.796316967121))
    p.runs[3]:turn(ds * 414.12201128)
    p.runs[4]:slide(vector.create(0, ds * 0, ds * -1))
    p.runs[5]:turn(ds * 414.12201128)
    p.runs[6]:slide(vector.create(0, ds * 0.604879564769, ds * 0.796316967121))
    for i=1,#degreesPerMetre do
        p.rotation[i] = (p.rotation[i] + degreesPerMetre[i] * metres) % 360
        p.wheels[i]:turn(p.rotation[i])
    end
end

local function finite(v)
    if v ~= v or math.abs(v) > 1000 then return 0 end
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
        advance(p, speed * dt)
    end
end
