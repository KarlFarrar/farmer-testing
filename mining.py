import config
import mining_navigation


def dig_once(senses):
    if senses:
        if get_ground_type() == Grounds.Bedrock:
            return False
    attempts = 0
    while attempts < config.MINING_DIG_ATTEMPTS:
        if dig():
            return True
        attempts = attempts + 1
    return False


def blocks_world():
    # Selecting this activity explicitly starts a fresh world.
    change_hat(Hats.Straw_Hat)
    clear()
    change_hat(Hats.Mining_Hat)
    size = get_world_size()
    senses = num_unlocked(Unlocks.Underground_Senses) > 0
    sweep = 0
    while sweep < config.MINING_SWEEPS_PER_WORLD:
        y = 0
        while y < size:
            column = 0
            while column < size:
                if get_world_size() != size:
                    return False
                x = column
                if y % 2 == 1:
                    x = size - 1 - column
                if not mining_navigation.go_to(x, y):
                    return False
                if not dig_once(senses):
                    return False
                column = column + 1
            y = y + 1
        sweep = sweep + 1
    return True


def run():
    if config.MINING_PRESET != "blocks":
        print("Only the starter blocks mining preset is implemented.")
        return False
    if num_unlocked(Unlocks.Mining) == 0:
        print("Unlock Mining before selecting the mining activity.")
        return False
    if config.MINING_SWEEPS_PER_WORLD < 1 or config.MINING_DIG_ATTEMPTS < 1 or config.MINING_WORLDS < 0:
        print("Check mining sweep, attempt, and world settings.")
        return False
    worlds = 0
    while config.MINING_WORLDS == 0 or worlds < config.MINING_WORLDS:
        if not blocks_world():
            print("Mining stopped: movement, digging, field size, or bedrock limit.")
            return False
        worlds = worlds + 1
    return True
