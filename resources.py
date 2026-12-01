# Shared inventory helpers: no farm geometry or mining dependencies.

def planting_cost(entity, cache):
    if entity not in cache:
        cache[entity] = get_cost(entity)
    return cache[entity]


def can_afford(entity, reserves, cache):
    cost = planting_cost(entity, cache)
    items = list(cost)
    i = 0
    while i < len(items):
        item = items[i]
        reserve = 0
        if item in reserves:
            reserve = reserves[item]
        if num_items(item) < cost[item] + reserve:
            return False
        i = i + 1
    return True


def with_extra_cost(reserves, entity, count, cache):
    result = {}
    items = list(reserves)
    i = 0
    while i < len(items):
        result[items[i]] = reserves[items[i]]
        i = i + 1
    if count > 0:
        cost = planting_cost(entity, cache)
        items = list(cost)
        i = 0
        while i < len(items):
            item = items[i]
            if item not in result:
                result[item] = 0
            result[item] = result[item] + cost[item] * count
            i = i + 1
    return result
