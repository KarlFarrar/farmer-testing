import config
import mining_common


def collect_world():
    mining_common.reset_world()
    size = get_world_size()
    before = num_items(Items.Iron)
    rock_depth = None
    depth = 1
    digs = 0
    while depth <= config.IRON_MAX_DEPTH:
        report = mining_common.excavate_layer(size, depth, True)
        digs = digs + report["digs"]
        gain = num_items(Items.Iron) - before
        if not report["ok"]:
            return mining_common.result(False, report["reason"], digs, gain)
        if rock_depth == None and report["rock_seen"]:
            rock_depth = depth
        if rock_depth != None:
            if depth - rock_depth >= config.IRON_ROCK_LAYERS:
                return mining_common.result(True, "", digs, gain)
        depth = depth + 1
    if rock_depth == None:
        return mining_common.result(False, "No rock found within IRON_MAX_DEPTH.", digs, num_items(Items.Iron) - before)
    return mining_common.result(True, "Depth budget reached.", digs, num_items(Items.Iron) - before)
