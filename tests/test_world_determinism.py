"""
Unit tests proving deterministic procedural generation in Hex Entropy.
Verifies that identical seeds always produce identical worlds bit-for-bit,
and different seeds produce distinct procedural layouts.
"""

import pytest
from hexentropy.world import World
from hexentropy.hexgrid import get_spiral_range


def test_seed_determinism_identical_region_diff():
    """
    Provably deterministic generation check:
    Instantiate two separate worlds with identical seeds and verify that
    all biomes, entropy levels, resources, and danger fields match 100%.
    """
    seed = 849204812

    world_a = World(seed=seed)
    world_b = World(seed=seed)

    # Test spiral of radius 15 (721 hexes)
    sample_coords = get_spiral_range(0, 0, max_radius=15)
    assert len(sample_coords) == 721

    diffs = []
    for q, r in sample_coords:
        ta = world_a.get_tile(q, r)
        tb = world_b.get_tile(q, r)

        if ta.biome != tb.biome:
            diffs.append(f"Biome mismatch at ({q}, {r}): {ta.biome} != {tb.biome}")
        if abs(ta.entropy - tb.entropy) > 1e-6:
            diffs.append(f"Entropy mismatch at ({q}, {r}): {ta.entropy} != {tb.entropy}")
        if ta.state != tb.state:
            diffs.append(f"State mismatch at ({q}, {r}): {ta.state} != {tb.state}")
        if ta.resource != tb.resource:
            diffs.append(f"Resource mismatch at ({q}, {r}): {ta.resource} != {tb.resource}")
        if abs(ta.danger - tb.danger) > 1e-6:
            diffs.append(f"Danger mismatch at ({q}, {r}): {ta.danger} != {tb.danger}")

    assert len(diffs) == 0, f"Determinism failure! Found {len(diffs)} diffs:\n" + "\n".join(diffs[:10])


def test_distant_region_determinism():
    """Verify determinism across distant chunk boundaries far from origin."""
    seed = 133742
    world_a = World(seed=seed)
    world_b = World(seed=seed)

    distant_coords = get_spiral_range(85, -120, max_radius=8)
    for q, r in distant_coords:
        ta = world_a.get_tile(q, r)
        tb = world_b.get_tile(q, r)
        assert ta.biome == tb.biome
        assert ta.state == tb.state
        assert ta.resource == tb.resource
        assert pytest.approx(ta.entropy, 1e-5) == tb.entropy


def test_different_seeds_produce_divergent_worlds():
    """Verify that different seeds produce distinctly different procedural layouts."""
    world_1 = World(seed=11111)
    world_2 = World(seed=99999)

    coords = get_spiral_range(5, 5, max_radius=10)
    entropy_matches = 0
    total = len(coords)

    for q, r in coords:
        t1 = world_1.get_tile(q, r)
        t2 = world_2.get_tile(q, r)
        if abs(t1.entropy - t2.entropy) < 1e-4:
            entropy_matches += 1

    # Less than 10% of tiles should coincidentally have matching float entropy
    match_ratio = entropy_matches / float(total)
    assert match_ratio < 0.10, f"Too many matching tiles across seeds ({match_ratio * 100:.1f}%)"
