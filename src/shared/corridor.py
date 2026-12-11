from collections import deque
from dataclasses import dataclass
from typing import Literal

BOARD_SIZE = 9
WALL_GRID_SIZE = 8

# Ориентация: горизонталь, вертикаль
Orientation = Literal["H", "V"]

# Направления: вверх, вниз, влево, вправо
DIRS: tuple[tuple[int, int], ...] = ((0, -1), (0, 1), (-1, 0), (1, 0))

# Стартовые позиции и цели для 2 и 4 игроков
# 0 - низ (y=8 -> цель y=0)
# 1 - верх (y=0 -> цель y=8)
# 2 - лево (x=0 -> цель x=8)
# 3 - право (x=8 -> цель x=0)
START_POSITIONS: dict[int, tuple[int, int]] = {
    0: (4, 8),
    1: (4, 0),
    2: (0, 4),
    3: (8, 4),
}

PLAYER_COLORS: tuple[str, ...] = (
    "#2563EB",
    "#DC2626",
    "#16A34A",
    "#D97706",
)

def initial_walls_per_player(player_count: int) -> int:
    return 10 if player_count == 2 else 5

def is_goal_reached(seat: int, x: int, y: int) -> bool:
    if seat == 0:
        return y == 0
    if seat == 1:
        return y == BOARD_SIZE - 1
    if seat == 2:
        return x == BOARD_SIZE - 1
    if seat == 3:
        return x == 0
    return False

@dataclass(frozen=True, slots=True)
class Wall:
    x: int
    y: int
    orientation: Orientation

def is_blocked(
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    h_walls: set[tuple[int, int]],
    v_walls: set[tuple[int, int]],
) -> bool:
    if not (0 <= x2 < BOARD_SIZE and 0 <= y2 < BOARD_SIZE):
        return True

    dx = x2 - x1
    dy = y2 - y1

    if dx == 1:
        return (x1, y1) in v_walls or (x1, y1 - 1) in v_walls
    if dx == -1:
        return (x2, y1) in v_walls or (x2, y1 - 1) in v_walls
    if dy == 1:
        return (x1, y1) in h_walls or (x1 - 1, y1) in h_walls
    if dy == -1:
        return (x1, y2) in h_walls or (x1 - 1, y2) in h_walls
    return True

def get_valid_pawn_moves(
    seat: int,
    pawns: dict[int, tuple[int, int]],
    h_walls: set[tuple[int, int]],
    v_walls: set[tuple[int, int]],
) -> set[tuple[int, int]]:
    if seat not in pawns:
        return set()

    sx, sy = pawns[seat]
    occupied = {pos for s, pos in pawns.items() if s != seat}
    moves: set[tuple[int, int]] = set()

    for dx, dy in DIRS:
        nx, ny = sx + dx, sy + dy
        if is_blocked(sx, sy, nx, ny, h_walls, v_walls):
            continue

        if (nx, ny) not in occupied:
            moves.add((nx, ny))
            continue

        jx, jy = nx + dx, ny + dy
        if not is_blocked(nx, ny, jx, jy, h_walls, v_walls) and (jx, jy) not in occupied:
            moves.add((jx, jy))
        else:
            perp_dirs = ((0, -1), (0, 1)) if dx != 0 else ((-1, 0), (1, 0))
            for pdx, pdy in perp_dirs:
                diag_x, diag_y = nx + pdx, ny + pdy
                if (
                    not is_blocked(nx, ny, diag_x, diag_y, h_walls, v_walls)
                    and (diag_x, diag_y) not in occupied
                ):
                    moves.add((diag_x, diag_y))

    return moves

def has_path_to_goal(
    seat: int,
    start: tuple[int, int],
    h_walls: set[tuple[int, int]],
    v_walls: set[tuple[int, int]],
) -> bool:
    if is_goal_reached(seat, start[0], start[1]):
        return True

    visited: set[tuple[int, int]] = {start}
    queue: deque[tuple[int, int]] = deque([start])

    while queue:
        cx, cy = queue.popleft()
        for dx, dy in DIRS:
            nx, ny = cx + dx, cy + dy
            if (nx, ny) in visited:
                continue
            if is_blocked(cx, cy, nx, ny, h_walls, v_walls):
                continue
            if is_goal_reached(seat, nx, ny):
                return True
            visited.add((nx, ny))
            queue.append((nx, ny))

    return False

def can_place_wall(
    wall: Wall,
    pawns: dict[int, tuple[int, int]],
    h_walls: set[tuple[int, int]],
    v_walls: set[tuple[int, int]],
) -> bool:
    wx, wy, orient = wall.x, wall.y, wall.orientation
    if not (0 <= wx < WALL_GRID_SIZE and 0 <= wy < WALL_GRID_SIZE):
        return False

    if orient == "H":
        if (wx, wy) in h_walls or (wx - 1, wy) in h_walls or (wx + 1, wy) in h_walls:
            return False
        if (wx, wy) in v_walls:
            return False
        new_h = h_walls | {(wx, wy)}
        new_v = v_walls
    elif orient == "V":
        if (wx, wy) in v_walls or (wx, wy - 1) in v_walls or (wx, wy + 1) in v_walls:
            return False
        if (wx, wy) in h_walls:
            return False
        new_h = h_walls
        new_v = v_walls | {(wx, wy)}
    else:
        return False

    return all(
        has_path_to_goal(seat, pos, new_h, new_v)
        for seat, pos in pawns.items()
    )
