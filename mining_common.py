import config
import mining_navigation


def reset_world():
    change_hat(Hats.Straw_Hat)
    clear()
    change_hat(Hats.Mining_Hat)


def dig_once(senses):
    if senses and get_ground_type() == Grounds.Bedrock:
        return False
    attempt = 0
    while attempt < config.MINING_DIG_ATTEMPTS:
        if dig():
            return True
        attempt = attempt + 1
    return False


def rock_here():
    ground = get_ground_type()
    return ground == Grounds.Rock or ground == Grounds.Iron


def excavate_layer(size, depth, senses):
    report = {"ok": True, "reason": "", "digs": 0, "rock_seen": False}
    # Alternate the entire route between layers to avoid returning across
    # the field. Inspect actual depth, since cave-ins can lower other tiles.
    row = 0
    while row < size:
        y = row
        if depth % 2 == 0:
            y = size - 1 - row
        column = 0
        while column < size:
            if get_world_size() != size:
                report["ok"] = False
                report["reason"] = "Field size changed during mining."
                return report
            x = column
            if y % 2 == 1:
                x = size - 1 - column
            if depth % 2 == 0:
                x = size - 1 - x
            if not mining_navigation.go_to(x, y):
                report["ok"] = False
                report["reason"] = "Underground movement failed."
                return report
            if senses:
                if rock_here():
                    report["rock_seen"] = True
                # Never dig an already lower tile deeper during this layer.
                while get_pos_z() > -depth:
                    before = get_pos_z()
                    if not dig_once(True):
                        report["ok"] = False
                        report["reason"] = "Bedrock reached or dig retry limit exhausted."
                        return report
                    report["digs"] = report["digs"] + 1
                    if get_pos_z() >= before:
                        report["ok"] = False
                        report["reason"] = "A successful dig did not lower the tile."
                        return report
                if rock_here():
                    report["rock_seen"] = True
            else:
                if not dig_once(False):
                    report["ok"] = False
                    report["reason"] = "Dig retry limit exhausted."
                    return report
                report["digs"] = report["digs"] + 1
            column = column + 1
        row = row + 1
    return report


def result(ok, reason, digs, gain):
    return {"ok": ok, "reason": reason, "digs": digs, "gain": gain}


def blocks_world():
    reset_world()
    size = get_world_size()
    senses = num_unlocked(Unlocks.Underground_Senses) > 0
    depth = 1
    digs = 0
    while depth <= config.MINING_SWEEPS_PER_WORLD:
        report = excavate_layer(size, depth, senses)
        digs = digs + report["digs"]
        if not report["ok"]:
            return result(False, report["reason"], digs, 0)
        depth = depth + 1
    return result(True, "", digs, digs)
