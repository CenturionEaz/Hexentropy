"""
Unit tests for entropy simulation mathematics, movement perturbation rules,
cellular automaton tick updates, wall collapse thresholds, and anchor immutability.
"""

import pytest
from hexentropy.config import GameConfig, BIOMES
from hexentropy.world import World, Tile, STATE_OPEN, STATE_WALL
from hexentropy.entropy import EntropySimulator, clamp
from hexentropy.hexgrid import get_ring, get_neighbors
from hexentropy.weather import create_zero_frost, create_entropy_rain


def test_movement_entropy_perturbation_rule():
    """
    Verify the non-negotiable movement entropy rule:
      - Moved-to target tile: +2
      - Ring 1 (dist 1): +1
      - Ring 2 (dist 2): -1
    """
    config = GameConfig()
    sim = EntropySimulator(config)
    world = World(seed=999, config=config)

    target_q, target_r = 5, 5
    world.ensure_area(target_q, target_r, 4)

    # Reset tiles to known baseline of 4.0
    for q, r in world.active_tiles.keys():
        t = world.get_tile(q, r)
        t.entropy = 4.0
        t.state = STATE_OPEN
        t.anchored = False
        world.set_tile(t)

    # Apply movement perturbation
    deltas, events = sim.apply_movement_perturbation(world, target_q, target_r)

    # 1. Target tile must be exactly 4.0 + 2.0 = 6.0
    target_tile = world.get_tile(target_q, target_r)
    assert pytest.approx(target_tile.entropy, 0.001) == 6.0
    assert pytest.approx(deltas[(target_q, target_r)], 0.001) == 2.0

    # 2. Ring 1 (6 tiles) must all be 4.0 + 1.0 = 5.0
    ring1 = get_ring(target_q, target_r, 1)
    assert len(ring1) == 6
    for nq, nr in ring1:
        tile = world.get_tile(nq, nr)
        assert pytest.approx(tile.entropy, 0.001) == 5.0
        assert pytest.approx(deltas[(nq, nr)], 0.001) == 1.0

    # 3. Ring 2 (12 tiles) must all be 4.0 - 1.0 = 3.0
    ring2 = get_ring(target_q, target_r, 2)
    assert len(ring2) == 12
    for nq, nr in ring2:
        tile = world.get_tile(nq, nr)
        assert pytest.approx(tile.entropy, 0.001) == 3.0
        assert pytest.approx(deltas[(nq, nr)], 0.001) == -1.0


def test_entropy_bounds_clamping():
    """Verify that entropy values never exceed 9.0 or drop below 0.0."""
    config = GameConfig()
    sim = EntropySimulator(config)
    world = World(seed=123, config=config)

    # Target tile starting at 8.5 (+2 should clamp to 9.0)
    t1 = world.get_tile(0, 0)
    t1.entropy = 8.5
    world.set_tile(t1)

    sim.apply_movement_perturbation(world, 0, 0)
    assert world.get_tile(0, 0).entropy <= 9.0
    assert pytest.approx(world.get_tile(0, 0).entropy, 0.001) == 9.0

    # Ring 2 tile starting at 0.5 (-1 should clamp to 0.0)
    r2_tile_pos = get_ring(0, 0, 2)[0]
    t2 = world.get_tile(*r2_tile_pos)
    t2.entropy = 0.5
    world.set_tile(t2)

    sim.apply_movement_perturbation(world, 0, 0)
    assert world.get_tile(*r2_tile_pos).entropy >= 0.0
    assert pytest.approx(world.get_tile(*r2_tile_pos).entropy, 0.001) == 0.0


def test_wall_collapse_and_dissolution_transitions():
    """Verify that entropy >= 9.0 collapses to WALL, and <= 1.0 dissolves to OPEN."""
    config = GameConfig()
    sim = EntropySimulator(config)
    world = World(seed=456, config=config)
    world.ensure_area(0, 0, 5)

    # Setup high-entropy tile that will cross collapse threshold on tick
    tile_to_collapse = world.get_tile(1, 0)
    tile_to_collapse.entropy = 8.95
    tile_to_collapse.state = STATE_OPEN
    world.set_tile(tile_to_collapse)

    # High neighbor average to trigger spread increase
    for nq, nr in get_neighbors(1, 0):
        n = world.get_tile(nq, nr)
        n.entropy = 9.0
        world.set_tile(n)

    events = sim.tick(world, center_q=0, center_r=0, turn_number=1, active_radius=3)

    # Check tile collapsed into WALL
    collapsed_tile = world.get_tile(1, 0)
    assert collapsed_tile.state == STATE_WALL
    assert any(e.event_type == "collapse" and (e.q, e.r) == (1, 0) for e in events)

    # Now test dissolution: set wall with very low entropy (0.5) surrounded by 0.0
    wall_to_dissolve = world.get_tile(0, 1)
    wall_to_dissolve.entropy = 0.5
    wall_to_dissolve.state = STATE_WALL
    world.set_tile(wall_to_dissolve)

    for nq, nr in get_neighbors(0, 1):
        n = world.get_tile(nq, nr)
        n.entropy = 0.0
        world.set_tile(n)

    dissolve_events = sim.tick(world, center_q=0, center_r=0, turn_number=2, active_radius=3)
    dissolved_tile = world.get_tile(0, 1)
    assert dissolved_tile.state == STATE_OPEN
    assert any(e.event_type == "dissolve" and (e.q, e.r) == (0, 1) for e in dissolve_events)


def test_anchor_immutability():
    """Verify anchored tiles are immune to perturbation and cellular updates."""
    config = GameConfig()
    sim = EntropySimulator(config)
    world = World(seed=789, config=config)
    world.ensure_area(0, 0, 4)

    anchored_tile = world.get_tile(0, 0)
    anchored_tile.entropy = 3.1415
    anchored_tile.state = STATE_OPEN
    anchored_tile.anchored = True
    world.set_tile(anchored_tile)

    # Movement onto anchored tile must NOT change its entropy
    sim.apply_movement_perturbation(world, 0, 0)
    assert pytest.approx(world.get_tile(0, 0).entropy, 0.0001) == 3.1415

    # Surround by 9.0 entropy and tick simulation
    for nq, nr in get_neighbors(0, 0):
        n = world.get_tile(nq, nr)
        n.entropy = 9.0
        world.set_tile(n)

    sim.tick(world, center_q=0, center_r=0, turn_number=1, active_radius=3)

    # Anchored tile must remain intact and unchanged
    assert pytest.approx(world.get_tile(0, 0).entropy, 0.0001) == 3.1415
    assert world.get_tile(0, 0).state == STATE_OPEN


def test_zero_frost_weather_freezes_simulation():
    """Verify Zero Frost weather completely halts cellular automaton entropy updates."""
    config = GameConfig()
    sim = EntropySimulator(config)
    world = World(seed=321, config=config)
    world.ensure_area(0, 0, 4)

    test_tile = world.get_tile(1, 1)
    test_tile.entropy = 4.5
    world.set_tile(test_tile)

    frost = create_zero_frost(duration=5)
    events = sim.tick(world, center_q=0, center_r=0, turn_number=1, weather_modifier=frost)

    assert pytest.approx(world.get_tile(1, 1).entropy, 0.001) == 4.5
    assert any(e.event_type == "weather_tick" for e in events)
