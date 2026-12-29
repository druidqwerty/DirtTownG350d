-- First-person cab animation: pedals, gauges and the Field Assist pod.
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

local function optional_part(name)
    if not machine or not machine.part then return nil end
    local ok, p = safe_call(machine.part, name)
    if ok then return p end
    return nil
end

local pedal_throttle = optional_part("cab_pedal_throttle")
local pedal_brake = optional_part("cab_pedal_brake")
local needle_speed = optional_part("cab_needle_speed")
local needle_rev = optional_part("cab_needle_rev")

local PEDAL_MAX_DEG = 18.0
local GAUGE_MAX_DEG = 270.0
local SPEED_MAX_KMH = 140.0
local REV_MAX_RPM = 4500.0
local PEDAL_TAU = 0.08
local GAUGE_TAU = 0.12

local shown_throttle = 0
local shown_brake = 0
local shown_speed = 0
local shown_rev = 0

-- Seven-segment masks: top, upper-right, lower-right, bottom, lower-left,
-- upper-left, centre. Hide leading zeroes; 100..140 only need a single 1.
local DIGITS = { 63, 6, 91, 79, 102, 109, 125, 7, 127, 111 }
local tens, ones = {}, {}
for i = 1, 7 do
    tens[i] = optional_part("cab_dial_tens" .. i)
    ones[i] = optional_part("cab_dial_ones" .. i)
end
local hundred = optional_part("cab_dial_hundred")
local reverse = optional_part("cab_dial_reverse")
local tow = optional_part("cab_dial_tow")
local panels = {
    { "hood_pos", "hood" }, { "door_l_pos", "left" },
    { "door_r_pos", "right" }, { "door_rear_pos", "rear" }
}
for i = 1, #panels do
    local p = panels[i]
    p.lamp = optional_part("cab_dial_ajar_" .. p[2])
    local ok, value = safe_call(machine.value, p[1])
    if ok then p.value = value end
end

local function show(part, on)
    if part then part:turn(on and 180 or 0) end
end

local function digit(parts, mask)
    for i = 1, 7 do
        show(parts[i], mask % 2 == 1)
        mask = math.floor(mask / 2)
    end
end

local reading = nil
local function field_display(speed, valid, fresh)
    -- Longitudinal motion, not the selector position: a rollback also lights R.
    -- A small dead band at digit boundaries suppresses flicker while crawling.
    if not valid then
        reading = nil
    else
        local kmh = math.min(SPEED_MAX_KMH, math.abs(speed) * 3.6)
        if fresh or not reading or math.abs(kmh - reading) >= 0.6 then
            reading = math.floor(kmh + 0.5)
        end
    end
    local n = reading or 0
    show(hundred, n >= 100)
    digit(tens, n >= 10 and DIGITS[math.floor(n / 10) % 10 + 1] or 0)
    digit(ones, reading and DIGITS[n % 10 + 1] or 0)
    show(reverse, speed < 0 and n > 0)
    local ok, towing = safe_call(machine.towing)
    show(tow, ok and towing == true)
    for i = 1, #panels do
        local p = panels[i]
        if p.value then
            local got, pos = safe_call(p.value.get, p.value)
            -- Never extinguish an open-panel warning on a dropped sample.
            if got and type(pos) == "number" and pos >= 0 and pos <= 1 then
                p.open = pos > 0.001
            end
        end
        show(p.lamp, p.open)
    end
end

function cab(dt, fresh)
    local dt_clamped = finite(dt, 0)
    if dt_clamped < 0 then dt_clamped = 0 end
    if dt_clamped > 0.25 then dt_clamped = 0.25 end

    local k_pedal = 0
    local k_gauge = 0
    if fresh then
        k_pedal = 1
        k_gauge = 1
    elseif dt_clamped > 0 then
        k_pedal = 1 - math.exp(-dt_clamped / PEDAL_TAU)
        k_gauge = 1 - math.exp(-dt_clamped / GAUGE_TAU)
    end

    local hands = nil
    if machine.hands then
        local ok_h, h = safe_call(machine.hands)
        if ok_h then hands = h end
    end

    local target_throttle = 0
    local target_brake = 0
    if hands then
        if hands.lever then
            local ok_a, a = safe_call(hands.lever, hands, "accelerator")
            if ok_a then
                target_throttle = clamp(math.abs(finite(a, 0)), 0, 1)
            end
        end
        if hands.brake then
            local ok_b, b = safe_call(hands.brake, hands)
            if ok_b then
                target_brake = clamp(finite(b, 0), 0, 1)
            end
        end
    else
        if machine.throttle then
            local ok_t, t = safe_call(machine.throttle)
            if ok_t then
                target_throttle = clamp(math.abs(finite(t, 0)), 0, 1)
            end
        end
        if machine.braking then
            local ok_br, br = safe_call(machine.braking)
            if ok_br then
                if br == true then
                    target_brake = 1
                elseif br == false or br == nil then
                    target_brake = 0
                else
                    target_brake = clamp(finite(br, 0), 0, 1)
                end
            end
        end
    end

    local ok_s, speed = safe_call(machine.forward_speed)
    local valid = ok_s and type(speed) == "number" and math.abs(speed) < math.huge
    local speed_ms = valid and speed or 0
    local target_speed = math.min(1, math.abs(speed_ms) * 3.6 / SPEED_MAX_KMH)
    if fresh or dt_clamped > 0 then field_display(speed_ms, valid, fresh) end

    local target_rev = 0
    local is_running = false
    if machine.running then
        local ok_r, r = safe_call(machine.running)
        if ok_r and r then is_running = true end
    end
    if is_running and machine.rpm then
        local ok_rpm, rpm = safe_call(machine.rpm)
        if ok_rpm then
            target_rev = clamp(finite(rpm, 0) / REV_MAX_RPM, 0, 1)
        end
    end

    shown_throttle = clamp(shown_throttle + (target_throttle - shown_throttle) * k_pedal, 0, 1)
    shown_brake = clamp(shown_brake + (target_brake - shown_brake) * k_pedal, 0, 1)
    shown_speed = clamp(shown_speed + (target_speed - shown_speed) * k_gauge, 0, 1)
    shown_rev = clamp(shown_rev + (target_rev - shown_rev) * k_gauge, 0, 1)

    if pedal_throttle then pedal_throttle:turn(shown_throttle * PEDAL_MAX_DEG) end
    if pedal_brake then pedal_brake:turn(shown_brake * PEDAL_MAX_DEG) end
    if needle_speed then needle_speed:turn(shown_speed * GAUGE_MAX_DEG) end
    if needle_rev then needle_rev:turn(shown_rev * GAUGE_MAX_DEG) end
end
