import config


def run():
    if config.ACTIVITY == "farm":
        import farm
        return farm.run()
    if config.ACTIVITY == "mining":
        import mining
        return mining.run()
    print("Unknown ACTIVITY. Select farm or mining in config.")
    return False


run()
