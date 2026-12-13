"""
Unit tests for enemy AI heuristic scoring functions, entropy-following pathfinding,
and pluggable strategy execution.
"""

import pytest
from hexentropy.world import World, STATE_OPEN, STATE_WALL
from hexentropy.entities import Enemy, Player
from hexentropy.ai import (
    execute_enemy_turn,
    register_ai,
    AIResult,
    chaos_wraith_strategy,
    guardian_drone_strategy,
    entropy_spider_strategy,
)
from hexentropy.hexgrid import get_neighbors, hex_distance


def test_chaos_wraith_climbs_highest_entropy():
    """Chaos Wraith must choose the neighbor tile with maximum entropy."""
    world = World(seed=555)
    world.ensure_area(0, 0, 3)

    enemy = Enemy(id="wraith_1", enemy_type="chaos_wraith", q=0, r=0)
    player = Player(q=10, r=10)  # Far away

    # Set all neighbors to low entropy except one peak
    neighbors = get_neighbors(0, 0)
    for idx, (nq, nr) in enumerate(neighbors):
        t = world.get_tile(nq, nr)
        t.entropy = 2.0
        t.state = STATE_OPEN
        world.set_tile(t)

    # Highest entropy tile
    target_neighbor = neighbors[2]  # NW: (0, -1)
    peak_tile = world.get_tile(*target_neighbor)
    peak_tile.entropy = 8.4
    world.set_tile(peak_tile)

    result = execute_enemy_turn(enemy, world, player, [enemy])
    assert (result.next_q, result.next_r) == target_neighbor
    assert not result.attacked_player


def test_chaos_wraith_attacks_adjacent_player():
    """Chaos Wraith must attack an adjacent player."""
    world = World(seed=555)
    enemy = Enemy(id="wraith_1", enemy_type="chaos_wraith", q=0, r=0)
    player = Player(q=1, r=0)  # Adjacent (dist 1)

    result = execute_enemy_turn(enemy, world, player, [enemy])
    assert result.attacked_player
    assert (result.next_q, result.next_r) == (1, 0)


def test_guardian_drone_seeks_calmest_ground():
    """Guardian Drone patrols toward lowest entropy terrain."""
    world = World(seed=777)
    world.ensure_area(0, 0, 3)

    enemy = Enemy(id="drone_1", enemy_type="guardian_drone", q=0, r=0)
    player = Player(q=20, r=20)  # Far away

    neighbors = get_neighbors(0, 0)
    for nq, nr in neighbors:
        t = world.get_tile(nq, nr)
        t.entropy = 6.0
        t.state = STATE_OPEN
        world.set_tile(t)

    # Calmest tile
    calm_neighbor = neighbors[4]  # SW
    calm_tile = world.get_tile(*calm_neighbor)
    calm_tile.entropy = 0.5
    world.set_tile(calm_tile)

    result = execute_enemy_turn(enemy, world, player, [enemy])
    assert (result.next_q, result.next_r) == calm_neighbor


def test_entropy_spider_leaves_web_trap():
    """Entropy Spider must deposit high-entropy side effect on vacated tile."""
    world = World(seed=888)
    world.ensure_area(0, 0, 3)

    enemy = Enemy(id="spider_1", enemy_type="entropy_spider", q=0, r=0)
    player = Player(q=15, r=15)

    for nq, nr in get_neighbors(0, 0):
        t = world.get_tile(nq, nr)
        t.entropy = 4.0
        t.state = STATE_OPEN
        world.set_tile(t)

    result = execute_enemy_turn(enemy, world, player, [enemy])
    assert result.side_effects is not None
    assert "entomb_tile" in result.side_effects
    assert result.side_effects["entomb_tile"] == (0, 0)
    assert result.side_effects.get("entropy_boost", 0) > 0


def test_pluggable_ai_registration():
    """Verify custom AI strategy can be registered and dispatched cleanly."""
    custom_called = []

    def mock_strategy(e, w, p, others):
        custom_called.append(e.id)
        return AIResult(next_q=e.q + 1, next_r=e.r)

    register_ai("custom_void_walker", mock_strategy)

    custom_enemy = Enemy(id="void_99", enemy_type="custom_void_walker", q=2, r=2)
    world = World(seed=101)
    player = Player(q=0, r=0)

    result = execute_enemy_turn(custom_enemy, world, player, [custom_enemy])
    assert "void_99" in custom_called
    assert (result.next_q, result.next_r) == (3, 2)
