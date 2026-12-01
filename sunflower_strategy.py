import config
import crop_care
import farm_navigation


def observe(context):
    if not can_harvest():
        crop_care.maintain("sunflower", context)
    context["sunflowers"].append({
        "x": get_pos_x(), "y": get_pos_y(),
        "petals": measure(), "ready": can_harvest()
    })


def tend(context):
    if crop_care.clear_old(context):
        if crop_care.plant_crop("sunflower", context):
            observe(context)


def select(flowers):
    maximum = 0
    candidate = -1
    i = 0
    while i < len(flowers):
        flower = flowers[i]
        if flower["petals"] > maximum:
            maximum = flower["petals"]
            candidate = -1
        if flower["petals"] == maximum and flower["ready"]:
            candidate = i
        i = i + 1
    return candidate


def finish(plan, context):
    flowers = context["sunflowers"]
    harvested = 0
    while len(flowers) > 0 and harvested < config.MAX_SUNFLOWER_HARVESTS_PER_PASS:
        candidate = select(flowers)
        if candidate == -1:
            return True
        flower = flowers[candidate]
        if not farm_navigation.go_to(flower["x"], flower["y"]):
            return False
        if get_entity_type() != Entities.Sunflower:
            return False
        if not can_harvest() or measure() != flower["petals"]:
            return False
        harvest()
        harvested = harvested + 1
        context["sunflower_harvests"] = context["sunflower_harvests"] + 1
        coordinate = (flower["x"], flower["y"])
        if plan["tiles"][coordinate] == "sunflower" and crop_care.plant_crop("sunflower", context):
            # Replanting may introduce a new maximum, including an immature one.
            flower["petals"] = measure()
            flower["ready"] = can_harvest()
        else:
            flowers.pop(candidate)
    return True
