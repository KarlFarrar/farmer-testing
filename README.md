# Scalable farming and starter mining


## Install
Create/replace the twenty-two in-game files listed below in the same folder.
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
mining               Dispatches block, coal, and iron mining activities.
mining_common        Shared world resets and depth-aware excavation.
coal_strategy        Shallow shaft search and visible coal detection.
iron_strategy        Shaft search with optional coal-budgeted prospecting.
under_crop_common  Batch affordability, clay exposure, and bounded growth waits.
rice_strategy        Rice batches on successive clay terraces.
bamboo_strategy      Access lanes, fruit plucking, and retained-stem harvesting.
pet_pumpkin_strategy  Deep fossil shafts yielding ordinary pumpkins.
mining_navigation    Bounded underground movement.
mine_expedition      Shared multi-resource expedition.
mine_survey          Repeated full-field exposed-ore surveys.
quartz_strategy      Quartz eligibility for expedition collection.
mushroom_strategy    Safe matching-pair mushroom handoff.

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

## Multi-resource expedition

Install `mine_expedition`, `mine_survey`, `quartz_strategy`, and `mushroom_strategy`, and update `config` and `mining`.
Select `ACTIVITY = "mining"`, `MINING_PRESET = "expedition"`, then run `main`.
The first action resets the world, clearing the existing farm. Existing
single-resource presets remain available.

```python
MINE_COLLECT = {"coal": True, "iron": True, "quartz": True,
                "petrified_pumpkins": True, "mushrooms": True}
MINE_MAX_DEPTH = 256
MINE_MAX_ACTIONS = 0  # no overall cap
MINE_IRON_PROBE_DEPTH = 16
```

The expedition descends spaced shafts, digging enabled unlocked ore underfoot
and diverting to visible neighboring ore. Iron prospecting uses the existing
coal reserve, call limit, and blind-dig settings. Low coal or disabled/locked
prospecting falls back to normal digging. Reports include gross gains by type
and coal used, so mined coal is not hidden by prospecting costs. Expedition
uses conservative navigation charges against its action limit; reported digs
are actual successful digs.

Every `MINE_SURVEY_INTERVAL` depth units (default 10), the expedition visits
all coordinates, digs enabled exposed ore below the depth limit, and repeats
full passes until a pass finds no eligible ore. Each scan uses the actual ground
and depth at each coordinate, so uneven exposed terrain is supported. It does
not excavate ordinary ground or chase buried deposits during the survey. A
completed wrapping pass returns to its starting coordinate; the expedition
then resumes descent. Checkpoints are shared across the world, so returning to a
shallower shaft does not repeat already completed depth checkpoints.

```python
MINE_SURVEY_INTERVAL = 10
MINE_SURVEY_MAX_PASSES = 0  # continue until a clear pass
MINE_SURVEY_MAX_ACTIONS = 0  # no survey cap
MINE_MAX_ACTIONS = 0  # no overall cap
```

Zero disables the corresponding pass or action limit. Set a positive value to
cap it explicitly. A full pass requires `size * (size + 1)` moves, plus one dig per collected
block. A second clear pass is required to establish that no eligible exposed
ore remains. If survey or overall action limits, or the survey pass limit, are
reached before that clear pass, the expedition stops and reports an incomplete
survey without resetting the world. A mushroom encounter also stops the entire
expedition and preserves the layer after the existing one-pair handler. Disabled
or locked ores and ores at or below the maximum depth are excluded from the clear
pass; cave-ins can still destroy adjacent resources. These limits are defaults
to tune and do not establish optimal throughput.

The quartz strategy governs visible-quartz eligibility, and the mushroom strategy
handles the mushroom encounter. On a mushroom tile it tries one directly
pushable adjacent lower matching pair,
then ends the run without resetting, allowing the player to inspect the layer.
It does not search or solve a complete mushroom stratum. Quartz is collected
when visible but quartz distance prospecting is not implemented in this version.
Disabled or locked ore underfoot ends the current shaft; nearby ore may still be
lost to game cave-ins. The scan does not guarantee recovery of entire deposits.
Rice and bamboo remain separate presets.

Run `python tests/expedition_checks.py` for simulated mixed-ore, routing,
resource guards, mushroom handoff, and coal accounting checks. Simulations do
not establish in-game performance or accurately model every cave-in.

## Mining: targeted shafts for coal and iron

```python
ACTIVITY = "mining"
MINING_PRESET = "coal"  # or "iron" / "blocks"
MINING_WORLDS = 1      # 0 repeats, subject to failure/empty-world limits
```

