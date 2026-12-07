import config
import mining_common
import mushroom_strategy


def scan(size, budget, enabled):
    result = {"ok": True, "complete": False, "reason": "", "mushroom": False}
    used = 0
    passes = 0
    while config.MINE_SURVEY_MAX_PASSES == 0 or passes < config.MINE_SURVEY_MAX_PASSES:
        collected = 0
        x = 0
        while x < size:
            y = 0
            while y < size:
                if get_world_size() != size:
                    result["ok"] = False
                    result["reason"] = "Field size changed during survey."
                    return result
                ground = get_ground_type()
                if ground == Grounds.Mushroom:
                    remaining = 1
                    if (config.MINE_SURVEY_MAX_ACTIONS > 0 and used >= config.MINE_SURVEY_MAX_ACTIONS) or (config.MINE_MAX_ACTIONS > 0 and budget["actions"] >= config.MINE_MAX_ACTIONS):
                        remaining = 0
                    count = mushroom_strategy.match(remaining)
                    budget["actions"] = budget["actions"] + count
                    result["mushroom"] = True
                    result["reason"] = "Mushroom layer found during survey; stopped to preserve it."
                    return result
                if enabled(ground) and -get_pos_z() < config.MINE_MAX_DEPTH:
                    if (config.MINE_SURVEY_MAX_ACTIONS > 0 and used >= config.MINE_SURVEY_MAX_ACTIONS) or (config.MINE_MAX_ACTIONS > 0 and budget["actions"] >= config.MINE_MAX_ACTIONS):
                        result["reason"] = "Survey incomplete: action limit reached."
                        return result
                    before = get_pos_z()
                    if not mining_common.dig_once(True) or get_pos_z() >= before:
                        result["ok"] = False
                        result["reason"] = "Survey digging failed or made no depth progress."
                        return result
                    budget["digs"] = budget["digs"] + 1
                    budget["actions"] = budget["actions"] + 1
                    used = used + 1
                    collected = collected + 1
                if (config.MINE_SURVEY_MAX_ACTIONS > 0 and used >= config.MINE_SURVEY_MAX_ACTIONS) or (config.MINE_MAX_ACTIONS > 0 and budget["actions"] >= config.MINE_MAX_ACTIONS):
                    result["reason"] = "Survey incomplete: action limit reached."
                    return result
                if not move(North):
                    result["ok"] = False
                    result["reason"] = "Survey movement failed."
                    return result
                budget["actions"] = budget["actions"] + 1
                used = used + 1
                y = y + 1
            if (config.MINE_SURVEY_MAX_ACTIONS > 0 and used >= config.MINE_SURVEY_MAX_ACTIONS) or (config.MINE_MAX_ACTIONS > 0 and budget["actions"] >= config.MINE_MAX_ACTIONS):
                result["reason"] = "Survey incomplete: action limit reached."
                return result
            if not move(East):
                result["ok"] = False
                result["reason"] = "Survey movement failed."
                return result
            budget["actions"] = budget["actions"] + 1
            used = used + 1
            x = x + 1
        passes = passes + 1
        if collected == 0:
            result["complete"] = True
            result["reason"] = "Survey complete."
            return result
    result["reason"] = "Survey incomplete: pass limit reached."
    return result
