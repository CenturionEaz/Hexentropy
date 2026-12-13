"""
hexentropy.entropy
~~~~~~~~~~~~~~~~~~
Core cellular automaton simulation, player movement perturbation formulas,
biome modifier integrations, and wall/open phase transitions.
Completely decoupled from rendering for headless execution.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Tuple, List, Optional, Any

from hexentropy.hexgrid import (
    get_neighbors,
    get_ring,
    get_spiral_range,
    HEX_DIRECTIONS,
)
from hexentropy.config import BIOMES, GameConfig
from hexentropy.world import (
    World,
    Tile,
    STATE_OPEN,
    STATE_WALL,
)


@dataclass
class SimulationEvent:
    """Event emitted during simulation tick for rendering, audio, and entity triggers."""
    event_type: str  # "collapse", "dissolve", "cracking", "move_perturbation", "weather_tick"
    q: int
    r: int
    data: Dict[str, Any] = field(default_factory=dict)


def clamp(val: float, min_val: float = 0.0, max_val: float = 9.0) -> float:
    """Clamp value into specified float bounds [min_val, max_val]."""
    return max(min_val, min(max_val, val))


class EntropySimulator:
    """
    Simulates the living hex cellular automaton field around the player.
    Governs player perturbation deltas, neighbor diffusion, natural decay,
    and wall collapse/dissolution thresholds.
    """

    def __init__(self, config: Optional[GameConfig] = None):
        self.config = config or GameConfig()

    def apply_movement_perturbation(
        self,
        world: World,
        target_q: int,
        target_r: int,
    ) -> Tuple[Dict[Tuple[int, int], float], List[SimulationEvent]]:
        """
        Apply the exact non-negotiable movement entropy rule:
          - Target tile: +2 entropy
          - Ring 1 (dist 1): +1 entropy
          - Ring 2 (dist 2): -1 entropy
        
        Returns:
          delta_record: mapping of (q, r) -> actual_delta_applied (for Rewind ability)
          events: list of SimulationEvents triggered
        """
        delta_record: Dict[Tuple[int, int], float] = {}
        events: List[SimulationEvent] = []

        # 1. Target tile (+2)
        target_tile = world.get_tile(target_q, target_r)
        if not target_tile.anchored:
            old_val = target_tile.entropy
            target_tile.entropy = clamp(target_tile.entropy + self.config.move_delta_center)
            actual_delta = target_tile.entropy - old_val
            delta_record[(target_q, target_r)] = actual_delta
            world.set_tile(target_tile)

        # 2. Immediate ring 1 (+1)
        for nq, nr in get_ring(target_q, target_r, 1):
            tile = world.get_tile(nq, nr)
            if not tile.anchored:
                old_val = tile.entropy
                tile.entropy = clamp(tile.entropy + self.config.move_delta_ring1)
                actual_delta = tile.entropy - old_val
                delta_record[(nq, nr)] = actual_delta
                world.set_tile(tile)

        # 3. Outer ring 2 (-1)
        for nq, nr in get_ring(target_q, target_r, 2):
            tile = world.get_tile(nq, nr)
            if not tile.anchored:
                old_val = tile.entropy
                tile.entropy = clamp(tile.entropy + self.config.move_delta_ring2)
                actual_delta = tile.entropy - old_val
                delta_record[(nq, nr)] = actual_delta
                world.set_tile(tile)

        events.append(SimulationEvent(
            event_type="move_perturbation",
            q=target_q,
            r=target_r,
            data={"affected_count": len(delta_record)},
        ))

        return delta_record, events

    def tick(
        self,
        world: World,
        center_q: int,
        center_r: int,
        turn_number: int,
        active_radius: Optional[int] = None,
        weather_modifier: Optional[Any] = None,
    ) -> List[SimulationEvent]:
        """
        Advance the cellular automaton simulation by one step across all active tiles.
        Evaluates neighbor diffusion, biome decay rates, and wall transitions.
        """
        radius = active_radius or self.config.active_simulation_radius
        active_tiles = world.ensure_area(center_q, center_r, radius)
        events: List[SimulationEvent] = []

        # Weather modifier pre-check: Zero Frost completely halts CA entropy updates
        if weather_modifier and getattr(weather_modifier, "freezes_entropy", False):
            events.append(SimulationEvent(
                event_type="weather_tick",
                q=center_q,
                r=center_r,
                data={"status": "zero_frost_active"},
            ))
            return events

        # Temporary buffer for new entropy values to ensure synchronous CA update
        next_entropy: Dict[Tuple[int, int], float] = {}

        for (q, r), tile in active_tiles.items():
            if tile.anchored:
                next_entropy[(q, r)] = tile.entropy
                continue

            # Biome parameters
            biome_cfg = BIOMES.get(tile.biome, BIOMES["crystal_fields"])
            spread_rate = biome_cfg.spread_rate
            decay_rate = biome_cfg.decay_rate

            # Flux Ocean dynamic neighbor rotation
            if biome_cfg.flux_period > 0 and (turn_number % biome_cfg.flux_period == 0):
                # Rotate neighbor sampling offset
                shift = (turn_number // biome_cfg.flux_period) % 6
                neighbors = []
                for i in range(6):
                    dq, dr = HEX_DIRECTIONS[(i + shift) % 6]
                    neighbors.append(world.get_tile(q + dq, r + dr))
            else:
                neighbors = [world.get_tile(nq, nr) for nq, nr in get_neighbors(q, r)]

            # Calculate average neighbor entropy
            neighbor_sum = sum(n.entropy for n in neighbors)
            neighbor_avg = neighbor_sum / 6.0

            # Weather modifiers on cellular rules
            if weather_modifier:
                if getattr(weather_modifier, "glitch_storm", False):
                    # Inverted cellular automaton rule
                    decay_rate = -0.04
                    spread_rate = 0.25
                if getattr(weather_modifier, "resonance", False):
                    # Opposing neighbor mirror
                    if (q + r) % 2 == 0:
                        opp_q, opp_r = q + (neighbors[0].q - q) * -1, r + (neighbors[0].r - r) * -1
                        opp_tile = world.get_tile(opp_q, opp_r)
                        neighbor_avg = opp_tile.entropy

            # Cellular automaton formula:
            # entropy += neighbor_average * SPREAD_RATE
            # entropy -= DECAY_RATE
            updated_entropy = tile.entropy + (neighbor_avg * spread_rate) - decay_rate

            # Random entropy rain drops
            if weather_modifier and getattr(weather_modifier, "entropy_rain", False):
                if (q * 7 + r * 13 + turn_number) % 17 == 0:
                    updated_entropy += 1.0

            next_entropy[(q, r)] = clamp(updated_entropy, 0.0, 9.0)

        # Apply state transitions & event detection
        for (q, r), new_val in next_entropy.items():
            tile = active_tiles[(q, r)]
            old_state = tile.state
            tile.entropy = new_val
            biome_cfg = BIOMES.get(tile.biome, BIOMES["crystal_fields"])

            collapse_thresh = biome_cfg.collapse_threshold
            dissolve_thresh = biome_cfg.dissolve_threshold

            # Wall collapse transition (entropy >= 9.0 or biome threshold)
            if new_val >= collapse_thresh and not tile.anchored:
                if tile.state != STATE_WALL:
                    tile.state = STATE_WALL
                    events.append(SimulationEvent(
                        event_type="collapse",
                        q=q,
                        r=r,
                        data={"entropy": new_val, "biome": tile.biome},
                    ))

            # Wall dissolution transition (entropy <= 1.0)
            elif new_val <= dissolve_thresh and not tile.anchored:
                if tile.state == STATE_WALL:
                    tile.state = STATE_OPEN
                    events.append(SimulationEvent(
                        event_type="dissolve",
                        q=q,
                        r=r,
                        data={"entropy": new_val, "biome": tile.biome},
                    ))

            # Telegraph imminent collapse for tiles actively cracking (entropy >= 8.0)
            if new_val >= 8.0 and tile.state == STATE_OPEN:
                events.append(SimulationEvent(
                    event_type="cracking",
                    q=q,
                    r=r,
                    data={"entropy": new_val},
                ))

            # Update stability history
            if tile.state == old_state:
                tile.stability_history += 1
            else:
                tile.stability_history = 0

            world.set_tile(tile)

        return events
