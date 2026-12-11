-- Recipes, built in yi_railway's locomotive / wagon workshops
local recipes = {}

local function add(name, category, time, ingredients)
  table.insert(recipes, {
    type = "recipe",
    name = name,
    enabled = false,
    energy_required = time,
    categories = { category },
    ingredients = ingredients,
    results = { { type = "item", name = name, amount = 1 } },
  })
end

local function frame(name, amount)
  return { type = "item", name = name, amount = amount }
end

-- steam tier
add("cn_qj", "yir_rc_wsl", 15, {
  frame("yir_frame_loco_steam", 1), frame("yir_radsatz_locos", 2), frame("steel-plate", 30),
})
add("cn_js", "yir_rc_wsl", 12, {
  frame("yir_frame_loco_steam", 1), frame("yir_radsatz_locos", 2), frame("steel-plate", 20),
})
add("cn_tender", "yir_rc_wsw", 6, {
  frame("yir_frame_waggon", 1), frame("yir_radsatz_waggon", 1), frame("steel-plate", 10),
})

-- diesel tier
add("cn_df4b", "yir_rc_wsl", 15, {
  frame("yir_frame_loco_diesel", 1), frame("yir_radsatz_locos", 2), frame("steel-plate", 25),
})
add("cn_df4d", "yir_rc_wsl", 18, {
  frame("yir_frame_loco_diesel", 1), frame("yir_radsatz_locos", 2), frame("steel-plate", 30),
})
add("cn_df5", "yir_rc_wsl", 10, {
  frame("yir_frame_loco_diesel", 1), frame("yir_radsatz_locos", 2), frame("steel-plate", 15),
})
add("cn_df8b", "yir_rc_wsl", 20, {
  frame("yir_frame_loco_diesel", 1), frame("yir_radsatz_locos", 3), frame("steel-plate", 40),
})
add("cn_df11g", "yir_rc_wsl", 25, {
  frame("yir_frame_loco_diesel", 1), frame("yir_radsatz_locos", 3), frame("steel-plate", 45),
})

-- electric tier
add("cn_ss3", "yir_rc_wsl", 20, {
  frame("yir_frame_loco_future", 1), frame("yir_radsatz_locos", 2), frame("steel-plate", 35),
})
add("cn_ss4g", "yir_rc_wsl", 25, {
  frame("yir_frame_loco_future", 1), frame("yir_radsatz_locos", 3), frame("steel-plate", 50),
})
add("cn_ss9g", "yir_rc_wsl", 22, {
  frame("yir_frame_loco_future", 1), frame("yir_radsatz_locos", 2), frame("steel-plate", 40),
})
add("cn_hxd1", "yir_rc_wsl", 30, {
  frame("yir_frame_loco_future", 1), frame("yir_radsatz_locos", 3),
  frame("steel-plate", 60), frame("advanced-circuit", 10),
})
add("cn_hxd3", "yir_rc_wsl", 28, {
  frame("yir_frame_loco_future", 1), frame("yir_radsatz_locos", 2),
  frame("steel-plate", 50), frame("advanced-circuit", 10),
})
add("cn_hxd3d", "yir_rc_wsl", 28, {
  frame("yir_frame_loco_future", 1), frame("yir_radsatz_locos", 2),
  frame("steel-plate", 50), frame("advanced-circuit", 10),
})

-- wagons
add("cn_c64k", "yir_rc_wsw", 8, {
  frame("yir_frame_waggon", 1), frame("yir_radsatz_waggon", 1), frame("steel-plate", 10),
})
add("cn_p70", "yir_rc_wsw", 10, {
  frame("yir_frame_waggon", 1), frame("yir_radsatz_waggon", 1), frame("steel-plate", 15),
})
add("cn_nx70", "yir_rc_wsw", 9, {
  frame("yir_frame_waggon", 1), frame("yir_radsatz_waggon", 1), frame("steel-plate", 12),
})
add("cn_g70", "yir_rc_wsw", 12, {
  frame("yir_frame_waggon", 1), frame("yir_radsatz_waggon", 1), frame("steel-plate", 20),
})
add("cn_g70b", "yir_rc_wsw", 14, {
  frame("yir_frame_waggon", 1), frame("yir_radsatz_waggon", 1), frame("steel-plate", 25),
})

data:extend(recipes)
