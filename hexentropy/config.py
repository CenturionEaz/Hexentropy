"""
hexentropy.config
~~~~~~~~~~~~~~~~~
Game configuration, simulation balance parameters, biome tables,
difficulty curves, and JSON serialization.
"""

from __future__ import annotations
import json
import os
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, Tuple


@dataclass
class BiomeConfig:
    name: str
    display_name: str
    description: str
    spread_rate: float
    decay_rate: float
    collapse_threshold: float = 9.0
    dissolve_threshold: float = 1.0
    resource_multiplier: float = 1.0
    flux_period: int = 0  # > 0 means neighbor rotation every N turns
    base_color_hsv: Tuple[float, float, float] = (0.5, 0.5, 0.2)


# The four core procedural biomes with distinct simulation mechanics
BIOMES: Dict[str, BiomeConfig] = {
    "crystal_fields": BiomeConfig(
        name="crystal_fields",
        display_name="Crystal Fields",
        description="Entropy spreads sluggishly through crystalline lattice. Rewards patient calculation.",
        spread_rate=0.05,
        decay_rate=0.04,
        collapse_threshold=9.0,
        dissolve_threshold=1.0,
        resource_multiplier=1.0,
        flux_period=0,
        base_color_hsv=(0.55, 0.8, 0.25),  # Cyan / crystalline
    ),
    "ash_region": BiomeConfig(
        name="ash_region",
        display_name="Ash Region",
        description="Volatile thermal crust. Walls form aggressively at lower entropy thresholds.",
        spread_rate=0.18,
        decay_rate=0.02,
        collapse_threshold=8.0,  # Walls collapse sooner
        dissolve_threshold=1.2,
        resource_multiplier=0.8,
        flux_period=0,
        base_color_hsv=(0.05, 0.7, 0.2),  # Rust / charcoal
    ),
    "flux_ocean": BiomeConfig(
        name="flux_ocean",
        display_name="Flux Ocean",
        description="Non-Euclidean currents. Neighbor adjacency rotates dynamically every 8 turns.",
        spread_rate=0.15,
        decay_rate=0.05,
        collapse_threshold=9.0,
        dissolve_threshold=1.0,
        resource_multiplier=1.2,
        flux_period=8,  # Adjacency shifts periodically
        base_color_hsv=(0.75, 0.8, 0.25),  # Deep violet / indigo
    ),
    "golden_hive": BiomeConfig(
        name="golden_hive",
        display_name="Golden Hive",
        description="Abundant bio-mechanical nodes. Heavily elevated energy resource density.",
        spread_rate=0.12,
        decay_rate=0.06,
        collapse_threshold=9.0,
        dissolve_threshold=1.0,
        resource_multiplier=2.5,
        flux_period=0,
        base_color_hsv=(0.14, 0.9, 0.3),  # Warm amber / gold
    ),
}


@dataclass
class DifficultyTier:
    min_depth: int
    max_depth: int
    name: str
    features: Tuple[str, ...]
    enemy_spawn_rate: float
    weather_chance: float
    time_anomaly: bool = False


# Depth progression table matching Section 9 specifications
DIFFICULTY_TABLE: Tuple[DifficultyTier, ...] = (
    DifficultyTier(
        min_depth=1,
        max_depth=5,
        name="Basic Entropy",
        features=("Single Biome", "Basic Movement Physics"),
        enemy_spawn_rate=0.0,
        weather_chance=0.0,
        time_anomaly=False,
    ),
    DifficultyTier(
        min_depth=6,
        max_depth=10,
        name="Multiple Biomes",
        features=("Dynamic Biome Shifts", "Terrain Modifiers"),
        enemy_spawn_rate=0.04,
        weather_chance=0.0,
        time_anomaly=False,
    ),
    DifficultyTier(
        min_depth=11,
        max_depth=20,
        name="Moving Enemies",
        features=("Chaos Wraiths", "Guardian Drones", "Entropy Spiders"),
        enemy_spawn_rate=0.10,
        weather_chance=0.05,
        time_anomaly=False,
    ),
    DifficultyTier(
        min_depth=21,
        max_depth=35,
        name="Dynamic Weather",
        features=("Entropy Rain", "Zero Frost", "Resonance", "Glitch Storms"),
        enemy_spawn_rate=0.16,
        weather_chance=0.25,
        time_anomaly=False,
    ),
    DifficultyTier(
        min_depth=36,
        max_depth=50,
        name="Time Anomalies",
        features=("Temporal CA Jitters", "Rapid Collapses", "High Instability"),
        enemy_spawn_rate=0.22,
        weather_chance=0.35,
        time_anomaly=True,
    ),
    DifficultyTier(
        min_depth=51,
        max_depth=999999,
        name="Endless Entropy",
        features=("Full Combined Systems", "Maximum Chaos"),
        enemy_spawn_rate=0.28,
        weather_chance=0.45,
        time_anomaly=True,
    ),
)


