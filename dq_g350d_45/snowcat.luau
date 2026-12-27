-- Adjust the native engine mix (including HQ towing and wading load) and
-- animate opening hood/doors/tool locker from replicated [[value]] state.
-- Pure Lua 5.1-compatible Luau; crawler.render_script wraps the render entry.
local diesel = machine.voice("six")
local demand = 0

local function finite(x)
    if type ~= nil and type(x) ~= "number" then return 0 end
    if x ~= x or x == math.huge or x == -math.huge then return 0 end
    return x
end

local function unit(x)
    local v = finite(x)
    return math.min(1, math.max(0, v))
end

local function safe_call(fn, ...)
    if not fn then return false, nil end
    if pcall then
        return pcall(fn, ...)
    end
    return true, fn(...)
end

-- Replicated opening panels: bind only when machine.value and machine.part exist
-- so standalone mixer/track harnesses without door values remain unaffected.
local doors = {}
if machine.value and machine.part then
    local specs = {
        { "hood_pos", { "hood" }, 58.0 },
        { "door_l_pos", { "door_fl" }, 62.0 },
        { "door_r_pos", { "door_fr" }, 62.0 },
        { "door_rear_pos", { "door_rear", "tool_box" }, 85.0 }
    }
    for i = 1, #specs do
        local ok_v, val = safe_call(machine.value, specs[i][1])
        if ok_v and val then
            local candidates = specs[i][2]
            local bound = nil
            for j = 1, #candidates do
                local ok_p, part = safe_call(machine.part, candidates[j])
                if ok_p and part then
                    bound = part
                    break
                end
            end
            if bound then
                doors[#doors + 1] = {
                    val = val,
                    part = bound,
                    max_deg = specs[i][3]
                }
            end
        end
    end
end

local function render_doors()
    for i = 1, #doors do
        local d = doors[i]
        if d.val.get then
            local ok_g, raw = safe_call(d.val.get, d.val)
            if ok_g then
                local p = unit(raw)
                local s = p * p * (3.0 - 2.0 * p)
                d.part:turn(d.max_deg * s)
            end
        end
    end
end

local function read_towing_boost(pull, pedal)
    local is_towing = false
    if machine.towing then
        local ok_t, t = safe_call(machine.towing)
        if ok_t and t then is_towing = true end
    end
    local pin_share = 0
    if machine.pin_load then
        local ok_p, pl = safe_call(machine.pin_load)
        if ok_p then
            pin_share = unit(finite(pl) / 4000.0)
        end
    end
    if not is_towing and pin_share <= 0 then
        return 0
    end
    local factor = (is_towing and 0.05 or 0) + 0.09 * pin_share
    return factor * math.max(pull, pedal)
end

local function read_wet_boost(pull, pedal, speed)
    if not machine.wet then return 0 end
    local ok_w, w = safe_call(machine.wet)
    if not ok_w or not w then return 0 end
    local wet_level = 0
    if w == true then
        wet_level = 1
    else
        wet_level = unit(w)
    end
    if wet_level <= 0 then return 0 end
    return 0.08 * wet_level * math.max(pull, pedal * 0.7, speed * 0.5)
end

local function mixEngine(dt)
    if machine.stream_held() then
        demand = 0
        diesel:load(0)
        return
    end

    render_doors()

    if not machine.running() then
        demand = 0
        diesel:load(0)
        return
    end

    local pull = unit(machine.drive_load())
    local revs = unit((finite(machine.rpm()) - 680) / 3120)
    local pedal = unit(math.abs(finite(machine.throttle())))
    local speed = unit(math.abs(finite(machine.forward_speed())) / 4)
    local tow_boost = read_towing_boost(pull, pedal)
    local wet_boost = read_wet_boost(pull, pedal, speed)
    local extra = tow_boost + wet_boost

    -- A short pedal response, then torque takes over. On overrun, let the
    -- driveline be heard without the full combustion bark of a loaded climb.
    local target = math.max(0.93 * pull, pedal * (0.64 - 0.10 * revs))
    if machine.is_copy() then
        target = math.min(unit(target + extra), unit(pull + 0.06 + extra))
    elseif pedal < 0.035 then
        target = math.min(target, 0.09 + 0.16 * revs) + 0.055 * speed * revs
    else
        target = unit(target + extra)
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
