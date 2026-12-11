-- Shared prototype builders for cn_railway

local M = {}

local function resistances()
  return {
    { type = "fire", decrease = 15, percent = 50 },
    { type = "physical", decrease = 15, percent = 30 },
    { type = "impact", decrease = 50, percent = 60 },
    { type = "explosion", decrease = 15, percent = 30 },
    { type = "acid", decrease = 10, percent = 20 },
  }
end

local function front_light(intensity)
  local function one(shift)
    return {
      type = "oriented",
      minimum_darkness = 0.3,
      picture = {
        filename = "__core__/graphics/light-cone.png",
        priority = "medium",
        scale = 2,
        width = 200,
        height = 200,
      },
      shift = shift,
      size = 2,
      intensity = intensity,
    }
  end
  return { one({ -0.6, -16 }), one({ 0.6, -16 }) }
end

function M.icon(name)
  return "__cn_railway__/graphics/icons/" .. name .. "_icon.png"
end

function M.locomotive(spec)
  return {
    type = "locomotive",
    name = spec.name,
    icon = M.icon(spec.name),
    icon_size = 64,
    max_health = spec.health,
    collision_box = spec.collision or { { -0.6, -2.6 }, { 0.6, 2.6 } },
    selection_box = spec.selection or { { -1, -3 }, { 1, 3 } },
    drawing_box = { { -1, -4 }, { 1, 4 } },
    weight = spec.weight,
    max_speed = spec.speed,
    max_power = spec.power,
    reversing_power_modifier = spec.reverse or 0.6,
    braking_force = spec.braking or 12,
    friction_force = spec.friction or 0.003,
    air_resistance = spec.air or 0.006,
    vertical_selection_shift = -0.5,
    connection_distance = spec.connection or 3,
    joint_distance = spec.joint or 4,
    energy_per_hit_point = 5,
    resistances = resistances(),
    energy_source = {
      type = "burner",
      fuel_categories = { spec.fuel },
      effectivity = spec.effectivity or 1,
      fuel_inventory_size = spec.fuel_slots or 2,
      smoke = {
        {
          name = spec.smoke or "train-smoke",
          deviation = { 0.3, 0.3 },
          frequency = spec.smoke_frequency or 100,
          position = { 0, 0 },
          starting_frame = 0,
          starting_frame_deviation = 60,
          height = spec.smoke_height or 2,
          height_deviation = 0.5,
          starting_vertical_speed = 0.2,
          starting_vertical_speed_deviation = 0.1,
        },
      },
    },
    front_light = front_light(spec.light or 0.7),
  }
end

local function wagon_base(spec)
  return {
    name = spec.name,
    icon = M.icon(spec.name),
    icon_size = 64,
    max_health = spec.health,
    collision_box = spec.collision or { { -0.6, -2.4 }, { 0.6, 2.4 } },
    selection_box = spec.selection or { { -1.0, -3 }, { 1, 3 } },
    vertical_selection_shift = -0.5,
    weight = spec.weight,
    max_speed = 1.5,
    braking_force = spec.braking or 2,
    friction_force = spec.friction or 0.5,
    air_resistance = spec.air or 0.01,
    connection_distance = spec.connection or 3,
    joint_distance = spec.joint or 4,
    energy_per_hit_point = 5,
  }
end

function M.cargo_wagon(spec)
  local p = wagon_base(spec)
  p.type = "cargo-wagon"
  p.inventory_size = spec.inventory
  return p
end

function M.fluid_wagon(spec)
  local p = wagon_base(spec)
  p.type = "fluid-wagon"
  p.capacity = spec.capacity
  return p
end

return M
