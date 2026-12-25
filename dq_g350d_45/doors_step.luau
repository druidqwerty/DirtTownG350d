-- Step controller for opening hood and doors via replicated [[value]] state.
-- Pure Lua 5.1-compatible Luau so offline lupa.lua51 tests execute it directly.

local function finite(x, fallback)
    if type ~= nil and type(x) ~= "number" then
        return fallback or 0
    end
    if x ~= x or x == math.huge or x == -math.huge then
        return fallback or 0
    end
    return x
end

local function clamp(x, lo, hi)
    local v = finite(x, lo)
    if v < lo then return lo end
    if v > hi then return hi end
    return v
end

local function safe_call(fn, a, b)
    if not fn then return false, nil end
    if pcall then
        return pcall(fn, a, b)
    end
    return true, fn(a, b)
end

local function optional_value(name)
    if not machine or not machine.value then return nil end
    local ok, v = safe_call(machine.value, name)
    if ok then return v end
    return nil
end

local DOOR_SPEED = 1.8

local PAIRS = {
    { "hood_open", "hood_pos" },
    { "door_l_open", "door_l_pos" },
    { "door_r_open", "door_r_pos" },
    { "door_rear_open", "door_rear_pos" }
}

local doors = {}
for i = 1, #PAIRS do
    local val = optional_value(PAIRS[i][2])
    if val then
        doors[#doors + 1] = {
            ctrl = PAIRS[i][1],
            val = val
        }
    end
end

function step(dt)
    local step_dt = finite(dt, 0)
    if step_dt < 0 then step_dt = 0 end
    if step_dt > 0.25 then step_dt = 0.25 end
    local max_delta = DOOR_SPEED * step_dt

    for i = 1, #doors do
        local d = doors[i]
        local pos = 0
        if d.val.get then
            local ok_g, cur = safe_call(d.val.get, d.val)
            if ok_g then
                pos = clamp(cur, 0, 1)
            end
        end

        local target = 0
        if machine.lever then
            local ok_l, lv = safe_call(machine.lever, d.ctrl)
            if ok_l and finite(lv, 0) > 0.5 then
                target = 1
            end
        end

        local diff = target - pos
        if diff > max_delta then
            pos = pos + max_delta
        elseif diff < -max_delta then
            pos = pos - max_delta
        else
            pos = target
        end
        pos = clamp(pos, 0, 1)
        d.val:set(pos)
    end
end
