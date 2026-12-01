import config
import resources
import mining_common
import mining_navigation


def cells(size):
    result = []
    y = 0
    while y < size:
        column = 0
        while column < size:
            x = column
            if y % 2 == 1:
                x = size - 1 - column
            result.append((x, y))
            column = column + 1
        y = y + 1
    return result


def wait_pass():
    flips = 0
    while flips < config.UNDERGROUND_GROWTH_WAIT_FLIPS:
        do_a_flip()
        flips = flips + 1


def afford_batch(entity, count, reserves, costs):
    if count == 0:
        return True
    batch_reserves = resources.with_extra_cost(reserves, entity, count - 1, costs)
    return resources.can_afford(entity, batch_reserves, costs)


def expose_clay(size):
    report = {"ok": True, "reason": "", "digs": 0, "ready": []}
    positions = cells(size)
    i = 0
    while i < len(positions):
        if get_world_size() != size:
            report["ok"] = False
            report["reason"] = "Field size changed while exposing clay."
            return report
        position = positions[i]
        if not mining_navigation.go_to(position[0], position[1]):
            report["ok"] = False
            report["reason"] = "Could not reach a clay search tile."
            return report
        while get_ground_type() != Grounds.Clay:
            if get_world_size() != size:
                report["ok"] = False
                report["reason"] = "Field size changed while digging to clay."
                return report
            if get_ground_type() == Grounds.Rock or get_ground_type() == Grounds.Bedrock:
                break
            if -get_pos_z() >= config.RICE_MAX_DEPTH:
                break
            before = get_pos_z()
            if not mining_common.dig_once(True) or get_pos_z() >= before:
                report["ok"] = False
                report["reason"] = "Clay excavation failed to make depth progress."
                return report
            report["digs"] = report["digs"] + 1
        if get_ground_type() == Grounds.Clay:
            report["ready"].append(position)
        i = i + 1
    return report
