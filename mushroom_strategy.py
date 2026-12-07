import config


def match(remaining):
    # Only push an immediately adjacent, lower, matching mushroom. No digging
    # or terrain preparation is attempted in the mushroom layer.
    if not config.MINE_COLLECT["mushrooms"] or num_unlocked(Unlocks.Mushrooms) == 0:
        return 0
    if remaining < 1:
        return 0
    kind = measure()
    if kind == None:
        return 0
    directions = [North, East, South, West]
    i = 0
    while i < len(directions):
        direction = directions[i]
        if get_ground_type(direction) == Grounds.Mushroom:
            if get_pos_z(direction) < get_pos_z() and measure(direction) == kind:
                if can_push(direction) and push(direction):
                    return 1
        i = i + 1
    return 0

