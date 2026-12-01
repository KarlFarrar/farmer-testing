import config
import mining_common


def collect_world():
    mining_common.reset_world()
    size = get_world_size()
    before = num_items(Items.Coal)
    depth = 1
    digs = 0
    while depth <= config.COAL_LAYERS:
        report = mining_common.excavate_layer(size, depth, True)
        digs = digs + report["digs"]
        gain = num_items(Items.Coal) - before
        if not report["ok"]:
            return mining_common.result(False, report["reason"], digs, gain)
        depth = depth + 1
    return mining_common.result(True, "", digs, num_items(Items.Coal) - before)
