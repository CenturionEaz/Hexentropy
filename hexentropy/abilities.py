"""
hexentropy.abilities
~~~~~~~~~~~~~~~~~~~~
Mutation and active ability system.
Includes the four core abilities (Entropy Pulse, Rewind, Anchor, Collapse)
plus two original abilities (Phase Shift, Entropy Siphon).
"""

from __future__ import annotations
from typing import Dict, Tuple, Optional, Any
from dataclasses import dataclass

from hexentropy.hexgrid import get_spiral_range, hex_distance, get_neighbors
from hexentropy.world import World, STATE_OPEN, STATE_WALL
from hexentropy.entities import Player, AbilityDefinition
from hexentropy.entropy import clamp


ABILITIES: Dict[str, AbilityDefinition] = {
    "entropy_pulse": AbilityDefinition(
        id="entropy_pulse",
        name="Entropy Pulse",
        description="Emits a harmonic shockwave resetting all tiles within radius 2 to exactly 5.0 entropy.",
        energy_cost=25,
        cooldown=4,
        target_type="self",
        radius=2,
        hotkey="1",
    ),
    "rewind": AbilityDefinition(
        id="rewind",
        name="Temporal Rewind",
        description="Inverts time by one step: restores previous position and negates all entropy deltas caused by that move.",
        energy_cost=20,
        cooldown=5,
        target_type="self",
        radius=0,
        hotkey="2",
    ),
    "anchor": AbilityDefinition(
        id="anchor",
        name="Entropy Anchor",
        description="Anchors target hex (or current tile), making it permanently immune to entropy changes and collapse until unset.",
        energy_cost=15,
        cooldown=3,
        target_type="hex",
        radius=2,
        hotkey="3",
    ),
    "collapse": AbilityDefinition(
        id="collapse",
        name="Induced Collapse",
        description="Instantly forces target hex to maximum entropy (9.0) and collapses it into an impassable WALL.",
        energy_cost=30,
        cooldown=6,
        target_type="hex",
        radius=3,
        hotkey="4",
    ),
    "phase_shift": AbilityDefinition(
        id="phase_shift",
        name="Phase Shift",
        description="Charges player with quantum fluidity. Your next move can step through a solid WALL, dissolving it into open space.",
        energy_cost=20,
        cooldown=5,
        target_type="self",
        radius=0,
        hotkey="5",
    ),
    "entropy_siphon": AbilityDefinition(
        id="entropy_siphon",
        name="Entropy Siphon",
        description="Siphons all entropy from a target hex down to 0.0 (calming it), converting the absorbed disorder into player energy.",
        energy_cost=10,
        cooldown=4,
        target_type="hex",
        radius=2,
        hotkey="6",
    ),
}


