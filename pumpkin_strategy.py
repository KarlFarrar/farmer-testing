import crop_care
import farm_navigation


def tend(context):
    if get_entity_type() == Entities.Pumpkin:
        if not can_harvest():
            crop_care.maintain("pumpkin", context)
        return get_entity_type() == Entities.Pumpkin and can_harvest()
    if crop_care.clear_old(context):
        crop_care.plant_crop("pumpkin", context)
    return False


def finish(plan, context):
    patch = plan["pumpkin"]
    if patch == None or not context["pumpkins_ready"]:
        return True
    if not farm_navigation.go_to(patch["x"], patch["y"]):
        return False
    if get_entity_type() == Entities.Pumpkin and can_harvest():
        harvest()
        context["pumpkin_harvests"] = context["pumpkin_harvests"] + 1
    return True
