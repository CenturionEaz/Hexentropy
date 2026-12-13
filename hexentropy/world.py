"""
hexentropy.world
~~~~~~~~~~~~~~~~
Infinite, chunked procedural hex world generation with deterministic noise,
biome distributions, resource seeding, and LRU memory management.
"""

from __future__ import annotations
import math
import hashlib
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Dict, Tuple, Optional, List, Set, Any

from hexentropy.hexgrid import (
    hex_distance,
    get_neighbors,
    get_ring,
    get_spiral_range,
)
from hexentropy.config import BIOMES, BiomeConfig, GameConfig


# Tile State constants
STATE_OPEN = 0
STATE_WALL = 1

# Resource types
RESOURCE_NONE = "none"
RESOURCE_ENERGY = "energy_shard"
RESOURCE_STABILIZER = "stabilizer_cell"
RESOURCE_CATALYST = "void_catalyst"


@dataclass
class Tile:
    q: int
    r: int
    biome: str
    entropy: float
    state: int = STATE_OPEN
    anchored: bool = False
    stability_history: int = 0  # Turns unchanged
    resource: str = RESOURCE_NONE
    danger: float = 0.0
    cracking_timer: float = 0.0

    @property
    def is_wall(self) -> bool:
        return self.state == STATE_WALL

    @property
    def is_open(self) -> bool:
        return self.state == STATE_OPEN

    def to_dict(self) -> Dict[str, Any]:
        return {
            "q": self.q,
            "r": self.r,
            "biome": self.biome,
            "entropy": round(self.entropy, 4),
            "state": self.state,
            "anchored": self.anchored,
            "stability_history": self.stability_history,
            "resource": self.resource,
            "danger": round(self.danger, 4),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Tile:
        return cls(
            q=data["q"],
            r=data["r"],
            biome=data["biome"],
            entropy=float(data["entropy"]),
            state=int(data["state"]),
            anchored=bool(data.get("anchored", False)),
            stability_history=int(data.get("stability_history", 0)),
            resource=data.get("resource", RESOURCE_NONE),
            danger=float(data.get("danger", 0.0)),
        )


class DeterministicNoise2D:
    """
    Zero-dependency, multi-octave 2D gradient/value noise with cubic smoothing.
    Fully deterministic given a 64-bit integer seed.
    """

    def __init__(self, seed: int):
        self.seed = int(seed) & 0xFFFFFFFFFFFFFFFF
        # Generate pseudo-random permutation table of 512 entries
        perm = list(range(256))
        # Knuth shuffle using deterministic LCG
        state = self.seed
        for i in range(255, 0, -1):
            state = (state * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
            j = (state >> 32) % (i + 1)
            perm[i], perm[j] = perm[j], perm[i]
        self.perm = perm + perm

    @staticmethod
    def _fade(t: float) -> float:
        # 6t^5 - 15t^4 + 10t^3 smoothstep
        return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)

    def _grad(self, hash_val: int, x: float, y: float) -> float:
        h = hash_val & 7
        u = x if h < 4 else y
        v = y if h < 4 else x
        return (u if (h & 1) == 0 else -u) + (v if (h & 2) == 0 else -v)

    def noise2d(self, x: float, y: float) -> float:
        """Evaluate 2D Perlin-style gradient noise in range [-1.0, 1.0]."""
        xi = math.floor(x)
        yi = math.floor(y)

        xf = x - xi
        yf = y - yi

        X = xi & 255
        Y = yi & 255

        u = self._fade(xf)
        v = self._fade(yf)

        p = self.perm
        aa = p[p[X] + Y]
        ab = p[p[X] + Y + 1]
        ba = p[p[X + 1] + Y]
        bb = p[p[X + 1] + Y + 1]

        x1 = self._lerp(self._grad(aa, xf, yf), self._grad(ba, xf - 1.0, yf), u)
        x2 = self._lerp(self._grad(ab, xf, yf - 1.0), self._grad(bb, xf - 1.0, yf - 1.0), u)

        return self._lerp(x1, x2, v)

    @staticmethod
    def _lerp(a: float, b: float, t: float) -> float:
        return a + t * (b - a)

    def fbm(self, x: float, y: float, octaves: int = 3, lacunarity: float = 2.0, persistence: float = 0.5) -> float:
        """Fractal Brownian Motion for rich organic terrain contours."""
        total = 0.0
        frequency = 1.0
        amplitude = 1.0
        max_val = 0.0

        for _ in range(octaves):
            total += self.noise2d(x * frequency, y * frequency) * amplitude
            max_val += amplitude
            amplitude *= persistence
            frequency *= lacunarity

        return total / max_val if max_val > 0 else 0.0


def deterministic_unit_hash(seed: int, q: int, r: int, salt: str = "") -> float:
    """Compute a deterministic pseudo-random float in [0.0, 1.0) for a specific hex coordinate."""
    data = f"{seed}:{q}:{r}:{salt}".encode("utf-8")
    digest = hashlib.sha256(data).digest()
    int_val = int.from_bytes(digest[:8], byteorder="big")
    return (int_val & 0xFFFFFFFFFFFFFFFF) / float(0x10000000000000000)


class World:
    """
    Infinite, procedurally generated hex world governed by seed and noise fields.
    Organizes tiles into axial chunks with LRU memory caching.
    """

    CHUNK_SIZE = 16  # 16x16 axial block per chunk

    def __init__(self, seed: int = 1337, config: Optional[GameConfig] = None):
        self.seed = int(seed)
        self.config = config or GameConfig()

        # Two decoupled noise fields for biome distribution & terrain density
        self.noise_biome = DeterministicNoise2D(self.seed ^ 0x55AA55AA55AA55AA)
        self.noise_entropy = DeterministicNoise2D(self.seed ^ 0xA55A3C3CA55A3C3C)

        # LRU Chunk Cache: (chunk_q, chunk_r) -> Dict[(q, r), Tile]
        self.chunks: OrderedDict[Tuple[int, int], Dict[Tuple[int, int], Tile]] = OrderedDict()
        self.max_cached_chunks = self.config.max_cached_chunks

        # Active tile registry for fast cellular automaton simulation queries
        self.active_tiles: Dict[Tuple[int, int], Tile] = {}

    def _chunk_coords(self, q: int, r: int) -> Tuple[int, int]:
        """Convert world axial coordinate to chunk coordinate."""
        return q // self.CHUNK_SIZE, r // self.CHUNK_SIZE

    def _generate_chunk(self, cq: int, cr: int) -> Dict[Tuple[int, int], Tile]:
        """Procedurally generate all tiles within a single chunk."""
        chunk_tiles: Dict[Tuple[int, int], Tile] = {}
        start_q = cq * self.CHUNK_SIZE
        start_r = cr * self.CHUNK_SIZE

        for q in range(start_q, start_q + self.CHUNK_SIZE):
            for r in range(start_r, start_r + self.CHUNK_SIZE):
                chunk_tiles[(q, r)] = self._generate_tile(q, r)

        return chunk_tiles

    def _determine_biome(self, q: int, r: int, dist: int) -> str:
        """Determine biome deterministically from 2D noise and distance."""
        # The immediate safe starting zone is always calm Crystal Fields
        if dist <= 5:
            return "crystal_fields"

        # Continuous noise sampling
        scale = 0.04
        val1 = self.noise_biome.fbm(q * scale, r * scale, octaves=2)
        val2 = self.noise_biome.fbm(q * scale + 100.0, r * scale + 100.0, octaves=2)

        # Quadrant mapping across the two noise fields
        if val1 >= 0.0 and val2 >= 0.0:
            return "crystal_fields"
        elif val1 < 0.0 and val2 >= 0.0:
            return "ash_region"
        elif val1 < 0.0 and val2 < 0.0:
            return "flux_ocean"
        else:
            return "golden_hive"

    def _generate_tile(self, q: int, r: int) -> Tile:
        """Create a single deterministic tile based on its coordinate and world seed."""
        dist = hex_distance((0, 0), (q, r))
        biome_name = self._determine_biome(q, r, dist)
        biome_cfg = BIOMES.get(biome_name, BIOMES["crystal_fields"])

        # Spawn origin (0, 0) is guaranteed calm open ground
        if q == 0 and r == 0:
            return Tile(
                q=q,
                r=r,
                biome="crystal_fields",
                entropy=1.0,
                state=STATE_OPEN,
                resource=RESOURCE_NONE,
                danger=0.0,
            )

        # Base entropy from noise in range [1.0, 4.5]
        noise_val = self.noise_entropy.fbm(q * 0.08, r * 0.08, octaves=3)
        # Normalized from [-1, 1] to [0, 1]
        norm_noise = (noise_val + 1.0) * 0.5

        # Distance gradient: farther regions have naturally higher baseline instability
        dist_factor = min(2.5, dist * 0.04)
        base_entropy = 1.0 + norm_noise * 3.5 + dist_factor

        # Natural barrier formation: scattered wall features at higher depths
        initial_state = STATE_OPEN
        if dist > 6 and norm_noise > 0.88 and (base_entropy >= biome_cfg.collapse_threshold or norm_noise > 0.92):
            initial_state = STATE_WALL
            base_entropy = max(base_entropy, 9.0)

        # Resource generation
        resource = RESOURCE_NONE
        if initial_state == STATE_OPEN:
            res_roll = deterministic_unit_hash(self.seed, q, r, "resource")
            threshold = 0.06 * biome_cfg.resource_multiplier
            if res_roll < threshold:
                kind_roll = deterministic_unit_hash(self.seed, q, r, "res_type")
                if kind_roll < 0.65:
                    resource = RESOURCE_ENERGY
                elif kind_roll < 0.90:
                    resource = RESOURCE_STABILIZER
                else:
                    resource = RESOURCE_CATALYST

        # Danger score
        danger = min(1.0, (dist / 60.0) + (norm_noise * 0.2))

        return Tile(
            q=q,
            r=r,
            biome=biome_name,
            entropy=min(9.0, max(0.0, base_entropy)),
            state=initial_state,
            resource=resource,
            danger=danger,
        )

    def get_tile(self, q: int, r: int) -> Tile:
        """Fetch tile, generating chunk lazily if not currently in cache."""
        # Check active tiles first
        if (q, r) in self.active_tiles:
            return self.active_tiles[(q, r)]

        cq, cr = self._chunk_coords(q, r)
        chunk_key = (cq, cr)

        if chunk_key not in self.chunks:
            self.chunks[chunk_key] = self._generate_chunk(cq, cr)
            self._evict_old_chunks()

        # Mark as recently used
        self.chunks.move_to_end(chunk_key)
        tile = self.chunks[chunk_key][(q, r)]
        return tile

    def set_tile(self, tile: Tile) -> None:
        """Update or register a tile in both chunk storage and active tile registry."""
        cq, cr = self._chunk_coords(tile.q, tile.r)
        chunk_key = (cq, cr)
        if chunk_key not in self.chunks:
            self.chunks[chunk_key] = self._generate_chunk(cq, cr)
        self.chunks[chunk_key][(tile.q, tile.r)] = tile
        self.active_tiles[(tile.q, tile.r)] = tile

    def ensure_area(self, center_q: int, center_r: int, radius: int) -> Dict[Tuple[int, int], Tile]:
        """
        Ensure all tiles within `radius` hex-distance of the center are loaded
        into the active tile map.
        """
        loaded: Dict[Tuple[int, int], Tile] = {}
        for q, r in get_spiral_range(center_q, center_r, radius):
            tile = self.get_tile(q, r)
            self.active_tiles[(q, r)] = tile
            loaded[(q, r)] = tile
        return loaded

    def prune_active_tiles(self, center_q: int, center_r: int, max_keep_radius: int = 25) -> None:
        """Prune active tile cache to avoid unbounded memory while maintaining chunk storage."""
        to_remove = [
            coords for coords in self.active_tiles
            if hex_distance((center_q, center_r), coords) > max_keep_radius
        ]
        for coords in to_remove:
            del self.active_tiles[coords]

    def _evict_old_chunks(self) -> None:
        """Evict oldest chunks if cache size exceeds limit."""
        while len(self.chunks) > self.max_cached_chunks:
            self.chunks.popitem(last=False)
