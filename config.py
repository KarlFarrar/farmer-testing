# Change these settings, stop the running script, then run main again.
ACTIVITY = "mining"
FARM_PRESET = "balanced"
MINING_PRESET = "coal"

PUMPKINS_ENABLED = True
SUNFLOWERS_ENABLED = True
SUPPORT_INPUTS = True

# Explicit startup reset: removes crops and restores the surface/world.
# Set True when returning from an underground run, then run main.
RESET_WORLD_ON_START = False

# Patterns repeat over the remaining tiles, not fixed columns.
FARM_PRESETS = {
    "balanced": {"pattern": ["grass", "wood", "carrot", "carrot"],
                 "pumpkin_divisor": 2, "sunflower_divisor": 3},
    "grass": {"pattern": ["grass"]},
    "wood": {"pattern": ["wood"]},
    "carrots": {"pattern": ["grass", "wood", "carrot", "carrot", "carrot", "carrot"],
                "focus": "carrot"},
    "pumpkins": {"pattern": ["grass", "wood", "carrot", "carrot"],
                 "focus": "pumpkin"},
    "power": {"pattern": ["grass", "wood", "carrot", "carrot"],
              "focus": "sunflower"}
}

SUPPORT_BORDER = 2
MAX_SUNFLOWER_HARVESTS_PER_PASS = 6
REPORT_EVERY_PASSES = 0

WATER_ENABLED = True
WATER_RESERVE = 0
FERTILIZER_ENABLED = False
FERTILIZER_RESERVE = 0
RESOURCE_RESERVES = {Items.Hay: 0, Items.Wood: 0, Items.Carrot: 0}
PROTECT_PUMPKIN_INPUTS = True

CROPS = {
    "grass": {"entity": Entities.Grass, "ground": Grounds.Grassland,
              "water": 0.25, "fertilize": False},
    "wood": {"entity": Entities.Bush, "ground": Grounds.Grassland,
             "water": 0.25, "fertilize": False},
    "carrot": {"entity": Entities.Carrot, "ground": Grounds.Soil,
               "water": 0.5, "fertilize": False},
    "pumpkin": {"entity": Entities.Pumpkin, "ground": Grounds.Soil,
                "water": 0.5, "fertilize": False},
    "sunflower": {"entity": Entities.Sunflower, "ground": Grounds.Soil,
                  "water": 0.5, "fertilize": False}
}

# Build reverse lookup once, so adding an ordinary crop only needs a CROPS entry.
ENTITY_CROPS = {Entities.Tree: "wood"}
crop_names = list(CROPS)
crop_index = 0
while crop_index < len(crop_names):
    crop_name = crop_names[crop_index]
    ENTITY_CROPS[CROPS[crop_name]["entity"]] = crop_name
    crop_index = crop_index + 1

# Mining presets: blocks, coal, iron, rice, bamboo, petrified_pumpkins.
# Each mining world is reset before excavation. Selecting mining authorizes
# that reset; do not select it while preserving a growing farm.
MINING_SWEEPS_PER_WORLD = 4
MINING_DIG_ATTEMPTS = 64
# 0 repeats worlds indefinitely; a positive value finishes after that many.
MINING_WORLDS = 1

# Coal and iron use spaced shafts plus visible ore detection.
COAL_MAX_DEPTH = 16
IRON_ROCK_LAYERS = 16
IRON_MAX_DEPTH = 64
MINING_MAX_EMPTY_WORLDS = 3
MINING_REPORT_WORLDS = True

# Shaft spacing is approximate; starts are spread around the wrapping field.
MINING_SHAFT_SPACING = 3
# 0 searches every spaced start; positive values cap starts per world.
MINING_MAX_SHAFTS_PER_WORLD = 0
MINING_SHAFT_ACTIONS = 256

# Underground crop strategies. Growth polling does not require Timing.
RICE_MAX_DEPTH = 64
RICE_CYCLES_PER_WORLD = 3
RICE_MAX_PASSES = 120
BAMBOO_HARVESTS_PER_PLANT = 3
BAMBOO_MAX_PASSES = 300
BAMBOO_RICE_RESERVE = 0
UNDERGROUND_GROWTH_WAIT_FLIPS = 1
PETRIFIED_MAX_DEPTH = 256
PETRIFIED_SHAFT_ACTIONS = 512

# Optional iron guidance. Each prospect_iron() call costs one coal.
IRON_USE_PROSPECTING = True
IRON_COAL_RESERVE = 10
IRON_PROSPECTS_PER_WORLD = 64
# After an inconclusive probe, inspect this many deeper blocks before probing again.
IRON_BLIND_DIGS = 8

# Multi-resource expedition settings.
MINE_COLLECT = {"coal": True, "iron": True, "quartz": True,
                "petrified_pumpkins": True, "mushrooms": True}
MINE_MAX_DEPTH = 256
MINE_MAX_ACTIONS = 0  # 0 means no overall action cap
MINE_IRON_PROBE_DEPTH = 16

# Full-field exposed-ore surveys; incomplete surveys stop the expedition.
MINE_SURVEY_INTERVAL = 10
MINE_SURVEY_MAX_PASSES = 0  # 0 means repeat until a clear pass
MINE_SURVEY_MAX_ACTIONS = 0  # 0 means no per-survey action cap
