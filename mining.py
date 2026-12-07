import config
import mining_common
import coal_strategy
import iron_strategy
import rice_strategy
import bamboo_strategy
import pet_pumpkin_strategy
import mine_expedition


def validate():
    preset = config.MINING_PRESET
    if preset not in ["blocks", "coal", "iron", "rice", "bamboo", "petrified_pumpkins", "expedition"]:
        return "Unknown MINING_PRESET. Check the available mining strategies."
    if num_unlocked(Unlocks.Mining) == 0:
        return "Unlock Mining before selecting the mining activity."
    if preset not in ["blocks", "bamboo"]:
        if num_unlocked(Unlocks.Underground_Senses) == 0:
            return "This underground strategy requires Underground Senses."
    required = None
    if preset == "coal":
        required = Unlocks.Coal
    elif preset == "iron":
        required = Unlocks.Iron
    elif preset == "rice":
        required = Unlocks.Rice
    elif preset == "bamboo":
        required = Unlocks.Bamboo
    elif preset == "petrified_pumpkins":
        required = Unlocks.Petrified_Pumpkins
    if required != None and num_unlocked(required) == 0:
        return "Unlock the selected mining resource before running this preset."
    if config.MINING_DIG_ATTEMPTS < 1 or config.MINING_WORLDS < 0:
        return "Check mining dig attempts and world count."
    if preset == "blocks" and config.MINING_SWEEPS_PER_WORLD < 1:
        return "MINING_SWEEPS_PER_WORLD must be positive."
    if preset == "coal" and (config.COAL_MAX_DEPTH < 1 or config.COAL_MAX_DEPTH > 16):
        return "COAL_MAX_DEPTH must be between 1 and 16."
    if preset == "iron" and (config.IRON_ROCK_LAYERS < 1 or config.IRON_MAX_DEPTH < 1):
        return "Iron depth budgets must be positive."
    if preset == "iron":
        if config.IRON_COAL_RESERVE < 0 or config.IRON_PROSPECTS_PER_WORLD < 0 or config.IRON_BLIND_DIGS < 1:
            return "Check iron coal reserve, prospect count, and blind-dig settings."
    if preset in ["coal", "iron", "petrified_pumpkins"]:
        if config.MINING_SHAFT_SPACING < 1 or config.MINING_SHAFT_ACTIONS < 1 or config.MINING_MAX_SHAFTS_PER_WORLD < 0:
            return "Check shaft spacing, action budget, and shaft count settings."
    if preset == "petrified_pumpkins":
        if config.PETRIFIED_MAX_DEPTH < 1 or config.PETRIFIED_SHAFT_ACTIONS < 1:
            return "Petrified pumpkin depth and action budgets must be positive."
    if preset in ["rice", "bamboo"] and config.UNDERGROUND_GROWTH_WAIT_FLIPS < 0:
        return "Growth wait flips cannot be negative."
    if preset == "rice":
        if config.RICE_MAX_DEPTH < 1 or config.RICE_CYCLES_PER_WORLD < 1 or config.RICE_MAX_PASSES < 1:
            return "Rice depth, cycle, and growth pass budgets must be positive."
    if preset == "bamboo":
        if config.BAMBOO_HARVESTS_PER_PLANT < 1 or config.BAMBOO_MAX_PASSES < 1 or config.BAMBOO_RICE_RESERVE < 0:
            return "Check bamboo harvest, growth pass, and rice reserve settings."
    if preset == "expedition":
        if config.MINE_SURVEY_INTERVAL < 1 or config.MINE_SURVEY_MAX_PASSES < 0 or config.MINE_SURVEY_MAX_ACTIONS < 0:
            return "Check expedition survey interval, pass, and action limits."
        if config.MINE_MAX_DEPTH < 1 or config.MINE_MAX_ACTIONS < 0 or config.MINE_IRON_PROBE_DEPTH < 0:
            return "Check expedition depth and action budgets."
        if config.MINING_SHAFT_SPACING < 1 or config.MINING_SHAFT_ACTIONS < 1 or config.MINING_MAX_SHAFTS_PER_WORLD < 0:
            return "Check expedition shaft settings."
        if config.IRON_COAL_RESERVE < 0 or config.IRON_PROSPECTS_PER_WORLD < 0 or config.IRON_BLIND_DIGS < 1:
            return "Check expedition prospecting settings."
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
                  "iron": iron_strategy.collect_world,
                  "rice": rice_strategy.collect_world,
                  "bamboo": bamboo_strategy.collect_world,
                  "petrified_pumpkins": pet_pumpkin_strategy.collect_world,
                  "expedition": mine_expedition.run_world}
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
        if config.MINING_REPORT_WORLDS and "prospects" in report:
            print("Iron prospects", report["prospects"], "coal used", report["coal_used"])
        if config.MINING_REPORT_WORLDS and "gains" in report:
            print("Expedition gains", report["gains"])
        if "stop_worlds" in report and report["stop_worlds"]:
            print(report["reason"])
            return True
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
