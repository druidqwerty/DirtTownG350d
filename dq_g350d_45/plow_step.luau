-- Step controller for G 350 d 4x4 Utility Plow:
-- opening hood/doors via replicated [[value]], plus 3-axis hydraulic plow
-- (lift with float release, angle, tilt) and smooth square-blade auto-centering.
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

local function safe_call(fn, ...)
    if not fn then return false, nil end
    if pcall then
        return pcall(fn, ...)
    end
    return true, fn(...)
end

local function log_error(tag, err)
    if print then
        print("plow_step: " .. tag .. ": " .. tostring(err))
    end
end

local function optional_value(name)
    if not machine or not machine.value then return nil end
    local ok, v = safe_call(machine.value, name)
    if ok then return v end
    log_error("value(" .. tostring(name) .. ")", v)
    return nil
end

local function optional_ram(name)
    if not machine or not machine.ram then return nil end
    local ok, r = safe_call(machine.ram, name)
    if ok then return r end
    log_error("ram(" .. tostring(name) .. ")", r)
    return nil
end

local function read_lever(name)
    if not machine or not machine.lever then return 0 end
    local ok, v = safe_call(machine.lever, name)
    if ok then return finite(v, 0) end
    return 0
end

local function read_joint(name)
    if not machine or not machine.joint then return 0 end
    local ok, v = safe_call(machine.joint, name)
    if ok then return finite(v, 0) end
    return 0
end

local function optional_grade(name)
    if not machine or not machine.grade then return nil end
    local ok, g = safe_call(machine.grade, name)
    if ok then return g end
    log_error("grade(" .. tostring(name) .. ")", g)
    return nil
end

local function read_cut_force()
    if not machine or not machine.cut_force then return 0 end
    local ok, v = safe_call(machine.cut_force)
    if ok then return finite(v, 0) end
    return 0
end

local function ask_ram(ram, value, rate_override)
    if not ram or not ram.ask then return end
    if rate_override ~= nil then
        safe_call(ram.ask, ram, clamp(value, -1, 1), rate_override)
    else
        safe_call(ram.ask, ram, clamp(value, -1, 1))
    end
end

-- 1) Opening hood & doors via replicated [[value]] (read fresh each tick for co-op handoff).
local DOOR_SPEED = 1.8
local DOOR_PAIRS = {
    { "hood_open", "hood_pos" },
    { "door_l_open", "door_l_pos" },
    { "door_r_open", "door_r_pos" },
    { "door_rear_open", "door_rear_pos" }
}

local doors = {}
for i = 1, #DOOR_PAIRS do
    local val = optional_value(DOOR_PAIRS[i][2])
    if val then
        doors[#doors + 1] = {
            ctrl = DOOR_PAIRS[i][1],
            val = val
        }
    end
end

local function step_doors(step_dt)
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
        if read_lever(d.ctrl) > 0.5 then
            target = 1
        end

        local diff = target - pos
        if diff > max_delta then
            pos = pos + max_delta
        elseif diff < -max_delta then
            pos = pos - max_delta
        else
            pos = target
        end
        d.val:set(clamp(pos, 0, 1))
    end
end

-- 2) 3-axis hydraulic snowplow / grading blade with native [[grade_hold]], float valve & auto-centering.
local ram_lift = optional_ram("blade_lift_ram")
local ram_angle = optional_ram("blade_angle_ram")
local ram_tilt = optional_ram("blade_tilt_ram")
local grade = optional_grade("grade_hold")

local PLOW_EASE_S = 0.12
local HOLD_RELEASE = 0.10
local FLOAT_LOWER_DEG = -12.0
local eased = { lift = 0, angle = 0, tilt = 0 }

local function ease_axis(key, target, step_dt)
    local cur = eased[key] or 0
    if step_dt <= 0 then
        return cur
    end
    local max_step = step_dt / PLOW_EASE_S
    local diff = clamp(target, -1, 1) - cur
    if diff > max_step then
        cur = cur + max_step
    elseif diff < -max_step then
        cur = cur - max_step
    else
        cur = cur + diff
    end
    cur = clamp(cur, -1, 1)
    eased[key] = cur
    return cur
