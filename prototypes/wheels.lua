-- Bogie sprites (`wheels`) for every cn_railway vehicle.
--
-- Rolling stock draws its `wheels` sprite at both joints, rotated with the rail
-- under the joint and pitched on ramps, so the bogies follow curves and slopes
-- instead of being baked into the body sheet.  Sheet sizes and the per-vehicle
-- joint geometry come from prototypes/bogie_sprites.lua (generated).

local sprites = require("prototypes.bogie_sprites")

local function sprite(file, w, h, rows, shift, directions)
  return {
    filename = "__cn_railway__/graphics/" .. file .. ".png",
    direction_count = directions,
    line_length = 8,
    lines_per_file = rows,
    width = w,
    height = h,
    scale = 0.5,
    shift = shift,
    usage = "train",
  }
end

local attached = 0
for name, v in pairs(sprites.vehicles) do
  local proto = data.raw[v.type] and data.raw[v.type][name]
  local b = sprites.bogies[v.bogie]
  if proto and b then
    proto.wheels = {
      rotated = sprite("cn_wheels_" .. v.bogie .. "_sheet", b.frame[1], b.frame[2],
                       b.directions / 8, b.shift, b.directions),
      slope_angle_between_frames = 1.25,
      sloped = sprite("cn_wheels_" .. v.bogie .. "_sloped", b.slopeFrame[1], b.slopeFrame[2],
                      b.slopeRows, b.slopeShift, 8 * b.slopeRows),
    }
    proto.joint_distance = v.joint
    proto.connection_distance = v.conn
    attached = attached + 1
  end
end

log("[cn_railway] bogie sprites attached to " .. attached .. " vehicles")
