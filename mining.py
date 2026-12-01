import config
import mining_common
import coal_strategy
import iron_strategy


def validate():
    if config.MINING_PRESET not in ["blocks", "coal", "iron"]:
        return "Select blocks, coal, or iron as MINING_PRESET."
    if num_unlocked(Unlocks.Mining) == 0:
        return "Unlock Mining before selecting the mining activity."
    if config.MINING_PRESET != "blocks":
        if num_unlocked(Unlocks.Underground_Senses) == 0:
            return "Coal and iron strategies require Underground Senses."
        if config.MINING_PRESET == "coal" and num_unlocked(Unlocks.Coal) == 0:
            return "Unlock Coal before selecting the coal preset."
        if config.MINING_PRESET == "iron" and num_unlocked(Unlocks.Iron) == 0:
            return "Unlock Iron before selecting the iron preset."
    if config.MINING_DIG_ATTEMPTS < 1 or config.MINING_WORLDS < 0:
        return "Check mining sweep, attempt, and world settings."
    if config.MINING_PRESET == "blocks" and config.MINING_SWEEPS_PER_WORLD < 1:
        return "MINING_SWEEPS_PER_WORLD must be positive."
    if config.MINING_PRESET == "coal" and (config.COAL_MAX_DEPTH < 1 or config.COAL_MAX_DEPTH > 16):
        return "COAL_MAX_DEPTH must be between 1 and 16."
    if config.MINING_PRESET == "iron" and (config.IRON_ROCK_LAYERS < 1 or config.IRON_MAX_DEPTH < 1):
        return "Iron layer and depth budgets must be positive."
    if config.MINING_PRESET != "blocks":
        if config.MINING_SHAFT_SPACING < 1 or config.MINING_SHAFT_ACTIONS < 1 or config.MINING_MAX_SHAFTS_PER_WORLD < 0:
            return "Check shaft spacing, action budget, and shaft count settings."
    if config.MINING_MAX_EMPTY_WORLDS < 1:
        return "MINING_MAX_EMPTY_WORLDS must be positive."
    return None


def run():
    problem = validate()
    if problem != None:
        print(problem)
        return False
    strategies = {"blocks": mining_common.blocks_world,
                  "coal": coal_strategy.collect_world,
                  "iron": iron_strategy.collect_world}
    collect = strategies[config.MINING_PRESET]
    worlds = 0
    empty = 0
    total = 0
    while config.MINING_WORLDS == 0 or worlds < config.MINING_WORLDS:
        report = collect()
        total = total + report["gain"]
        if not report["ok"]:
            print("Mining stopped:", report["reason"], "Collected before stopping:", total)
            return False
        worlds = worlds + 1
        if config.MINING_REPORT_WORLDS:
            print(config.MINING_PRESET, "world", worlds, "gain", report["gain"], "total", total, "successful digs", report["digs"])
        if report["reason"] != "":
            print(report["reason"])
        if report["gain"] > 0:
            empty = 0
        else:
            empty = empty + 1
            if empty >= config.MINING_MAX_EMPTY_WORLDS:
                print("Mining stopped after consecutive worlds with no target resource.")
                return False
    return True
