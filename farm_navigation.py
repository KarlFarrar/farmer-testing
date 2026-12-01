# Surface navigation only. Underground movement is kept separate.

def go_to(x, y):
    size = get_world_size()
    if x < 0 or y < 0 or x >= size or y >= size:
        return False
    while get_pos_x() != x:
        east = (x - get_pos_x()) % size
        west = (get_pos_x() - x) % size
        direction = East
        if west < east:
            direction = West
        if not move(direction):
            return False
    while get_pos_y() != y:
        north = (y - get_pos_y()) % size
        south = (get_pos_y() - y) % size
        direction = North
        if south < north:
            direction = South
        if not move(direction):
            return False
    return True


def go_home():
    return go_to(0, 0)
