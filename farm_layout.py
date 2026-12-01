import config


def validate():
    if config.FARM_PRESET not in config.FARM_PRESETS:
        return "Unknown FARM_PRESET."
    settings = config.FARM_PRESETS[config.FARM_PRESET]
    if len(settings["pattern"]) == 0:
        return "A crop pattern cannot be empty."
    i = 0
    while i < len(settings["pattern"]):
        crop = settings["pattern"][i]
        if crop not in config.CROPS or crop in ["pumpkin", "sunflower"]:
            return "Supporting patterns must contain registered ordinary crops."
        i = i + 1
    if "focus" in settings:
        if settings["focus"] not in ["carrot", "pumpkin", "sunflower"]:
            return "Unknown crop focus."
        if settings["focus"] == "pumpkin" and not config.PUMPKINS_ENABLED:
            return "Enable pumpkins after unlocking them."
        if settings["focus"] == "sunflower" and not config.SUNFLOWERS_ENABLED:
            return "Enable sunflowers after unlocking them."
    if "pumpkin_divisor" in settings:
        if settings["pumpkin_divisor"] < 2:
            return "pumpkin_divisor must be at least 2."
    if "sunflower_divisor" in settings:
        if settings["sunflower_divisor"] < 2:
            return "sunflower_divisor must be at least 2."
    if config.SUPPORT_BORDER < 1:
        return "SUPPORT_BORDER must be at least 1."
    if config.MAX_SUNFLOWER_HARVESTS_PER_PASS < 1:
        return "MAX_SUNFLOWER_HARVESTS_PER_PASS must be positive."
    return None


def build():
    size = get_world_size()
    settings = config.FARM_PRESETS[config.FARM_PRESET]
    focus = None
    if "focus" in settings:
        focus = settings["focus"]
    width = 0
    patch = 0
    pattern = settings["pattern"]

    if config.SUNFLOWERS_ENABLED:
        if "sunflower_divisor" in settings:
            width = size // settings["sunflower_divisor"]
            if width < 2:
                width = 2
        elif focus == "sunflower":
            width = size - config.SUPPORT_BORDER
        if width > size - 1:
            width = size - 1
        if width < 0:
            width = 0

    if config.PUMPKINS_ENABLED:
        if "pumpkin_divisor" in settings:
            patch = size // settings["pumpkin_divisor"]
        elif focus == "pumpkin":
            patch = size - config.SUPPORT_BORDER
        available = size - width
        if patch > available - 1:
            patch = available - 1
        if patch < 0:
            patch = 0

    if focus != None and not config.SUPPORT_INPUTS:
        if focus == "sunflower":
            width = size
        elif focus == "pumpkin":
            patch = size
        elif focus == "carrot":
            pattern = ["carrot"]

    plan = {"size": size, "tiles": {}, "pumpkin": None,
            "counts": {"grass": 0, "wood": 0, "carrot": 0,
                       "pumpkin": 0, "sunflower": 0}}
    if patch > 0:
        plan["pumpkin"] = {"x": 0, "y": 0, "side": patch}
    index = 0
    y = 0
    while y < size:
        x = 0
        while x < size:
            if x >= size - width:
                crop = "sunflower"
            elif x < patch and y < patch:
                crop = "pumpkin"
            else:
                crop = pattern[index % len(pattern)]
                index = index + 1
            plan["tiles"][(x, y)] = crop
            plan["counts"][crop] = plan["counts"][crop] + 1
            x = x + 1
        y = y + 1
    return plan
