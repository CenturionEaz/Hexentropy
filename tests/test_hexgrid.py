"""
Unit tests for hex coordinate math, neighbor rings, distances, and pixel projection.
"""

import math
import pytest
from hexentropy.hexgrid import (
    axial_to_cube,
    cube_to_axial,
    hex_distance,
    get_neighbor,
    get_neighbors,
    get_ring,
    get_spiral_range,
    hex_to_pixel,
    pixel_to_hex,
    cube_round,
    hex_line,
    HEX_DIRECTIONS,
)


def test_coordinate_conversion_and_invariants():
    """Verify axial <-> cube conversion and invariant x + y + z == 0."""
    test_coords = [(0, 0), (1, 0), (0, 1), (-1, 2), (5, -3), (-10, -10)]
    for q, r in test_coords:
        x, y, z = axial_to_cube(q, r)
        assert x + y + z == 0, f"Invariant violated for ({q}, {r}): {x}+{y}+{z} != 0"
        back_q, back_r = cube_to_axial(x, y, z)
        assert (back_q, back_r) == (q, r), "Roundtrip conversion failed"


def test_hex_distance():
    """Verify distance calculations and metric properties."""
    assert hex_distance((0, 0), (0, 0)) == 0
    assert hex_distance((0, 0), (1, 0)) == 1
    assert hex_distance((0, 0), (0, 1)) == 1
    assert hex_distance((0, 0), (-1, 1)) == 1

    # Distance to ring 2
    assert hex_distance((0, 0), (2, 0)) == 2
    assert hex_distance((0, 0), (1, 1)) == 2
    assert hex_distance((0, 0), (-2, 2)) == 2

    # Triangle inequality: d(A, C) <= d(A, B) + d(B, C)
    a, b, c = (3, -2), (0, 4), (-5, 1)
    assert hex_distance(a, c) <= hex_distance(a, b) + hex_distance(b, c)


def test_neighbors():
    """Verify neighbor generation returns exactly 6 unique adjacent hexes."""
    origin_neighbors = get_neighbors(0, 0)
    assert len(origin_neighbors) == 6
    assert len(set(origin_neighbors)) == 6

    for n in origin_neighbors:
        assert hex_distance((0, 0), n) == 1

    # Arbitrary center
    center = (7, -4)
    c_neighbors = get_neighbors(*center)
    assert len(c_neighbors) == 6
    for n in c_neighbors:
        assert hex_distance(center, n) == 1


def test_rings_and_spirals():
    """
    Verify rings and spirals match exact mathematical hex counts:
    - Ring R has 6 * R tiles (R > 0)
    - Spiral range of radius R has 1 + 3 * R * (R + 1) tiles
    """
    center = (2, -3)

    # Ring 1: 6 tiles at exact dist 1
    ring1 = get_ring(center[0], center[1], 1)
    assert len(ring1) == 6
    assert len(set(ring1)) == 6
    for t in ring1:
        assert hex_distance(center, t) == 1

    # Ring 2: 12 tiles at exact dist 2
    ring2 = get_ring(center[0], center[1], 2)
    assert len(ring2) == 12
    assert len(set(ring2)) == 12
    for t in ring2:
        assert hex_distance(center, t) == 2

    # Ring 3: 18 tiles
    ring3 = get_ring(center[0], center[1], 3)
    assert len(ring3) == 18

    # Spiral range: 1 + 3 * 2 * 3 = 19 tiles for radius 2
    spiral2 = get_spiral_range(center[0], center[1], 2)
    assert len(spiral2) == 19
    assert len(set(spiral2)) == 19


def test_pixel_conversions():
    """Verify roundtrip conversion from hex coordinates to pixel space and back."""
    hex_size = 36.0
    for q in range(-5, 6):
        for r in range(-5, 6):
            px, py = hex_to_pixel(q, r, hex_size)
            recon_q, recon_r = pixel_to_hex(px, py, hex_size)
            assert (recon_q, recon_r) == (q, r), f"Mismatch at ({q}, {r}) -> recon ({recon_q}, {recon_r})"


def test_hex_line():
    """Verify straight line drawing across hex grid."""
    line = hex_line((0, 0), (3, 0))
    assert len(line) == 4
    assert line[0] == (0, 0)
    assert line[-1] == (3, 0)
    for i in range(len(line) - 1):
        assert hex_distance(line[i], line[i + 1]) == 1
