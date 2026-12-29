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

-- A missing sample is not a centered joint or an unloaded blade.
local function sample(fn, ...)
    local ok, v = safe_call(fn, ...)
    if ok and v ~= nil then
        local value = finite(v, math.huge)
        if value ~= math.huge then return value end
    end
    return nil
end

local function read_joint(name, lo, hi)
    local v = sample(machine and machine.joint, name)
    -- Jolt can report slightly beyond the nominal stop. Permit a small
    -- angular margin so a blade at either limit can still return to centre.
    if v and v >= lo - 0.25 and v <= hi + 0.25 then return clamp(v, lo, hi) end
    return nil
end

local function switch(name)
    local v = sample(machine.lever, name)
    if v and v >= 0 and v <= 1 then return v > 0.5 end
    return nil
end

local function optional_grade(name)
    if not machine or not machine.grade then return nil end
    local ok, g = safe_call(machine.grade, name)
    if ok then return g end
    log_error("grade(" .. tostring(name) .. ")", g)
    return nil
end

local function ask_ram(ram, value, rate_override)
    if not ram or not ram.ask then return end
    if rate_override ~= nil then
        safe_call(ram.ask, ram, clamp(value, -1, 1), rate_override)
    else
        safe_call(ram.ask, ram, clamp(value, -1, 1))
    end
end

-- BEGIN shared access panels (source: doors_step.luau)
local doors = {
    { ctrl = "hood_open", val = optional_value("hood_pos") },
    { ctrl = "door_l_open", val = optional_value("door_l_pos") },
    { ctrl = "door_r_open", val = optional_value("door_r_pos") },
    { ctrl = "door_rear_open", val = optional_value("door_rear_pos") }
}

local function step_doors(step_dt)
    local max_delta = 1.8 * step_dt
    local ok, close = safe_call(machine.pressed, "close_panels")
    for i = 1, #doors do
        local d = doors[i]
        -- Let the normal toggle state drive the next tick too. Never release
        -- float, brakes, hydraulic controls or anything outside this list.
        if ok and close == true then safe_call(machine.release, d.ctrl) end
        if d.val then
            -- Co-op handoff: read the current replicated position every tick.
            -- A missing sample is not a closed door. Skip only that panel.
            local got, pos = safe_call(d.val.get, d.val)
            local read, lever = safe_call(machine.lever, d.ctrl)
            if got and type(pos) == "number" and pos >= 0 and pos <= 1
                and read and type(lever) == "number" and math.abs(lever) < math.huge then
                if lever > 0.5 then
                    pos = math.min(1, pos + max_delta)
                else
                    pos = math.max(0, pos - max_delta)
                end
                safe_call(d.val.set, d.val, pos)
            end
        end
    end
end
-- END shared access panels

-- 2) 3-axis hydraulic snowplow / grading blade with native [[grade_hold]], float valve & auto-centering.
local ram_lift = optional_ram("blade_lift_ram")
local ram_angle = optional_ram("blade_angle_ram")
local ram_tilt = optional_ram("blade_tilt_ram")
local grade = optional_grade("grade_hold")

local PLOW_EASE_S = 0.12
local HOLD_RELEASE = 0.10
local FLOAT_LOWER_DEG = -12.0
local eased = { lift = 0, angle = 0, tilt = 0 }

local function ease_axis(key, input, step_dt, scale)
    -- Clamp immediately even if Y is pressed at full travel.
    local cur = clamp(eased[key], -scale, scale)
    local max_step = step_dt / PLOW_EASE_S
    local diff = clamp(input, -1, 1) * scale - cur
    if diff > max_step then
        cur = cur + max_step
    elseif diff < -max_step then
        cur = cur - max_step
    else
        cur = cur + diff
    end
    cur = clamp(cur, -scale, scale)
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

local function steer_joint(ram, name, limit, target, band, span)
    local pos = read_joint(name, -limit, limit)
    local err = pos and (target - pos) or 0
    -- span = nominal rate * 0.25 s, so even the longest tick cannot overshoot.
    ask_ram(ram, math.abs(err) < band and 0 or err / span)
