"""
hexentropy.entities
~~~~~~~~~~~~~~~~~~~
Entity definitions for Player, Enemies, Resources, and Abilities.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any

from hexentropy.hexgrid import hex_distance


@dataclass
class Player:
    q: int = 0
    r: int = 0
    health: int = 3
    max_health: int = 3
    energy: int = 40
    max_energy: int = 100
    turns_survived: int = 0
    max_depth: int = 0
    resources_collected: int = 0
    total_entropy_generated: float = 0.0

    # Abilities & statuses
    unlocked_abilities: List[str] = field(default_factory=lambda: [
        "entropy_pulse",
        "rewind",
        "anchor",
        "collapse",
        "phase_shift",
        "entropy_siphon",
    ])
    ability_cooldowns: Dict[str, int] = field(default_factory=dict)
    anchored_hex: Optional[Tuple[int, int]] = None
    phase_active: bool = False  # Can pass through a single wall
    
    # Track previous move for Rewind
    last_position: Optional[Tuple[int, int]] = None
    last_movement_deltas: Optional[Dict[Tuple[int, int], float]] = None

    @property
    def depth(self) -> int:
        return hex_distance((0, 0), (self.q, self.r))

    def update_depth(self) -> None:
        current_d = self.depth
        if current_d > self.max_depth:
            self.max_depth = current_d

    def take_damage(self, amount: int = 1) -> bool:
        """Apply damage. Returns True if player is still alive, False if dead."""
        self.health = max(0, self.health - amount)
        return self.health > 0

    def heal(self, amount: int = 1) -> None:
        self.health = min(self.max_health, self.health + amount)

    def add_energy(self, amount: int) -> None:
        self.energy = min(self.max_energy, self.energy + amount)

    def use_energy(self, amount: int) -> bool:
        if self.energy >= amount:
            self.energy -= amount
            return True
        return False

    def tick_cooldowns(self) -> None:
        to_del = []
        for ab, cd in self.ability_cooldowns.items():
            if cd <= 1:
                to_del.append(ab)
            else:
                self.ability_cooldowns[ab] = cd - 1
        for ab in to_del:
            del self.ability_cooldowns[ab]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "q": self.q,
            "r": self.r,
            "health": self.health,
            "max_health": self.max_health,
            "energy": self.energy,
            "max_energy": self.max_energy,
            "turns_survived": self.turns_survived,
            "max_depth": self.max_depth,
            "resources_collected": self.resources_collected,
            "total_entropy_generated": round(self.total_entropy_generated, 2),
            "unlocked_abilities": list(self.unlocked_abilities),
            "ability_cooldowns": dict(self.ability_cooldowns),
            "anchored_hex": list(self.anchored_hex) if self.anchored_hex else None,
            "phase_active": self.phase_active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Player:
        p = cls(
            q=data["q"],
            r=data["r"],
            health=data.get("health", 3),
            max_health=data.get("max_health", 3),
            energy=data.get("energy", 40),
            max_energy=data.get("max_energy", 100),
            turns_survived=data.get("turns_survived", 0),
            max_depth=data.get("max_depth", 0),
            resources_collected=data.get("resources_collected", 0),
            total_entropy_generated=data.get("total_entropy_generated", 0.0),
            unlocked_abilities=data.get("unlocked_abilities", []),
            ability_cooldowns=data.get("ability_cooldowns", {}),
            anchored_hex=tuple(data["anchored_hex"]) if data.get("anchored_hex") else None,
            phase_active=data.get("phase_active", False),
        )
        return p


@dataclass
class Enemy:
    id: str
    enemy_type: str  # "chaos_wraith", "guardian_drone", "entropy_spider"
    q: int
    r: int
    hp: int = 1
    max_hp: int = 1
    damage: int = 1
    previous_q: Optional[int] = None
    previous_r: Optional[int] = None
    spawn_turn: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "enemy_type": self.enemy_type,
            "q": self.q,
            "r": self.r,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "damage": self.damage,
            "previous_q": self.previous_q,
            "previous_r": self.previous_r,
            "spawn_turn": self.spawn_turn,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Enemy:
        return cls(
            id=data["id"],
            enemy_type=data["enemy_type"],
            q=data["q"],
            r=data["r"],
            hp=data.get("hp", 1),
            max_hp=data.get("max_hp", 1),
            damage=data.get("damage", 1),
            previous_q=data.get("previous_q"),
            previous_r=data.get("previous_r"),
            spawn_turn=data.get("spawn_turn", 0),
        )


@dataclass
class AbilityDefinition:
    id: str
    name: str
    description: str
    energy_cost: int
    cooldown: int
    target_type: str  # "self", "hex", "area"
    radius: int = 0
    hotkey: str = ""