def get_difficulty_for_depth(depth: int) -> DifficultyTier:
    """Retrieve the difficulty parameters corresponding to a given depth/distance."""
    for tier in DIFFICULTY_TABLE:
        if tier.min_depth <= depth <= tier.max_depth:
            return tier
    return DIFFICULTY_TABLE[-1]


DEFAULT_KEYBINDINGS: Dict[str, str] = {
    "move_e": "d",
    "move_ne": "e",
    "move_nw": "w",
    "move_w": "a",
    "move_sw": "z",
    "move_se": "x",
    "wait": "s",
    "ability_1": "1",
    "ability_2": "2",
    "ability_3": "3",
    "ability_4": "4",
    "ability_5": "5",
    "ability_6": "6",
    "pause": "escape",
    "screenshot": "f12",
    "record_gif": "f11",
}

KEYBINDING_LABELS: Dict[str, str] = {
    "move_e": "Move East",
    "move_ne": "Move North-East",
    "move_nw": "Move North-West",
    "move_w": "Move West",
    "move_sw": "Move South-West",
    "move_se": "Move South-East",
    "wait": "Wait / Hold Turn",
    "ability_1": "Entropy Pulse [1]",
    "ability_2": "Temporal Rewind [2]",
    "ability_3": "Entropy Anchor [3]",
    "ability_4": "Induced Collapse [4]",
    "ability_5": "Phase Shift [5]",
    "ability_6": "Entropy Siphon [6]",
}


@dataclass
class GameConfig:
    # Display Settings
    window_width: int = 1280
    window_height: int = 720
    fullscreen: bool = False
    target_fps: int = 60
    hex_size: float = 36.0

    # Accessibility & Graphics
    colorblind_mode: bool = False
    screen_shake_enabled: bool = True
    particle_intensity: float = 1.0
    bloom_enabled: bool = True

    # Audio Settings
    master_volume: float = 0.8
    sfx_volume: float = 0.8
    music_volume: float = 0.5
    muted: bool = False

    # Simulation Baseline Constants (Tunable via JSON)
    baseline_spread_rate: float = 0.15
    baseline_decay_rate: float = 0.05
    collapse_threshold: float = 9.0
    dissolve_threshold: float = 1.0

    # Player Movement Entropy Deltas
    move_delta_center: float = 2.0   # Moved-to tile
    move_delta_ring1: float = 1.0    # Hex-distance 1 ring
    move_delta_ring2: float = -1.0   # Hex-distance 2 ring

    # Memory / Chunk Cache
    chunk_radius: int = 8            # Hex radius per chunk
    max_cached_chunks: int = 64      # LRU eviction threshold
    active_simulation_radius: int = 18

    # Keybindings (stored as key names or character strings)
    key_bindings: Dict[str, str] = field(default_factory=lambda: dict(DEFAULT_KEYBINDINGS))

    def get_key_name(self, action: str) -> str:
        return self.key_bindings.get(action, DEFAULT_KEYBINDINGS.get(action, ""))

    def set_key_binding(self, action: str, key_name: str) -> None:
        self.key_bindings[action] = key_name.lower()

    def reset_key_bindings(self) -> None:
        self.key_bindings = dict(DEFAULT_KEYBINDINGS)

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to JSON-serializable dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> GameConfig:
        """Create a GameConfig from dictionary, safely falling back to defaults."""
        fields = cls.__dataclass_fields__
        valid_kwargs = {k: v for k, v in data.items() if k in fields}
        return cls(**valid_kwargs)

    def save(self, filepath: str) -> None:
        """Save configuration to JSON file."""
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=4)

    @classmethod
    def load(cls, filepath: str) -> GameConfig:
        """Load configuration from JSON file or return default instance if not found."""
        if not os.path.exists(filepath):
            return cls()
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls.from_dict(data)
        except Exception:
            return cls()
