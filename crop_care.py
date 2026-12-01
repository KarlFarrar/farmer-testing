import config
import resources


def key_for_entity(entity):
    if entity in config.ENTITY_CROPS:
        return config.ENTITY_CROPS[entity]
    return None


def maintain(crop, context):
    settings = config.CROPS[crop]
    if config.WATER_ENABLED:
        target = settings["water"]
        if target > 1:
            target = 1
        while get_water() < target:
            if num_items(Items.Water) <= config.WATER_RESERVE:
                break
            if not use_item(Items.Water):
                break
            context["water_used"] = context["water_used"] + 1

    if config.FERTILIZER_ENABLED and settings["fertilize"]:
        if not can_harvest() and num_items(Items.Fertilizer) > config.FERTILIZER_RESERVE:
            if use_item(Items.Fertilizer):
                context["fertilizer_used"] = context["fertilizer_used"] + 1


def wood_entity():
    x = get_pos_x()
    y = get_pos_y()
    size = get_world_size()
    if size % 2 == 1:
        if x == size - 1 or y == size - 1:
            return Entities.Bush
    if (x + y) % 2 == 0:
        return Entities.Tree
    return Entities.Bush


def plant_crop(crop, context):
    settings = config.CROPS[crop]
    entity = settings["entity"]
    if crop == "wood":
        entity = wood_entity()
    reserves = context["reserves"]
    if crop == "sunflower":
        reserves = context["sunflower_reserves"]
    if not resources.can_afford(entity, reserves, context["costs"]):
        context["plant_failures"] = context["plant_failures"] + 1
        return False
    if get_ground_type() != settings["ground"]:
        till()
    if not plant(entity):
        context["plant_failures"] = context["plant_failures"] + 1
        return False
    maintain(crop, context)
    return True


def clear_old(context):
    entity = get_entity_type()
    if entity == None:
        return True
    # Sunflowers must only be removed by their harvest strategy.
    if entity == Entities.Sunflower:
        return False
    if entity == Entities.Dead_Pumpkin:
        harvest()
        return True
    if not can_harvest():
        crop = key_for_entity(entity)
        if crop != None:
            maintain(crop, context)
    if get_entity_type() == Entities.Dead_Pumpkin:
        harvest()
        return True
    if can_harvest():
        harvest()
        context["ordinary_harvests"] = context["ordinary_harvests"] + 1
        return True
    return False


def tend(crop, context):
    if clear_old(context):
        plant_crop(crop, context)
