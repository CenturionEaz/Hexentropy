"""
hexentropy.ai
~~~~~~~~~~~~~
Pluggable entropy-following AI heuristics for enemies.
Enemies never blindly chase the player; they follow and manipulate
the mathematical entropy field.
"""

from __future__ import annotations
from typing import Callable, Dict, List, Tuple, Optional, Any
from dataclasses import dataclass

from hexentropy.hexgrid import get_neighbors, hex_distance
from hexentropy.world import World, STATE_OPEN, STATE_WALL
from hexentropy.entities import Enemy, Player


@dataclass
class AIResult:
    next_q: int
    next_r: int
    attacked_player: bool = False
    side_effects: Dict[str, Any] = None

    def __post_init__(self):
        if self.side_effects is None:
            self.side_effects = {}


# Pluggable strategy signature
AIStrategy = Callable[[Enemy, World, Player, List[Enemy]], AIResult]

AI_REGISTRY: Dict[str, AIStrategy] = {}


def register_ai(enemy_type: str, strategy: AIStrategy) -> None:
    """Register a custom AI strategy function for an enemy type."""
    AI_REGISTRY[enemy_type] = strategy


def get_accessible_neighbors(
    enemy: Enemy,
    world: World,
    other_enemies: List[Enemy],
) -> List[Tuple[int, int]]:
    """Return neighbor tiles that are open and not blocked by another enemy."""
    blocked_positions = {(e.q, e.r) for e in other_enemies if e.id != enemy.id}
    accessible = []
    for nq, nr in get_neighbors(enemy.q, enemy.r):
        tile = world.get_tile(nq, nr)
        if tile.state == STATE_OPEN and (nq, nr) not in blocked_positions:
            accessible.append((nq, nr))
    return accessible


def chaos_wraith_strategy(
    enemy: Enemy,
    world: World,
    player: Player,
    other_enemies: List[Enemy],
) -> AIResult:
    """
    Chaos Wraith AI:
    Drawn toward pure disorder. Always steps onto the neighboring tile with
    the highest entropy value. Attacks player if player hex is adjacent.
    """
    # Check if player is directly adjacent
    if hex_distance((enemy.q, enemy.r), (player.q, player.r)) == 1:
        return AIResult(next_q=player.q, next_r=player.r, attacked_player=True)

    accessible = get_accessible_neighbors(enemy, world, other_enemies)
    if not accessible:
        # Nowhere to move
        return AIResult(next_q=enemy.q, next_r=enemy.r)

    # Heuristic: maximize tile entropy
    best_hex = accessible[0]
    best_score = -1.0

    for nq, nr in accessible:
        tile = world.get_tile(nq, nr)
        # Small deterministic tie-breaker based on coordinates
        tie_breaker = ((nq * 17 + nr * 31) % 100) * 0.001
        score = tile.entropy + tie_breaker
        if score > best_score:
            best_score = score
            best_hex = (nq, nr)

    return AIResult(next_q=best_hex[0], next_r=best_hex[1])


def guardian_drone_strategy(
    enemy: Enemy,
    world: World,
    player: Player,
    other_enemies: List[Enemy],
) -> AIResult:
    """
    Guardian Drone AI:
    Defends calm, ordered sanctuaries (entropy < 3.0).
    Steps toward lowest-entropy tiles.
    If the player enters its territory with low entropy, the drone treats the player
    as a hostile intruder and aggressively intercepts.
    """
    player_dist = hex_distance((enemy.q, enemy.r), (player.q, player.r))
    player_tile = world.get_tile(player.q, player.r)

    # If player is adjacent and in drone's calm territory, attack!
    if player_dist == 1 and player_tile.entropy < 3.5:
        return AIResult(next_q=player.q, next_r=player.r, attacked_player=True)

    accessible = get_accessible_neighbors(enemy, world, other_enemies)
    if not accessible:
        return AIResult(next_q=enemy.q, next_r=enemy.r)

    # If player is nearby intruding into calm ground, pursue player
    if player_dist <= 3 and player_tile.entropy < 3.5:
        # Move to the accessible neighbor that minimizes distance to player
        best_hex = min(accessible, key=lambda hex_pos: hex_distance(hex_pos, (player.q, player.r)))
        return AIResult(next_q=best_hex[0], next_r=best_hex[1])

    # Otherwise patrol: seek the calmest (lowest entropy) tile
    best_hex = accessible[0]
    lowest_entropy = 999.0

    for nq, nr in accessible:
        tile = world.get_tile(nq, nr)
        tie_breaker = ((nq * 13 + nr * 7) % 100) * 0.001
        score = tile.entropy + tie_breaker
        if score < lowest_entropy:
            lowest_entropy = score
            best_hex = (nq, nr)

    return AIResult(next_q=best_hex[0], next_r=best_hex[1])


def entropy_spider_strategy(
    enemy: Enemy,
    world: World,
    player: Player,
    other_enemies: List[Enemy],
) -> AIResult:
    """
    Entropy Spider AI:
    Skulks along moderate-entropy fringes. As it moves, it deliberately injects
    massive entropy into the tile behind itself, laying temporary wall traps
    that collapse behind it to cut off pursuit.
    """
    if hex_distance((enemy.q, enemy.r), (player.q, player.r)) == 1:
        return AIResult(next_q=player.q, next_r=player.r, attacked_player=True)

    accessible = get_accessible_neighbors(enemy, world, other_enemies)
    if not accessible:
        return AIResult(next_q=enemy.q, next_r=enemy.r)

    # Prefer moderate entropy tiles (around 3.0 - 5.5) avoiding extreme calm or imminent collapse
    best_hex = accessible[0]
    best_score = 999.0

    for nq, nr in accessible:
        tile = world.get_tile(nq, nr)
        # Score distance from ideal threshold 4.5
        score = abs(tile.entropy - 4.5)
        if score < best_score:
            best_score = score
            best_hex = (nq, nr)

    # Spider leaves behind a web of high entropy on the tile it departs
    side_effects = {
        "entomb_tile": (enemy.q, enemy.r),
        "entropy_boost": 3.5,
    }

    return AIResult(next_q=best_hex[0], next_r=best_hex[1], side_effects=side_effects)


# Register baseline strategies
register_ai("chaos_wraith", chaos_wraith_strategy)
register_ai("guardian_drone", guardian_drone_strategy)
register_ai("entropy_spider", entropy_spider_strategy)


def execute_enemy_turn(
    enemy: Enemy,
    world: World,
    player: Player,
    other_enemies: List[Enemy],
) -> AIResult:
    """Dispatch enemy turn using registered strategy function."""
    strategy = AI_REGISTRY.get(enemy.enemy_type, chaos_wraith_strategy)
    return strategy(enemy, world, player, other_enemies)
