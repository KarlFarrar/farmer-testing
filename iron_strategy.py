import config
import mining_common


def collect_world():
    return mining_common.collect_shafts(
        Grounds.Iron, Items.Iron, config.IRON_MAX_DEPTH,
        config.IRON_ROCK_LAYERS, [])