def execute_ability(
    ability_id: str,
    player: Player,
    world: World,
    target_q: Optional[int] = None,
    target_r: Optional[int] = None,
) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Execute an ability.
    Returns:
      (success, feedback_message, event_payload)
    """
    if ability_id not in ABILITIES:
        return False, f"Unknown ability '{ability_id}'.", {}

    defn = ABILITIES[ability_id]

    # Check cooldown
    if player.ability_cooldowns.get(ability_id, 0) > 0:
        turns_left = player.ability_cooldowns[ability_id]
        return False, f"{defn.name} on cooldown ({turns_left} turns).", {}

    # Check energy
    if player.energy < defn.energy_cost:
        return False, f"Not enough energy for {defn.name} (requires {defn.energy_cost}, have {player.energy}).", {}

    target = (target_q if target_q is not None else player.q,
              target_r if target_r is not None else player.r)

    # 1. ENTROPY PULSE
    if ability_id == "entropy_pulse":
        affected_hexes = []
        for hq, hr in get_spiral_range(player.q, player.r, max_radius=defn.radius):
            tile = world.get_tile(hq, hr)
            if not tile.anchored:
                tile.entropy = 5.0
                if tile.state == STATE_WALL:
                    tile.state = STATE_OPEN
                world.set_tile(tile)
                affected_hexes.append((hq, hr))

        player.use_energy(defn.energy_cost)
        player.ability_cooldowns[ability_id] = defn.cooldown
        return True, f"Entropy Pulse discharged! {len(affected_hexes)} tiles normalized to 5.0.", {
            "type": "pulse",
            "hexes": affected_hexes,
        }

    # 2. REWIND
    elif ability_id == "rewind":
        if player.last_position is None or player.last_movement_deltas is None:
            return False, "Cannot Rewind: no previous move recorded.", {}

        # Revert movement deltas
        reverted_count = 0
        for (hq, hr), delta in player.last_movement_deltas.items():
            tile = world.get_tile(hq, hr)
            if not tile.anchored:
                tile.entropy = clamp(tile.entropy - delta)
                if tile.entropy < 9.0 and tile.state == STATE_WALL:
                    tile.state = STATE_OPEN
                world.set_tile(tile)
                reverted_count += 1

        # Revert position
        prev_q, prev_r = player.last_position
        player.q = prev_q
        player.r = prev_r
        player.last_position = None
        player.last_movement_deltas = None

        player.use_energy(defn.energy_cost)
        player.ability_cooldowns[ability_id] = defn.cooldown
        return True, f"Time rewound! Restored position to ({player.q}, {player.r}) and reverted {reverted_count} tiles.", {
            "type": "rewind",
            "to": (player.q, player.r),
        }

    # 3. ANCHOR
    elif ability_id == "anchor":
        target_tile = world.get_tile(target[0], target[1])
        if target_tile.anchored:
            target_tile.anchored = False
            world.set_tile(target_tile)
            player.anchored_hex = None
            return True, f"Unanchored tile ({target[0]}, {target[1]}).", {"type": "unanchor", "hex": target}

        # Clear previous anchor if exists
        if player.anchored_hex is not None:
            prev_tile = world.get_tile(player.anchored_hex[0], player.anchored_hex[1])
            prev_tile.anchored = False
            world.set_tile(prev_tile)

        target_tile.anchored = True
        world.set_tile(target_tile)
        player.anchored_hex = target
        player.use_energy(defn.energy_cost)
        player.ability_cooldowns[ability_id] = defn.cooldown
        return True, f"Tile ({target[0]}, {target[1]}) anchored against entropy shifts.", {
            "type": "anchor",
            "hex": target,
        }

    # 4. COLLAPSE
    elif ability_id == "collapse":
        dist = hex_distance((player.q, player.r), target)
        if dist > defn.radius:
            return False, f"Target out of range (max {defn.radius}).", {}

        target_tile = world.get_tile(target[0], target[1])
        if target_tile.anchored:
            return False, "Cannot collapse an anchored tile.", {}

        target_tile.entropy = 9.0
        target_tile.state = STATE_WALL
        world.set_tile(target_tile)

        player.use_energy(defn.energy_cost)
        player.ability_cooldowns[ability_id] = defn.cooldown
        return True, f"Induced immediate collapse at ({target[0]}, {target[1]})! Solid wall formed.", {
            "type": "collapse",
            "hex": target,
        }

    # 5. PHASE SHIFT (Original addition 1)
    elif ability_id == "phase_shift":
        player.phase_active = True
        player.use_energy(defn.energy_cost)
        player.ability_cooldowns[ability_id] = defn.cooldown
        return True, "Phase Shift active! Your next move can dissolve and penetrate a solid wall.", {
            "type": "phase_shift",
        }

    # 6. ENTROPY SIPHON (Original addition 2)
    elif ability_id == "entropy_siphon":
        dist = hex_distance((player.q, player.r), target)
        if dist > defn.radius:
            return False, f"Target out of range (max {defn.radius}).", {}

        target_tile = world.get_tile(target[0], target[1])
        siphoned_entropy = target_tile.entropy

        target_tile.entropy = 0.0
        if target_tile.state == STATE_WALL:
            target_tile.state = STATE_OPEN
        world.set_tile(target_tile)

        energy_gain = min(40, int(siphoned_entropy * 5.0) + 10)
        player.add_energy(energy_gain)

        player.use_energy(defn.energy_cost)
        player.ability_cooldowns[ability_id] = defn.cooldown
        return True, f"Siphoned {siphoned_entropy:.1f} entropy from ({target[0]}, {target[1]})! Gained {energy_gain} energy.", {
            "type": "siphon",
            "hex": target,
            "energy_gain": energy_gain,
        }

    return False, "Unhandled ability.", {}
