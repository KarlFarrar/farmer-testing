import config


def is_enabled(ground):
    # Visible quartz uses the expedition's shared ore routing and digging.
    return (ground == Grounds.Quartz and config.MINE_COLLECT["quartz"]
            and num_unlocked(Unlocks.Quartz) > 0)
