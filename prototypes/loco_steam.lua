-- Steam locomotives: QJ (前进) and JS (建设). Burn yi_railway coke ("chemical").
local common = require("prototypes.common")

data:extend({
  common.locomotive({
    name = "cn_qj",
    health = 1200,
    weight = 2500,
    speed = 0.37,          -- ~80 km/h
    power = "800kW",
    fuel = "chemical",
    effectivity = 0.75,
    fuel_slots = 3,
    smoke = "yir_loco_smoke_dark",
    smoke_frequency = 200,
    smoke_height = 3,
    light = 0.6,
  }),
  common.locomotive({
    name = "cn_js",
    health = 1000,
    weight = 2000,
    speed = 0.39,          -- ~85 km/h
    power = "650kW",
    fuel = "chemical",
    effectivity = 0.75,
    fuel_slots = 2,
    smoke = "yir_loco_smoke_dark",
    smoke_frequency = 200,
    smoke_height = 3,
    light = 0.6,
  }),
})