Coal and iron now dig at spaced shaft starts instead of excavating every tile
at each depth. Before digging ordinary ground, they inspect the four adjacent
tiles and move toward visible target ore. Ore underfoot is dug immediately.
This prioritizes finding ore with fewer excavation operations over recovering
every ore block in a world. Deep shafts can lose neighboring ore to cave-ins.
There is no claim of optimal yield per minute; compare actual inventory gains
and run time in your game. World reports include successful dig counts.

Selecting mining still resets the existing farm before each world. Unlock
checks happen before the reset. No Timing or extra drones are required.
Iron uses Prospecting when enabled and unlocked, with a basic-search fallback. The default remains coal, one finite world.

- `coal_strategy`: searches shallow shafts to `COAL_MAX_DEPTH = 16`, stopping
  when the current shaft reaches Clay or Rock. Visible ore is considered before
  stopping at those seam boundaries, subject to the absolute depth cap.
- `iron_strategy`: drills toward rock, detects visible iron, and follows it.
  Once Rock or Iron is encountered, that shaft gets at most another
  `IRON_ROCK_LAYERS = 16` vertical depth, within `IRON_MAX_DEPTH = 64` overall.
- `mining_common`: shared shaft search, state tracking, reset/dig helpers, and
  the existing layer traversal used by the blocks preset.

Shaft controls in `config`:

```python
MINING_SHAFT_SPACING = 3
MINING_MAX_SHAFTS_PER_WORLD = 0  # all spaced starts; positive values cap them
MINING_SHAFT_ACTIONS = 256      # per shaft, counting digs and ore-following moves
```

On 6x6 with spacing 3, the starts are (0,0), (3,0), (3,3), and (0,3).
Starts adapt to larger fields and avoid placing a shaft nearly adjacent to the
first shaft across the wrapping edge. Smaller spacing searches more locations
and spends more excavation effort. The visited-state dictionary prevents
re-entering already explored ore states during the same world.

Depth and action budgets bound searches. Bedrock ends the current shaft;
failed movement, failed digging, a successful dig with no depth progress, or a
field-size change stop the run with a reason. An iron world that never reaches
rock fails explicitly. Failed reports preserve the ore collected so far.
`MINING_MAX_EMPTY_WORLDS = 3` bounds repeated worlds with no target gain.

The blocks preset retains its old layer traversal. Coal and fossil searches
do not consume coal for prospecting. Terrain repair and deeper mining puzzles
are outside these strategies.

## Iron Prospecting

Update `iron_strategy`, `config`, and `mining` in the game. No new game module
is needed. Select `MINING_PRESET = "iron"` and run `main`; the currently selected
preset has not been changed automatically.

```python
IRON_USE_PROSPECTING = True
IRON_COAL_RESERVE = 10
IRON_PROSPECTS_PER_WORLD = 64
IRON_BLIND_DIGS = 8
```

After reaching rock, iron underfoot and visible neighboring ore take priority.
Otherwise, `prospect_iron()` is called once and its returned direction is stored
and followed. Each call costs one coal. `None` can mean the drone is directly
above buried ore, no ore is in range, or insufficient coal. The search therefore
inspects up to `IRON_BLIND_DIGS` deeper blocks before another paid probe,
checking for visible iron after every dig. Collecting iron ends that cooldown.

The coal reserve is the larger of `IRON_COAL_RESERVE` and an optional shared
`RESOURCE_RESERVES[Items.Coal]`. The prospect count budget is shared by all
shafts in the world. Low coal or an exhausted budget falls back to ordinary
shaft searching; it does not automatically clear the world or run coal mining.
Locked or disabled Prospecting uses the previous iron strategy. Zero as the
prospect count disables paid calls. World reports show actual calls and coal
spent, separately from coal collected during descent.

Depth and per-shaft action limits remain enforced; prospect calls count toward
the action limit too. No more than one paid call is made per guidance decision.
These are configurable starting policies, not measured optimum settings.