end

local function step_plow(step_dt)
    local lift_in = sample(machine and machine.lever, "blade_lift")
    local angle_in = sample(machine and machine.lever, "blade_angle")
    local tilt_in = sample(machine and machine.lever, "blade_tilt")
    if step_dt <= 0 or not lift_in or not angle_in or not tilt_in then
        eased.lift, eased.angle, eased.tilt = 0, 0, 0
        ask_ram(ram_lift, 0)
        ask_ram(ram_angle, 0)
        ask_ram(ram_tilt, 0)
        return
    end
    -- Missing switches are not released switches. A failed fine-control
    -- read neutralises manual demand, but leaves Grade Hold in charge.
    local fine = switch("fine_work")
    local scale = fine == nil and 0 or (fine and 0.30 or 1)
    local left, right = switch("blade_left"), switch("blade_right")
    local latched_float = switch("blade_float")
    local center_on = switch("blade_center")

    local manual_lift = lift_in > 0.05 or lift_in < -HOLD_RELEASE
    if latched_float and manual_lift then
        if machine and machine.release then
            safe_call(machine.release, "blade_float")
        end
        latched_float = false
    end
    local floating = latched_float and not manual_lift

    local grade_locked = grade_bool("locked")
    -- Decide ownership from raw inputs, even if let_go is delayed or fails.
    local release_grade = floating or manual_lift or (grade_locked and math.abs(tilt_in) > HOLD_RELEASE)
    if release_grade and grade and grade.let_go then
        safe_call(grade.let_go, grade)
    end

    local grade_engaged = not release_grade and grade_bool("engaged")
    local tilt_by_grade = false

    -- Lift axis: mutually exclusive float() vs grade_hold vs manual eased demand.
    if floating then
        eased.lift = 0
        local force = sample(machine and machine.cut_force)
        local lift = read_joint("blade_lift", -13, 16)
        if not force or force < 0 or not lift then
            ask_ram(ram_lift, 0)
        elseif force == 0 and lift > FLOAT_LOWER_DEG then
            ask_ram(ram_lift, -0.75)
        elseif ram_lift and ram_lift.float then
            safe_call(ram_lift.float, ram_lift)
        end
    elseif grade_engaged then
        local err = grade_num("error")
        local g_cmd = clamp(10.0 * err, -1, 1)
        if math.abs(err) < 0.004 then g_cmd = 0 end
        eased.lift = 0
        ask_ram(ram_lift, g_cmd, 1)
        if grade_locked then
            local cerr = grade_num("cross_error")
            local t_cmd = clamp(10.0 * cerr, -1, 1)
            if math.abs(cerr) < 0.004 then t_cmd = 0 end
            eased.tilt = 0
            ask_ram(ram_tilt, t_cmd, 1)
            tilt_by_grade = true
        end
    else
        ask_ram(ram_lift, ease_axis("lift", lift_in, step_dt, scale))
    end

    -- U retains square-blade priority; I/K alone own only yaw. Never feed
    -- automatic demand into the manual ramp: release stops on the next tick.
    local angle_idle = math.abs(angle_in) < 0.05
    local square = center_on and angle_idle and (tilt_by_grade or math.abs(tilt_in) < 0.05)
    local preset = center_on == false and angle_idle and left ~= nil and right ~= nil and left ~= right
    if square or preset then
        eased.angle = 0
        local target = square and 0 or (left and 20 or -20)
        steer_joint(ram_angle, "blade_head.angle", 24, target, 0.3, 6)
    else
        ask_ram(ram_angle, ease_axis("angle", angle_in, step_dt, scale))
    end
    if not tilt_by_grade then
        if square then
            eased.tilt = 0
            steer_joint(ram_tilt, "blade_head.tilt", 8, 0, 0.2, 3)
        else
            ask_ram(ram_tilt, ease_axis("tilt", tilt_in, step_dt, scale))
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
