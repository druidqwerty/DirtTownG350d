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

function render(dt)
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