Reference: [exported in-game Iron Prospecting guide](https://github.com/ChristopheCVB/TheFarmerWasReplacedDocs/blob/main/guides/unlocks/prospecting.md).

Run `python tests/iron_checks.py` for offline tests covering guidance, `None`,
coal reserves, shared spending budgets, fallback, and failure handling. These
simulations do not establish actual in-game throughput.

## Rice, bamboo, and petrified pumpkins

Four new game files must be installed alongside the existing modules:
`under_crop_common`, `rice_strategy`, `bamboo_strategy`, and
`pet_pumpkin_strategy`. Update `mining`, `mining_common`, and `config`
as well. The current selected preset is preserved.

```python
ACTIVITY = "mining"
MINING_PRESET = "rice"  # or "bamboo" / "petrified_pumpkins"
MINING_WORLDS = 1
```

Rice exposes clay across the field before planting any rice. Excavation and
growth are separate phases so later digging does not destroy a growing batch.
After harvesting the whole batch, the next cycle digs the dry terraces to
expose more clay. It stops when the clay runs out or the configured cycle
budget is reached. Rice is planted directly on clay; no tilling, watering, or
fertilizer is applied. Grow and stockpile the hay required by the current
`get_cost(Entities.Rice)` first. Each planting batch is checked against costs
and reserves before planting begins.

```python
RICE_MAX_DEPTH = 64
RICE_CYCLES_PER_WORLD = 3
RICE_MAX_PASSES = 120
```

Bamboo uses surface soil; its mining-tree placement does not require digging
underground. On 6x6 it plants 18 tiles in odd-numbered rows, with the southern
even-numbered rows kept clear as access lanes. It checks that enough rice is
available for the entire layout before resetting the world. The recipe is
read with `get_cost`, including your resource reserves and optional additional
`BAMBOO_RICE_RESERVE`. Run the rice preset first if this check fails.

The drone leaves each new plant so it can grow, enters at the measured fruit
height to pluck fruit, and harvests a mature column at hover height 1 to retain
its stem. It repeats the fruit/regrowth process without replanting during the
batch. Planting, digging, and harvesting reset hover, so travel restores the
required height explicitly. No ground-level entry is used for routine harvests.

```python
BAMBOO_HARVESTS_PER_PLANT = 3
BAMBOO_MAX_PASSES = 300
BAMBOO_RICE_RESERVE = 0
UNDERGROUND_GROWTH_WAIT_FLIPS = 1
```

Growth polling does not require Timing. One `do_a_flip()` between unfinished
passes gives plants time to grow. Both crops have pass limits: if those limits
expire, the strategy stops with plants in place instead of waiting forever.
The pass budgets are configurable, not guarantees about every upgrade level.
Bamboo requires at least 2x2 for this access-lane layout. Repeating mining worlds
resets the retained stems after each configured bamboo harvest batch; increase
`BAMBOO_HARVESTS_PER_PLANT` and the pass budget to amortize rice over more cycles.

Petrified pumpkins are dug, not planted. The preset searches deep spaced shafts
and follows neighboring fossil blocks through the existing ore-search helper.
Its gains are measured in ordinary `Items.Pumpkin`. Fossils are randomly placed;
a bounded search can find none, and shafts do not guarantee recovery of entire
3x3x3 or 5x5x5 deposits before cave-ins.

```python
PETRIFIED_MAX_DEPTH = 256
PETRIFIED_SHAFT_ACTIONS = 512
```

The larger action budget applies only to fossil searches. Coal and iron keep
their existing depth and action settings. No Jump, Timing, extra drones, or
Prospecting is required. Selected-resource research is checked before resets.

Mechanics were verified against exported in-game guides:
[rice](https://github.com/ChristopheCVB/TheFarmerWasReplacedDocs/blob/main/guides/unlocks/rice.md),
[bamboo](https://github.com/ChristopheCVB/TheFarmerWasReplacedDocs/blob/main/guides/unlocks/bamboo.md),
and [petrified pumpkins](https://github.com/ChristopheCVB/TheFarmerWasReplacedDocs/blob/main/guides/unlocks/petrified_pumpkins.md).

Run the additional offline checks:

```powershell
python tests/under_crop_checks.py
```

These cover clay exhaustion, excavation-before-planting, resource shortages,
fruit plucking, partial bamboo harvests and retained stems, access lanes at
multiple field sizes, growth limits, fossil yields, and research guards.
The models do not reproduce all live-game physics or prove optimal throughput.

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

Run the new depth-aware mining checks as well:

```powershell
python tests/mining_checks.py
```

These are offline simulations, not execution in the game. Current mining API
names were checked against the
public source examples:

- https://github.com/Semy0nBu/the-farmer-was-replaced/blob/main/scripts/dlc/coal.py
- https://github.com/Semy0nBu/the-farmer-was-replaced/blob/main/scripts/dlc/iron.py

Shaft checks compare digs to first collection against the old full-layer
algorithm in a fixed offline terrain model. They also exercise neighboring
ore detection, depth/action limits, stale-state suppression, empty worlds,
unlock guards, and existing block/farming behavior. Simulated excavation
counts do not establish actual in-game speed or ore yield.
