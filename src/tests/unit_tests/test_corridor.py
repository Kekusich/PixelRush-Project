import pytest

from shared.corridor import (
    Wall,
    is_goal_reached,
    is_blocked,
    get_valid_pawn_moves,
    has_path_to_goal,

)


# Игрок первого места побеждает при достижении верхнего края
def test_goal_reached_seat_zero():
    assert is_goal_reached(0, 4, 0)


# Игрок второго места побеждает при достижении нижнего края
def test_goal_reached_seat_one():
    assert is_goal_reached(1, 4, 8)


# Игрок третьего места побеждает при достижении правого края
def test_goal_reached_seat_two():
    assert is_goal_reached(2, 8, 4)


# Игрок четвертого места побеждает при достижении левого края
def test_goal_reached_seat_three():
    assert is_goal_reached(3, 0, 4)


# Игрок не должен побеждать, находясь в центре поля
def test_goal_not_reached_in_center():
    assert not is_goal_reached(0, 4, 4)


# Игрок не может выйти за границы игрового поля
def test_move_outside_board_is_blocked():
    assert is_blocked(4, 0, 4, -1, set(), set())


# Стена должна блокировать движение через нее
def test_horizontal_wall_blocks_movement():
    h_walls = {(4, 4)}

    assert is_blocked(
        4, 4, 4, 5,
        h_walls,
        set()
    )


# Игрок не может переместиться на занятую клетку
def test_move_to_occupied_cell_is_not_allowed():
    pawns = {
        0: (4, 4),
        1: (4, 5),
    }

    moves = get_valid_pawn_moves(
        0, pawns, set(), set()
    )

    assert (4, 5) not in moves


# Игрок может перепрыгнуть другого игрока
def test_player_can_jump_over_opponent():
    pawns = {
        0: (4, 4),
        1: (4, 5),
    }

    moves = get_valid_pawn_moves(
        0, pawns, set(), set()
    )

    assert (4, 6) in moves


# Система не должна разрешать стену,
# полностью перекрывающую путь к финишу
def test_wall_cannot_block_all_paths():
    pawns = {
        0: (4, 4),
    }

    walls = {
        (x, 3) for x in range(8)
    }

    assert not has_path_to_goal(
        0, (4, 4), walls, set()
    )