end

local function grade_bool(method)
    if not grade or not grade[method] then return false end
    local ok, res = safe_call(grade[method], grade)
    return ok and (res == true)
end

local function grade_num(method)
    if not grade or not grade[method] then return 0 end
    local ok, res = safe_call(grade[method], grade)
    if ok then return finite(res, 0) end
    return 0
end

local function step_plow(step_dt)
    local lift_in = read_lever("blade_lift")
    local angle_in = read_lever("blade_angle")
    local tilt_in = read_lever("blade_tilt")
    local latched_float = read_lever("blade_float") > 0.5
    local center_on = read_lever("blade_center") > 0.5

    local manual_lift = lift_in > 0.05 or lift_in < -HOLD_RELEASE
    if latched_float and manual_lift then
        if machine and machine.release then
            safe_call(machine.release, "blade_float")
        end
        latched_float = false
    end
    local floating = latched_float and not manual_lift

    local grade_locked = grade_bool("locked")
    if grade and grade.let_go then
        if floating or math.abs(lift_in) > HOLD_RELEASE or (grade_locked and math.abs(tilt_in) > HOLD_RELEASE) then
            safe_call(grade.let_go, grade)
        end
    end

    local grade_engaged = (not floating) and grade_bool("engaged")
    local tilt_by_grade = false

    -- Lift axis: mutually exclusive float() vs grade_hold vs manual eased demand.
    if floating then
        eased.lift = 0
        if read_cut_force() <= 0 and read_joint("blade_lift") > FLOAT_LOWER_DEG then
            ask_ram(ram_lift, -0.75)
        elseif ram_lift and ram_lift.float then
            safe_call(ram_lift.float, ram_lift)
        end
    elseif grade_engaged then
        local err = grade_num("error")
        local g_cmd = clamp(10.0 * err, -1, 1)
        if math.abs(err) < 0.004 then g_cmd = 0 end
        eased.lift = g_cmd
        ask_ram(ram_lift, g_cmd, 1)
        if grade_bool("locked") then
            local cerr = grade_num("cross_error")
            local t_cmd = clamp(10.0 * cerr, -1, 1)
            if math.abs(cerr) < 0.004 then t_cmd = 0 end
            eased.tilt = t_cmd
            ask_ram(ram_tilt, t_cmd, 1)
            tilt_by_grade = true
        end
    else
        ask_ram(ram_lift, ease_axis("lift", lift_in, step_dt))
    end

    -- Angle & tilt axes: square-blade auto-centering (U) yields to manual input or locked grade tilt.
    if center_on and math.abs(angle_in) < 0.05 and (tilt_by_grade or math.abs(tilt_in) < 0.05) then
        local ang = read_joint("blade_head.angle")
        local ang_cmd = clamp(-ang / 6.0, -1, 1)
        if math.abs(ang) < 0.3 then ang_cmd = 0 end
        eased.angle = ang_cmd
        ask_ram(ram_angle, ang_cmd)
        if not tilt_by_grade then
            local tlt = read_joint("blade_head.tilt")
            local tlt_cmd = clamp(-tlt / 3.0, -1, 1)
            if math.abs(tlt) < 0.2 then tlt_cmd = 0 end
            eased.tilt = tlt_cmd
            ask_ram(ram_tilt, tlt_cmd)
        end
    else
        ask_ram(ram_angle, ease_axis("angle", angle_in, step_dt))
        if not tilt_by_grade then
            ask_ram(ram_tilt, ease_axis("tilt", tilt_in, step_dt))
        end
    end
end

function step(dt)
    local step_dt = finite(dt, 0)
    if step_dt < 0 then step_dt = 0 end
    if step_dt > 0.25 then step_dt = 0.25 end

    step_doors(step_dt)
    step_plow(step_dt)
end
