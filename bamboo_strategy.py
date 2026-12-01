import config
import resources
import mining_common
import mining_navigation
import under_crop_common


def layout(size):
    # Odd rows are plants; their southern even rows are permanent access lanes.
    result = []
    y = 1
    while y < size:
        x = 0
        while x < size:
            result.append({"x": x, "y": y, "lane_y": y - 1,
                           "fruit": 0, "plucked": 0, "harvests": 0})
            x = x + 1
        y = y + 2
    return result


def collect_world():
    before = num_items(Items.Bamboo)
    size = get_world_size()
    plants = layout(size)
    costs = {}
    reserves = resources.with_extra_cost(config.RESOURCE_RESERVES, Entities.Bamboo, 0, costs)
    if Items.Rice not in reserves:
        reserves[Items.Rice] = 0
    reserves[Items.Rice] = reserves[Items.Rice] + config.BAMBOO_RICE_RESERVE
    if len(plants) == 0:
        return mining_common.result(False, "Bamboo access lanes require a field of at least 2x2.", 0, 0)
    if not under_crop_common.afford_batch(Entities.Bamboo, len(plants), reserves, costs):
        return mining_common.result(False, "Grow more rice before starting this bamboo layout.", 0, 0)
    mining_common.reset_world()
    # Bamboo can grow on surface soil; underground excavation is unnecessary.
    change_hat(Hats.Straw_Hat)
    i = 0
    while i < len(plants):
        record = plants[i]
        if get_world_size() != size or not hover(18) or not mining_navigation.go_to(record["x"], record["y"]):
            return mining_common.result(False, "Could not reach a bamboo planting tile.", 0, num_items(Items.Bamboo) - before)
        if get_entity_type() != None:
            harvest()
        if get_ground_type() == Grounds.Grassland:
            till()
        if not plant(Entities.Bamboo):
            return mining_common.result(False, "Bamboo planting failed.", 0, num_items(Items.Bamboo) - before)
        record["fruit"] = measure()
        if record["fruit"] == None or not hover(18) or not move(South):
            return mining_common.result(False, "Could not measure or leave newly planted bamboo.", 0, num_items(Items.Bamboo) - before)
        i = i + 1
    passes = 0
    while passes < config.BAMBOO_MAX_PASSES:
        unfinished = False
        i = 0
        while i < len(plants):
            record = plants[i]
            if record["harvests"] < config.BAMBOO_HARVESTS_PER_PLANT:
                if get_world_size() != size or not hover(18) or not mining_navigation.go_to(record["x"], record["lane_y"]):
                    return mining_common.result(False, "Could not reach a bamboo access lane.", 0, num_items(Items.Bamboo) - before)
                if not hover(record["fruit"]) or not move(North):
                    return mining_common.result(False, "Could not enter bamboo at its fruit height.", 0, num_items(Items.Bamboo) - before)
                if get_entity_type() != Entities.Bamboo:
                    return mining_common.result(False, "A bamboo plant disappeared.", 0, num_items(Items.Bamboo) - before)
                next_fruit = measure()
                ready = can_harvest()
                if not move(South) or next_fruit == None:
                    return mining_common.result(False, "Could not leave or measure growing bamboo.", 0, num_items(Items.Bamboo) - before)
                if next_fruit > record["fruit"]:
                    record["plucked"] = record["plucked"] + 1
                    record["fruit"] = next_fruit
                elif record["plucked"] >= 2 and ready:
                    # Keep the base, harvest the tall column above height 1.
                    if not hover(1) or not move(North):
                        return mining_common.result(False, "Could not partially harvest mature bamboo.", 0, num_items(Items.Bamboo) - before)
                    next_fruit = measure()
                    if get_entity_type() != Entities.Bamboo or next_fruit == None or not move(South):
                        return mining_common.result(False, "Bamboo stem was lost after partial harvest.", 0, num_items(Items.Bamboo) - before)
                    record["fruit"] = next_fruit
                    record["plucked"] = 0
                    record["harvests"] = record["harvests"] + 1
                if record["harvests"] < config.BAMBOO_HARVESTS_PER_PLANT:
                    unfinished = True
            i = i + 1
        if not unfinished:
            hover(18)
            return mining_common.result(True, "", 0, num_items(Items.Bamboo) - before)
        passes = passes + 1
        under_crop_common.wait_pass()
    return mining_common.result(False, "Bamboo growth pass limit reached; plants remain in place.", 0, num_items(Items.Bamboo) - before)
