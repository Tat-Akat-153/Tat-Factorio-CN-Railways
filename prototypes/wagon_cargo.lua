-- Freight wagons: tender, C64K gondola, P70 boxcar, NX70 flat.
local common = require("prototypes.common")

data:extend({
  common.cargo_wagon({
    name = "cn_tender",   -- coal tender for QJ / JS, short 5.4 tile slot
    health = 500,
    weight = 700,
    inventory = 10,
    collision = { { -0.6, -1.7 }, { 0.6, 1.7 } },
    selection = { { -1.0, -2.2 }, { 1, 2.2 } },
    connection = 3.6,
    joint = 1.8,
    braking = 1,
    friction = 0.3,
  }),
  common.cargo_wagon({
    name = "cn_c64k",
    health = 600,
    weight = 1000,
    inventory = 30,
  }),
  common.cargo_wagon({
    name = "cn_p70",
    health = 650,
    weight = 1100,
    inventory = 40,
  }),
  common.cargo_wagon({
    name = "cn_nx70",
    health = 700,
    weight = 900,
    inventory = 35,
    friction = 0.45,
    air = 0.012,
  }),
})
