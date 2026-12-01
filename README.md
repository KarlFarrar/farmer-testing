# Scalable farming and starter mining


## Install
Create/replace the eleven in-game files listed below in the same folder.
The downloadable filenames end in .py; in-game imports omit the extension.
Run main only. Stop the previous script before changing settings.

main                 Chooses the farm or mining activity.
config               Presets, crop registry, reserves, and input policies.
resources            Shared affordability checks and reserve arithmetic.
farm                 Coordinates farming passes and gathers diagnostic counts.
farm_layout          Builds a stable coordinate-to-crop plan.
farm_navigation      Surface movement.
crop_care            Ordinary crop planting, watering, fertilizer, and conversion.
pumpkin_strategy     Repairs and harvests the planned pumpkin square.
sunflower_strategy   Tracks and chooses maximum-petal sunflower harvests.
mining               First-unlock block excavation activity.
mining_navigation    Bounded underground movement.

## Replacing the old set
The previous layout, navigation, crops, watering, and pumpkins modules are no
longer imported by this version. You can archive them. Replace main, config,
resources, and farm with these new versions. Do not mix code from the old set.

## Quick start
ACTIVITY = "farm"
FARM_PRESET = "balanced"
PUMPKINS_ENABLED = True
SUNFLOWERS_ENABLED = True
SUPPORT_INPUTS = True

Run main. Default balanced allocation on 6x6:
12 sunflowers in the rightmost two columns; a bottom-left 3x3 pumpkin patch;
4 grass, 4 wood, and 7 carrot tiles in the remaining area.
Supporting patterns repeat over remaining tiles, not fixed whole columns.

## Farm presets
balanced: supporting crops, square pumpkins, and sunflowers.
grass / wood: the entire field produces that resource.
carrots: supporting crops plus predominantly carrots.
pumpkins: large square pumpkins plus supporting crops.
power: large sunflower area plus supporting crops.
SUPPORT_INPUTS = False makes carrots, pumpkins, or power use the whole field.
Those whole-field presets spend stockpiles and cannot replenish their own inputs.
Only balanced and power allocate sunflowers; other presets use existing Power.

## Stable layouts and costs
Geometry is built once at startup and rebuilt between passes if field size
changes. A size change during a pass stops the program; restart main.
Configuration changes require a restart. Inventory changes do not rearrange
the field. Presets remain manual; no automatic production scheduler is included.
Planting costs are cached per entity for one pass, then refreshed next pass.
The shared resources module does not import farming or mining modules.
farm calculates its reserve policy and passes it to the common helpers.
Sunflowers can preserve ingredients for one planned pumpkin patch planting.
This buffer does not guarantee every future dead-pumpkin replacement.

## Growth inputs
CROPS contains each crop's entity, ground, water target, and fertilizer flag.
Water targets are starting settings, not measured optimal values.
Fertilizer is off globally and per crop. To use it, enable FERTILIZER_ENABLED
and the chosen crop's "fertilize" flag. One fertilizer is used per care call.
It removes two seconds of remaining growth, but infects the plant: half the
ordinary harvest becomes Weird Substance. Infection curing is not automated.
RESOURCE_RESERVES protects inventory from planting. WATER_RESERVE and
FERTILIZER_RESERVE control the separate care inputs.

## Special crop strategies
Pumpkins stay in place until every planned pumpkin tile was observed ready.
Sunflower records include all existing flowers, including immature ones and
flowers left outside the new layout during a preset change.
The strategy selects a mature current maximum. Replanting updates the recorded
petals before choosing another harvest. Below ten existing sunflowers the
bonus is unavailable, but ordinary harvests still proceed.
MAX_SUNFLOWER_HARVESTS_PER_PASS bounds harvesting travel after each scan.

## Adding an ordinary crop
If a future crop truly follows ordinary plant/wait/harvest behavior, add its
entry to CROPS and its string key to a preset's pattern. The reverse entity
lookup is generated automatically. Trees retain a special spacing helper.
If a crop needs sorting, a multi-tile harvest rule, a route, or a puzzle solver,
give it a strategy module and coordinate it from farm instead of putting the
rule in generic crop care. Geometry belongs in farm_layout.

## Mining - starter blocks only
ACTIVITY = "mining"
MINING_PRESET = "blocks"
MINING_WORLDS = 1

Mining must be unlocked. Selecting mining resets the world and removes the
existing farm before each mining world. The starter changes to a normal hat,
calls clear(), equips the mining hat, then excavates a bounded number of
serpentine sweeps, attempting one successful dig at each coordinate per sweep.
Default: four sweeps through one world. MINING_WORLDS = 0 repeats worlds.
Movement and digging failures stop instead of spinning indefinitely.
Underground Senses, if unlocked, enables a bedrock check. Otherwise the
dig-attempt limit still bounds failed digging. No extra drones are used.

This starter collects ordinary blocks. It is not an optimized mining solver,
does not preserve cave-in ore, and does not locate coal, iron, quartz, or
solve underground puzzles. Add separate mining strategies as those unlock.
Mining is synchronous: farming is not running while the mining activity runs.

## Returning to farming
Stop main. Set ACTIVITY = "farm" and RESET_WORLD_ON_START = True, then run main.
This deliberately clears the underground world and returns to surface work.
Set RESET_WORLD_ON_START = False before later normal farming restarts if you
want to preserve growing crops. With Underground Senses, farming refuses to
run at a nonzero depth without a startup reset.

## Diagnostics
REPORT_EVERY_PASSES = 10 prints occasional per-pass planting failure, water,
fertilizer, and sunflower harvest counts. Zero disables reporting.
These counters identify possible bottlenecks; they are not throughput benchmarks.

## Validation
Offline checks passed for 96 size/preset/support combinations; stable plans;
a complete farm pass; planting reserves and per-pass cost caching; maximum
sunflower selection after replanting; preset-transition sunflower tracking;
dead pumpkin replacement; watering; failed movement; and bounded mining.
The code uses functions, dictionaries, lists, and while loops; no classes,
for loops, comprehensions, external libraries, or extra drones are required.
Checks use simulated APIs and Python-compatible syntax. This code has not
been executed in the actual game or its mining world.

## Reference sources
Exported game docs for sunflower, fertilizer, and costs:
https://github.com/ComlanGiovanni/The-Farmer-Was-Replaced/tree/main/Doc/EN/docs/unlocks
Current public mining example used to verify API names and reset sequence:
https://github.com/Semy0nBu/the-farmer-was-replaced/blob/main/scripts/dlc/blocks.py
https://github.com/Semy0nBu/the-farmer-was-replaced/blob/main/scripts/dlc/dlc_common.py

Run the offline checks from the repository root:

```powershell
python tests/offline_checks.py
```

These checks simulate game APIs; they do not execute the actual game.
