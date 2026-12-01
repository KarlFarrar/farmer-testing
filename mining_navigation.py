# Underground movement can fail; never loop indefinitely against an obstacle.
# This starter uses cardinal movement only, without assuming a surface scan.

def go_to(x, y):
    size = get_world_size()
    if x < 0 or y < 0 or x >= size or y >= size:
        return False
    steps = 0
    while get_pos_x() != x:
        if steps >= size:
            return False
        east = (x - get_pos_x()) % size
        west = (get_pos_x() - x) % size
        direction = East
        if west < east:
            direction = West
        if not move(direction):
            return False
        steps = steps + 1
    steps = 0
    while get_pos_y() != y:
        if steps >= size:
            return False
        north = (y - get_pos_y()) % size
        south = (get_pos_y() - y) % size
        direction = North
        if south < north:
            direction = South
        if not move(direction):
            return False
        steps = steps + 1
    return True
