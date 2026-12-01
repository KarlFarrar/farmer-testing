import config
import mining_navigation


def reset_world():
    change_hat(Hats.Straw_Hat)
    clear()
    change_hat(Hats.Mining_Hat)


def dig_once(senses):
    if senses and get_ground_type() == Grounds.Bedrock:
        return False
    attempt = 0
    while attempt < config.MINING_DIG_ATTEMPTS:
        if dig():
            return True
        attempt = attempt + 1
    return False


def rock_here():
    ground = get_ground_type()
    return ground == Grounds.Rock or ground == Grounds.Iron


def excavate_layer(size, depth, senses):
    report = {"ok": True, "reason": "", "digs": 0, "rock_seen": False}
    # Alternate the entire route between layers to avoid returning across
    # the field. Inspect actual depth, since cave-ins can lower other tiles.
    row = 0
    while row < size:
        y = row
        if depth % 2 == 0:
            y = size - 1 - row
        column = 0
        while column < size:
            if get_world_size() != size:
                report["ok"] = False
                report["reason"] = "Field size changed during mining."
                return report
            x = column
            if y % 2 == 1:
                x = size - 1 - column
            if depth % 2 == 0:
                x = size - 1 - x
            if not mining_navigation.go_to(x, y):
                report["ok"] = False
                report["reason"] = "Underground movement failed."
                return report
            if senses:
                if rock_here():
                    report["rock_seen"] = True
                # Never dig an already lower tile deeper during this layer.
                while get_pos_z() > -depth:
                    before = get_pos_z()
                    if not dig_once(True):
                        report["ok"] = False
                        report["reason"] = "Bedrock reached or dig retry limit exhausted."
                        return report
                    report["digs"] = report["digs"] + 1
                    if get_pos_z() >= before:
                        report["ok"] = False
                        report["reason"] = "A successful dig did not lower the tile."
                        return report
                if rock_here():
                    report["rock_seen"] = True
            else:
                if not dig_once(False):
                    report["ok"] = False
                    report["reason"] = "Dig retry limit exhausted."
                    return report
                report["digs"] = report["digs"] + 1
            column = column + 1
        row = row + 1
    return report


def result(ok, reason, digs, gain):
    return {"ok": ok, "reason": reason, "digs": digs, "gain": gain}


def blocks_world():
    reset_world()
    size = get_world_size()
    senses = num_unlocked(Unlocks.Underground_Senses) > 0
    depth = 1
    digs = 0
    while depth <= config.MINING_SWEEPS_PER_WORLD:
        report = excavate_layer(size, depth, senses)
        digs = digs + report["digs"]
        if not report["ok"]:
            return result(False, report["reason"], digs, 0)
        depth = depth + 1
    return result(True, "", digs, digs)


def shaft_starts(size):
    # Spread shafts around the wrapping field without nearly adjacent edge shafts.
    count = size // config.MINING_SHAFT_SPACING
    if count < 1:
        count = 1
    starts = []
    row = 0
    while row < count:
        column = 0
        while column < count:
            if config.MINING_MAX_SHAFTS_PER_WORLD > 0:
                if len(starts) >= config.MINING_MAX_SHAFTS_PER_WORLD:
                    return starts
            index = column
            if row % 2 == 1:
                index = count - 1 - column
            starts.append((index * size // count, row * size // count))
            column = column + 1
        row = row + 1
    return starts


def search_shaft(size, ore, max_depth, rock_layers, stop_grounds, visited, action_limit=None):
    report = {"ok": True, "reason": "", "digs": 0, "rock_seen": False}
    limit = max_depth
    actions = 0
    directions = [North, East, South, West]
    if action_limit == None:
        action_limit = config.MINING_SHAFT_ACTIONS
    while actions < action_limit:
        if get_world_size() != size:
            report["ok"] = False
            report["reason"] = "Field size changed during shaft search."
            return report
        ground = get_ground_type()
        depth = -get_pos_z()
        if rock_layers > 0 and not report["rock_seen"]:
            if ground == Grounds.Rock or ground == Grounds.Iron:
                report["rock_seen"] = True
                if depth + rock_layers < limit:
                    limit = depth + rock_layers
        if ground == Grounds.Bedrock or depth >= limit:
            return report
        visited[(get_pos_x(), get_pos_y(), get_pos_z())] = True

        # Remove ore underfoot before spending digs on ordinary ground.
        direction = None
        if ground != ore:
            i = 0
            while i < len(directions):
                candidate = directions[i]
                if get_ground_type(candidate) == ore:
                    z = get_pos_z(candidate)
                    x = get_pos_x()
                    y = get_pos_y()
                    if candidate == North:
                        y = (y + 1) % size
                    elif candidate == East:
                        x = (x + 1) % size
                    elif candidate == South:
                        y = (y - 1) % size
                    else:
                        x = (x - 1) % size
                    if -z < limit and (x, y, z) not in visited:
                        direction = candidate
                        break
                i = i + 1
        if direction != None:
            if not move(direction):
                report["ok"] = False
                report["reason"] = "Movement toward visible ore failed."
                return report
        else:
            if ground != ore and ground in stop_grounds:
                return report
            before = get_pos_z()
            if not dig_once(True):
                report["ok"] = False
                report["reason"] = "Dig retry limit exhausted in shaft search."
                return report
            report["digs"] = report["digs"] + 1
            if get_pos_z() >= before:
                report["ok"] = False
                report["reason"] = "A successful shaft dig did not lower the tile."
                return report
        actions = actions + 1
    return report


def collect_shafts(ore, item, max_depth, rock_layers, stop_grounds, action_limit=None):
    reset_world()
    size = get_world_size()
    starts = shaft_starts(size)
    before = num_items(item)
    visited = {}
    digs = 0
    rock_seen = False
    i = 0
    while i < len(starts):
        if get_world_size() != size:
            return result(False, "Field size changed between shafts.", digs, num_items(item) - before)
        if not mining_navigation.go_to(starts[i][0], starts[i][1]):
            return result(False, "Could not reach the next shaft.", digs, num_items(item) - before)
        report = search_shaft(size, ore, max_depth, rock_layers, stop_grounds, visited, action_limit)
        digs = digs + report["digs"]
        rock_seen = rock_seen or report["rock_seen"]
        if not report["ok"]:
            return result(False, report["reason"], digs, num_items(item) - before)
        i = i + 1
    if rock_layers > 0 and not rock_seen:
        return result(False, "No rock found within the shaft search budgets.", digs, num_items(item) - before)
    return result(True, "", digs, num_items(item) - before)
