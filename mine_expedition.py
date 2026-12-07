import config
import mining_common
import mining_navigation
import quartz_strategy
import mushroom_strategy
import mine_survey


def enabled(ground):
    if ground == Grounds.Coal:
        return config.MINE_COLLECT["coal"] and num_unlocked(Unlocks.Coal) > 0
    if ground == Grounds.Iron:
        return config.MINE_COLLECT["iron"] and num_unlocked(Unlocks.Iron) > 0
    if ground == Grounds.Quartz:
        return quartz_strategy.is_enabled(ground)
    if ground == Grounds.Petrified_Pumpkin:
        return config.MINE_COLLECT["petrified_pumpkins"] and num_unlocked(Unlocks.Petrified_Pumpkins) > 0
    return False


def neighbor(size, direction):
    x = get_pos_x()
    y = get_pos_y()
    if direction == North:
        y = (y + 1) % size
    elif direction == South:
        y = (y - 1) % size
    elif direction == East:
        x = (x + 1) % size
    else:
        x = (x - 1) % size
    return (x, y, get_pos_z(direction))


def finish(ok, reason, before, budget, stopped):
    gains = {}
    names = ["coal", "iron", "quartz", "petrified_pumpkins", "mushrooms"]
    items = [Items.Coal, Items.Iron, Items.Quartz, Items.Pumpkin, Items.Mushroom]
    total = 0
    i = 0
    while i < len(names):
        gained = num_items(items[i]) - before[items[i]]
        if names[i] == "coal":
            gained = gained + budget["coal_used"]
        if names[i] == "iron":
            gained = gained + budget["iron_used"]
        gains[names[i]] = gained
        if gained > 0:
            total = total + gained
        i = i + 1
    return {"ok": ok, "reason": reason, "gain": total, "gains": gains,
            "digs": budget["digs"], "prospects": budget["iron_probes"],
            "coal_used": budget["coal_used"], "quartz_probes": budget["quartz_probes"],
            "iron_used": budget["iron_used"], "stop_worlds": stopped}


def run_world():
    mining_common.reset_world()
    size = get_world_size()
    items = [Items.Coal, Items.Iron, Items.Quartz, Items.Pumpkin, Items.Mushroom]
    before = {}
    i = 0
    while i < len(items):
        before[items[i]] = num_items(items[i])
        i = i + 1
    budget = {"digs": 0, "coal_used": 0, "iron_used": 0,
              "iron_probes": 0, "quartz_probes": 0, "actions": 0}
    starts = mining_common.shaft_starts(size)
    visited = {}
    directions = [North, East, South, West]
    shaft = 0
    next_survey = config.MINE_SURVEY_INTERVAL
    while shaft < len(starts) and (config.MINE_MAX_ACTIONS == 0 or budget["actions"] < config.MINE_MAX_ACTIONS):
        pos = starts[shaft]
        if config.MINE_MAX_ACTIONS > 0 and budget["actions"] + 2 * size > config.MINE_MAX_ACTIONS:
            break
        if get_world_size() != size or not mining_navigation.go_to(pos[0], pos[1]):
            return finish(False, "Could not reach expedition shaft or field size changed.", before, budget, True)
        # Navigation is bounded by the field size and counted in the trip budget.
        budget["actions"] = budget["actions"] + 2 * size
        blind = 0
        local = 0
        while (config.MINE_MAX_ACTIONS == 0 or budget["actions"] < config.MINE_MAX_ACTIONS) and local < config.MINING_SHAFT_ACTIONS:
            if get_world_size() != size:
                return finish(False, "Field size changed during expedition.", before, budget, True)
            ground = get_ground_type()
            depth = -get_pos_z()
            if ground == Grounds.Mushroom:
                used = mushroom_strategy.match(1)
                budget["actions"] = budget["actions"] + used
                return finish(True, "Mushroom layer reached; expedition stopped to preserve unmatched mushrooms.", before, budget, True)
            if depth >= next_survey:
                survey = mine_survey.scan(size, budget, enabled)
                if not survey["ok"]:
                    return finish(False, survey["reason"], before, budget, True)
                if not survey["complete"]:
                    return finish(True, survey["reason"], before, budget, True)
                # A completed wrapped scan returns to its starting coordinate.
                # Refresh depth and observations: the survey may have changed them.
                visited = {}
                next_survey = next_survey + config.MINE_SURVEY_INTERVAL
                continue
            if ground == Grounds.Bedrock or depth >= config.MINE_MAX_DEPTH:
                break
            visited[(get_pos_x(), get_pos_y(), get_pos_z())] = True
            direction = None
            if not enabled(ground):
                i = 0
                while i < len(directions):
                    candidate = directions[i]
                    target = neighbor(size, candidate)
                    if enabled(get_ground_type(candidate)) and -target[2] < config.MINE_MAX_DEPTH and target not in visited:
                        direction = candidate
                        break
                    i = i + 1
            if direction != None:
                if not move(direction):
                    return finish(False, "Movement toward visible ore failed.", before, budget, True)
                budget["actions"] = budget["actions"] + 1
                local = local + 1
                blind = 0
                continue
            # Use iron guidance only when no visible resource is available.
            if not enabled(ground) and config.IRON_USE_PROSPECTING and config.MINE_COLLECT["iron"] and num_unlocked(Unlocks.Iron) > 0 and num_unlocked(Unlocks.Prospecting) > 0 and depth >= config.MINE_IRON_PROBE_DEPTH and blind == 0:
                floor = config.IRON_COAL_RESERVE
                if Items.Coal in config.RESOURCE_RESERVES and config.RESOURCE_RESERVES[Items.Coal] > floor:
                    floor = config.RESOURCE_RESERVES[Items.Coal]
                if budget["iron_probes"] < config.IRON_PROSPECTS_PER_WORLD and num_items(Items.Coal) >= floor + 1 and (config.MINE_MAX_ACTIONS == 0 or budget["actions"] + 1 < config.MINE_MAX_ACTIONS) and local + 1 < config.MINING_SHAFT_ACTIONS:
                    old = num_items(Items.Coal)
                    direction = prospect_iron()
                    budget["coal_used"] = budget["coal_used"] + old - num_items(Items.Coal)
                    budget["iron_probes"] = budget["iron_probes"] + 1
                    budget["actions"] = budget["actions"] + 1
                    local = local + 1
                    if get_world_size() != size:
                        return finish(False, "Field size changed during prospecting.", before, budget, True)
                    if direction != None:
                        if direction not in directions:
                            return finish(False, "Prospecting returned an invalid direction.", before, budget, True)
                        target = neighbor(size, direction)
                        if -target[2] < config.MINE_MAX_DEPTH and target not in visited and get_ground_type(direction) != Grounds.Mushroom:
                            if not move(direction):
                                return finish(False, "Movement toward prospected iron failed.", before, budget, True)
                            budget["actions"] = budget["actions"] + 1
                            local = local + 1
                            continue
                    blind = config.IRON_BLIND_DIGS
            # A disabled ore is preserved rather than destroyed during descent.
            if ground == Grounds.Coal or ground == Grounds.Iron or ground == Grounds.Quartz or ground == Grounds.Petrified_Pumpkin:
                if not enabled(ground):
                    break
            old_z = get_pos_z()
            if not mining_common.dig_once(True) or get_pos_z() >= old_z:
                return finish(False, "Expedition digging failed or made no depth progress.", before, budget, True)
            budget["digs"] = budget["digs"] + 1
            budget["actions"] = budget["actions"] + 1
            local = local + 1
            if blind > 0:
                blind = blind - 1
        shaft = shaft + 1
    return finish(True, "Expedition complete.", before, budget, False)
