import config
import mining_common


def collect_world():
    return mining_common.collect_shafts(
        Grounds.Coal, Items.Coal, config.COAL_MAX_DEPTH, 0,
        [Grounds.Clay, Grounds.Rock])
