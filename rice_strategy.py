import config
import resources
import mining_common
import mining_navigation
import under_crop_common


def collect_world():
    before = num_items(Items.Rice)
    costs = {}
    if not resources.can_afford(Entities.Rice, config.RESOURCE_RESERVES, costs):
        return mining_common.result(False, "Rice planting inputs are below cost or reserve.", 0, 0)
    mining_common.reset_world()
    size = get_world_size()
    digs = 0
    cycle = 0
    while cycle < config.RICE_CYCLES_PER_WORLD:
        # Finish ALL excavation before planting anything in this batch.
        report = under_crop_common.expose_clay(size)
        digs = digs + report["digs"]
        if not report["ok"]:
            return mining_common.result(False, report["reason"], digs, num_items(Items.Rice) - before)
        ready = report["ready"]
        if len(ready) == 0:
            return mining_common.result(True, "Clay sheet exhausted or not found within the depth limit.", digs, num_items(Items.Rice) - before)
        costs = {}
        if not under_crop_common.afford_batch(Entities.Rice, len(ready), config.RESOURCE_RESERVES, costs):
            return mining_common.result(False, "Not enough planting inputs for the exposed rice batch.", digs, num_items(Items.Rice) - before)
        pending = []
        i = 0
        while i < len(ready):
            position = ready[i]
            if get_world_size() != size or not mining_navigation.go_to(position[0], position[1]):
                return mining_common.result(False, "Movement or size changed while planting rice.", digs, num_items(Items.Rice) - before)
            if get_ground_type() != Grounds.Clay or not plant(Entities.Rice):
                return mining_common.result(False, "Rice planting failed on an exposed clay tile.", digs, num_items(Items.Rice) - before)
            pending.append(position)
            i = i + 1
        passes = 0
        while len(pending) > 0 and passes < config.RICE_MAX_PASSES:
            next_pending = []
            i = 0
            while i < len(pending):
                position = pending[i]
                if get_world_size() != size or not mining_navigation.go_to(position[0], position[1]):
                    return mining_common.result(False, "Movement or size changed while tending rice.", digs, num_items(Items.Rice) - before)
                if get_entity_type() != Entities.Rice:
                    return mining_common.result(False, "A planted rice crop disappeared.", digs, num_items(Items.Rice) - before)
                if can_harvest():
                    if not harvest():
                        return mining_common.result(False, "Rice harvest failed.", digs, num_items(Items.Rice) - before)
                else:
                    next_pending.append(position)
                i = i + 1
            pending = next_pending
            passes = passes + 1
            if len(pending) > 0:
                under_crop_common.wait_pass()
        if len(pending) > 0:
            return mining_common.result(False, "Rice growth pass limit reached; crops remain in place.", digs, num_items(Items.Rice) - before)
        cycle = cycle + 1
    return mining_common.result(True, "", digs, num_items(Items.Rice) - before)
