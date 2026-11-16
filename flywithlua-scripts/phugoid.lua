local PH_TARGET   = 8
local PH_IAS_DROP = 5
local PH_KP       = 0.05
local PH_MAX      = 0.4

local SEL = "sim/test/test_float"
local ph_active, ph_ias_start = false, 0

local function ph_finish()
    set("sim/joystick/yoke_pitch_ratio", 0)
    set("sim/joystick/yoke_roll_ratio", 0)
    set("sim/joystick/yoke_heading_ratio", 0)
    set("sim/operation/override/override_joystick", 0)
    ph_active = false
    set(SEL, 0)
end

function phugoid_update()
    local sel = math.floor(get(SEL) + 0.5)
    if not ph_active then
        if sel ~= 1 then
            return
        end
        ph_ias_start = get("sim/flightmodel/position/indicated_airspeed")
        set("sim/operation/override/override_joystick", 1)
        ph_active = true
        return
    end

    if sel == 0 then
        ph_finish("Phugoid: aborted")
        return
    end

    local theta = get("sim/flightmodel/position/theta")
    local ias   = get("sim/flightmodel/position/indicated_airspeed")

    set("sim/joystick/yoke_pitch_ratio",
        math.max(0, math.min(PH_MAX, PH_KP * (PH_TARGET - theta))))
    set("sim/joystick/yoke_roll_ratio", 0)
    set("sim/joystick/yoke_heading_ratio", 0)

    if theta >= PH_TARGET or (PH_IAS_DROP > 0 and ias <= ph_ias_start - PH_IAS_DROP) then
        ph_finish()
    end
end

do_every_frame("phugoid_update()")
