import config
import resources
import farm_layout
import farm_navigation
import crop_care
import pumpkin_strategy
import sunflower_strategy


def new_context(plan):
    context = {
        "costs": {}, "reserves": config.RESOURCE_RESERVES,
        "sunflower_reserves": config.RESOURCE_RESERVES,
        "pumpkins_ready": True, "sunflowers": [],
        "plant_failures": 0, "water_used": 0, "fertilizer_used": 0,
        "ordinary_harvests": 0, "pumpkin_harvests": 0, "sunflower_harvests": 0
    }
    if config.PROTECT_PUMPKIN_INPUTS and plan["counts"]["pumpkin"] > 0:
        context["sunflower_reserves"] = resources.with_extra_cost(
            config.RESOURCE_RESERVES, Entities.Pumpkin,
            plan["counts"]["pumpkin"], context["costs"])
    return context


def visit(plan, context):
    crop = plan["tiles"][(get_pos_x(), get_pos_y())]
    # Include old sunflowers anywhere on the field in maximum-petal selection.
    if get_entity_type() == Entities.Sunflower:
        sunflower_strategy.observe(context)
        if crop == "pumpkin":
            context["pumpkins_ready"] = False
    elif crop == "sunflower":
        sunflower_strategy.tend(context)
    elif crop == "pumpkin":
        if not pumpkin_strategy.tend(context):
            context["pumpkins_ready"] = False
    else:
        crop_care.tend(crop, context)


def run_pass(plan):
    context = new_context(plan)
    if not farm_navigation.go_home():
        return None
    x = 0
    while x < plan["size"]:
        y = 0
        while y < plan["size"]:
            if get_world_size() != plan["size"]:
                return None
            visit(plan, context)
            if not move(North):
                return None
            y = y + 1
        if not move(East):
            return None
        x = x + 1
    if not pumpkin_strategy.finish(plan, context):
        return None
    if not sunflower_strategy.finish(plan, context):
        return None
    return context


def run():
    problem = farm_layout.validate()
    if problem != None:
        print(problem)
        return False
    if config.RESET_WORLD_ON_START:
        if num_unlocked(Unlocks.Mining) > 0:
            change_hat(Hats.Straw_Hat)
        clear()
    if num_unlocked(Unlocks.Underground_Senses) > 0:
        if get_pos_z() != 0:
            print("Return to the surface: enable RESET_WORLD_ON_START and restart.")
            return False
    if num_unlocked(Unlocks.Mining) > 0:
        change_hat(Hats.Straw_Hat)
    plan = farm_layout.build()
    passes = 0
    while True:
        if get_world_size() != plan["size"]:
            plan = farm_layout.build()
        context = run_pass(plan)
        if context == None:
            print("Farm pass stopped: movement failed or field size changed. Restart main.")
            return False
        passes = passes + 1
        if config.REPORT_EVERY_PASSES > 0:
            if passes % config.REPORT_EVERY_PASSES == 0:
                print("Pass", passes, "planting failures", context["plant_failures"],
                      "water", context["water_used"], "fertilizer", context["fertilizer_used"],
                      "sunflower harvests", context["sunflower_harvests"])
