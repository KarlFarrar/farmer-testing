import config
import mining_common
import mining_navigation


def coal_floor():
    floor = config.IRON_COAL_RESERVE
    if Items.Coal in config.RESOURCE_RESERVES:
        if config.RESOURCE_RESERVES[Items.Coal] > floor:
            floor = config.RESOURCE_RESERVES[Items.Coal]
    return floor


def nearby_iron(size, limit, visited):
    directions = [North, East, South, West]
    i = 0
    while i < len(directions):
        direction = directions[i]
        if get_ground_type(direction) == Grounds.Iron:
            z = get_pos_z(direction)
            x = get_pos_x()
            y = get_pos_y()
            if direction == North:
                y = (y + 1) % size
            elif direction == East:
                x = (x + 1) % size
            elif direction == South:
                y = (y - 1) % size
            else:
                x = (x - 1) % size
            if -z < limit and (x, y, z) not in visited:
                return direction
        i = i + 1
    return None


def search_shaft(size, visited, budget):
    report = {"ok": True, "reason": "", "digs": 0, "rock_seen": False}
    limit = config.IRON_MAX_DEPTH
    actions = 0
    blind_left = 0
    while actions < config.MINING_SHAFT_ACTIONS:
        if get_world_size() != size:
            report["ok"] = False
            report["reason"] = "Field size changed during iron prospecting."
            return report
        ground = get_ground_type()
        depth = -get_pos_z()
        if not report["rock_seen"] and (ground == Grounds.Rock or ground == Grounds.Iron):
            report["rock_seen"] = True
            if depth + config.IRON_ROCK_LAYERS < limit:
                limit = depth + config.IRON_ROCK_LAYERS
        if ground == Grounds.Bedrock or depth >= limit:
            return report
        visited[(get_pos_x(), get_pos_y(), get_pos_z())] = True

        direction = None
        if ground != Grounds.Iron:
            direction = nearby_iron(size, limit, visited)
        if direction != None:
            if not move(direction):
                report["ok"] = False
                report["reason"] = "Movement toward visible iron failed."
                return report
            blind_left = 0
            actions = actions + 1
            continue

        # Probe only after reaching rock and only when no ore is visible.
        # Leave room for the move/dig resulting from the probe.
        if ground != Grounds.Iron and report["rock_seen"] and blind_left == 0:
            if budget["prospects"] < config.IRON_PROSPECTS_PER_WORLD and actions + 1 < config.MINING_SHAFT_ACTIONS:
                if num_items(Items.Coal) >= coal_floor() + 1:
                    before_coal = num_items(Items.Coal)
                    direction = prospect_iron()
                    budget["prospects"] = budget["prospects"] + 1
                    spent = before_coal - num_items(Items.Coal)
                    if spent > 0:
                        budget["coal_used"] = budget["coal_used"] + spent
                    actions = actions + 1
                    if get_world_size() != size:
                        report["ok"] = False
                        report["reason"] = "Field size changed during a prospecting call."
                        return report
                    if direction != None:
                        if direction not in [North, East, South, West]:
                            report["ok"] = False
                            report["reason"] = "Prospecting returned an unexpected direction."
                            return report
                        if -get_pos_z(direction) < limit:
                            if not move(direction):
                                report["ok"] = False
                                report["reason"] = "Movement in the prospected direction failed."
                                return report
                            actions = actions + 1
                            continue
                    # None can mean directly above buried iron or no ore in range.
                    # Inspect each newly exposed block, but avoid a paid probe per dig.
                    blind_left = config.IRON_BLIND_DIGS

        before = get_pos_z()
        if not mining_common.dig_once(True):
            report["ok"] = False
            report["reason"] = "Dig retry limit exhausted during iron search."
            return report
        report["digs"] = report["digs"] + 1
        actions = actions + 1
        if get_pos_z() >= before:
            report["ok"] = False
            report["reason"] = "A successful iron dig did not lower the tile."
            return report
        if ground == Grounds.Iron:
            blind_left = 0
        elif blind_left > 0:
            blind_left = blind_left - 1
    return report


def finish(ok, reason, digs, before, budget):
    report = mining_common.result(ok, reason, digs, num_items(Items.Iron) - before)
    report["prospects"] = budget["prospects"]
    report["coal_used"] = budget["coal_used"]
    return report


def collect_world():
    if not config.IRON_USE_PROSPECTING or num_unlocked(Unlocks.Prospecting) == 0:
        report = mining_common.collect_shafts(
            Grounds.Iron, Items.Iron, config.IRON_MAX_DEPTH,
            config.IRON_ROCK_LAYERS, [])
        report["prospects"] = 0
        report["coal_used"] = 0
        return report
    mining_common.reset_world()
    size = get_world_size()
    starts = mining_common.shaft_starts(size)
    before = num_items(Items.Iron)
    budget = {"prospects": 0, "coal_used": 0}
    visited = {}
    digs = 0
    rock_seen = False
    i = 0
    while i < len(starts):
        if get_world_size() != size:
            return finish(False, "Field size changed between iron shafts.", digs, before, budget)
        if not mining_navigation.go_to(starts[i][0], starts[i][1]):
            return finish(False, "Could not reach the next iron shaft.", digs, before, budget)
        report = search_shaft(size, visited, budget)
        digs = digs + report["digs"]
        rock_seen = rock_seen or report["rock_seen"]
        if not report["ok"]:
            return finish(False, report["reason"], digs, before, budget)
        i = i + 1
    if not rock_seen:
        return finish(False, "No rock found within iron search budgets.", digs, before, budget)
    return finish(True, "", digs, before, budget)
