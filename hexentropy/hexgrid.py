"""
hexentropy.hexgrid
~~~~~~~~~~~~~~~~~~
Axial and cube coordinate mathematics for pointy-topped hexagonal grids.
Supports coordinate conversions, distances, neighbor rings, pixel projection,
and cube rounding.
"""

from __future__ import annotations
import math
from typing import List, Tuple, Iterator, Sequence

# Axial coordinate: (q, r)
# Cube coordinate: (x, y, z) where x + y + z == 0
# x = q, z = r, y = -q - r

# 6 cardinal hex directions in axial coordinates (pointy-topped orientation)
# Ordered counter-clockwise starting from East
HEX_DIRECTIONS: Tuple[Tuple[int, int], ...] = (
    (1, 0),    # 0: East
    (1, -1),   # 1: North-East
    (0, -1),   # 2: North-West
    (-1, 0),   # 3: West
    (-1, 1),   # 4: South-West
    (0, 1),    # 5: South-East
)

DIRECTION_NAMES = ("E", "NE", "NW", "W", "SW", "SE")

DIRECTION_MAP = {
    "E": (1, 0),
    "NE": (1, -1),
    "NW": (0, -1),
    "W": (-1, 0),
    "SW": (-1, 1),
    "SE": (0, 1),
}


def axial_to_cube(q: int, r: int) -> Tuple[int, int, int]:
    """Convert axial coordinates (q, r) to cube coordinates (x, y, z)."""
    x = q
    z = r
    y = -x - z
    return x, y, z


def cube_to_axial(x: int, y: int, z: int) -> Tuple[int, int]:
    """Convert cube coordinates (x, y, z) to axial coordinates (q, r)."""
    return x, z


def hex_distance(a: Tuple[int, int], b: Tuple[int, int]) -> int:
    """
    Calculate the Manhattan-equivalent distance between two hexes in axial coordinates.
    Distance = max(|dx|, |dy|, |dz|) = (|dq| + |dq+dr| + |dr|) // 2.
    """
    ax, ay, az = axial_to_cube(a[0], a[1])
    bx, by, bz = axial_to_cube(b[0], b[1])
    return max(abs(ax - bx), abs(ay - by), abs(az - bz))


def get_neighbor(q: int, r: int, direction_idx: int) -> Tuple[int, int]:
    """Get the neighbor in the given direction index (0..5)."""
    dq, dr = HEX_DIRECTIONS[direction_idx % 6]
    return q + dq, r + dr


def get_neighbors(q: int, r: int) -> List[Tuple[int, int]]:
    """Return all 6 immediate neighbors of a hex (radius 1 ring)."""
    return [(q + dq, r + dr) for dq, dr in HEX_DIRECTIONS]


def get_ring(center_q: int, center_r: int, radius: int) -> List[Tuple[int, int]]:
    """
    Return all hexes at exact distance `radius` from the center hex.
    Returns empty list if radius <= 0.
    For radius = 1, returns 6 tiles.
    For radius = 2, returns 12 tiles.
    """
    if radius <= 0:
        return []
    
    results: List[Tuple[int, int]] = []
    # Start at radius steps in direction 4 (SW)
    # Direction 4 is (-1, 1)
    dq, dr = HEX_DIRECTIONS[4]
    curr_q = center_q + dq * radius
    curr_r = center_r + dr * radius

    # Walk 6 sides of the ring
    for side in range(6):
        step_dq, step_dr = HEX_DIRECTIONS[side]
        for _ in range(radius):
            results.append((curr_q, curr_r))
            curr_q += step_dq
            curr_r += step_dr

    return results


def get_spiral_range(center_q: int, center_r: int, max_radius: int) -> List[Tuple[int, int]]:
    """Return all hexes with distance <= max_radius from the center (spiral order)."""
    results: List[Tuple[int, int]] = [(center_q, center_r)]
    for r in range(1, max_radius + 1):
        results.extend(get_ring(center_q, center_r, r))
    return results


def hex_to_pixel(q: int, r: int, size: float, origin_x: float = 0.0, origin_y: float = 0.0) -> Tuple[float, float]:
    """
    Convert axial coordinates (q, r) to 2D pixel coordinates (x, y)
    for pointy-topped hexagons.
    """
    sqrt3 = math.sqrt(3.0)
    x = size * (sqrt3 * q + (sqrt3 / 2.0) * r) + origin_x
    y = size * (1.5 * r) + origin_y
    return x, y


def pixel_to_hex(px: float, py: float, size: float, origin_x: float = 0.0, origin_y: float = 0.0) -> Tuple[int, int]:
    """
    Convert pixel coordinates (px, py) to nearest axial hex coordinates (q, r)
    using cube coordinate rounding.
    """
    rel_x = px - origin_x
    rel_y = py - origin_y
    sqrt3 = math.sqrt(3.0)

    # Fractional axial coordinates
    q_frac = (sqrt3 / 3.0 * rel_x - (1.0 / 3.0) * rel_y) / size
    r_frac = ((2.0 / 3.0) * rel_y) / size

    return cube_round(q_frac, -q_frac - r_frac, r_frac)


def cube_round(frac_x: float, frac_y: float, frac_z: float) -> Tuple[int, int]:
    """Round fractional cube coordinates to nearest integer hex (q, r)."""
    rx = round(frac_x)
    ry = round(frac_y)
    rz = round(frac_z)

    x_diff = abs(rx - frac_x)
    y_diff = abs(ry - frac_y)
    z_diff = abs(rz - frac_z)

    if x_diff > y_diff and x_diff > z_diff:
        rx = -ry - rz
    elif y_diff > z_diff:
        ry = -rx - rz
    else:
        rz = -rx - ry

    return rx, rz


def get_hex_corners(center_x: float, center_y: float, size: float) -> List[Tuple[float, float]]:
    """
    Generate the 6 polygon vertices of a pointy-topped hexagon.
    Vertices start from top-right and go clockwise.
    """
    corners: List[Tuple[float, float]] = []
    for i in range(6):
        angle_deg = 60.0 * i - 30.0
        angle_rad = math.radians(angle_deg)
        x = center_x + size * math.cos(angle_rad)
        y = center_y + size * math.sin(angle_rad)
        corners.append((x, y))
    return corners


def hex_lerp(a: Tuple[int, int], b: Tuple[int, int], t: float) -> Tuple[int, int]:
    """Linearly interpolate between two hex coordinates in cube space."""
    ax, ay, az = axial_to_cube(a[0], a[1])
    bx, by, bz = axial_to_cube(b[0], b[1])
    return cube_round(
        ax + (bx - ax) * t,
        ay + (by - ay) * t,
        az + (bz - az) * t,
    )


def hex_line(a: Tuple[int, int], b: Tuple[int, int]) -> List[Tuple[int, int]]:
    """Return all hex coordinates on a straight line between hex a and hex b."""
    dist = hex_distance(a, b)
    if dist == 0:
        return [a]
    results: List[Tuple[int, int]] = []
    # Nudge slightly to prevent ambiguous rounding on hex edges
    ax, ay, az = axial_to_cube(a[0], a[1])
    bx, by, bz = axial_to_cube(b[0], b[1])
    
    nudge_x, nudge_y, nudge_z = 1e-6, 2e-6, -3e-6
    for i in range(dist + 1):
        t = i / float(dist)
        rx, rz = cube_round(
            (ax + nudge_x) + (bx - ax) * t,
            (ay + nudge_y) + (by - ay) * t,
            (az + nudge_z) + (bz - az) * t,
        )
        results.append((rx, rz))
    return results
