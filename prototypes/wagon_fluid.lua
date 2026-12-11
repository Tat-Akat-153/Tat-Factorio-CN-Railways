-- Tank wagons: G70 and G70B.
local common = require("prototypes.common")

data:extend({
  common.fluid_wagon({
    name = "cn_g70",
    health = 600,
    weight = 1100,
    capacity = 50000,
  }),
  common.fluid_wagon({
    name = "cn_g70b",
    health = 800,
    weight = 1200,
    capacity = 50000,
    friction = 0.55,
  }),
})
