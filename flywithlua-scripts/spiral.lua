local SP_TARGET  = 12
local SP_KP      = 0.04
local SP_MAX     = 0.3
local SP_RELEASE = 0.5

local SEL = "sim/test/test_float"
local sp_active = false

local function sp_finish()
    set("sim/joystick/yoke_pitch_ratio", 0)
    set("sim/joystick/yoke_roll_ratio", 0)
    set("sim/joystick/yoke_heading_ratio", 0)
    set("sim/operation/override/override_joystick", 0)
    sp_active = false
    set(SEL, 0)
end

function spiral_update()
local sel = math.floor(get(SEL) + 0.5)

if not sp_active then
    if sel ~= 2 then return end
        set("sim/operation/override/override_joystick", 1)
        sp_active = true
        return
    end

    if sel == 0 then
        sp_finish()
        return
    end

    local phi = get("sim/flightmodel/position/phi")
    local err = SP_TARGET - phi

    set("sim/joystick/yoke_roll_ratio",
        math.max(-SP_MAX, math.min(SP_MAX, SP_KP * err)))
    set("sim/joystick/yoke_pitch_ratio", 0)
    set("sim/joystick/yoke_heading_ratio", 0)

    if math.abs(err) <= SP_RELEASE then
        sp_finish()
    end
end

do_every_frame("spiral_update()")
