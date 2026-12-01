import config
import mining_common


def collect_world():
    # Petrified blocks yield the same Pumpkin inventory item as surface crops.
    return mining_common.collect_shafts(
        Grounds.Petrified_Pumpkin, Items.Pumpkin,
        config.PETRIFIED_MAX_DEPTH, 0, [], config.PETRIFIED_SHAFT_ACTIONS)
