"""
hexentropy.replay
~~~~~~~~~~~~~~~~~
Ghost move-log recording, compact move-string format serialization,
and ghost playback trail simulation.
"""

from __future__ import annotations
import json
import os
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Optional, Any

from hexentropy.hexgrid import HEX_DIRECTIONS


# Move code mapping: single character representations
# Directions:
# 0: E -> 'E'
# 1: NE -> 'N'
# 2: NW -> 'W'
# 3: W -> 'A'
# 4: SW -> 'S'
# 5: SE -> 'D'
# Wait: '.'
# Abilities: '1' - '6'

MOVE_TO_CHAR = {
    (1, 0): "E",
    (1, -1): "N",
    (0, -1): "W",
    (-1, 0): "A",
    (-1, 1): "S",
    (0, 1): "D",
    (0, 0): ".",
}

CHAR_TO_MOVE = {v: k for k, v in MOVE_TO_CHAR.items()}


@dataclass
class ReplayData:
    seed: int
    moves: str
    total_turns: int = 0
    final_depth: int = 0
    score: int = 0
    date: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seed": self.seed,
            "moves": self.moves,
            "total_turns": self.total_turns,
            "final_depth": self.final_depth,
            "score": self.score,
            "date": self.date,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> ReplayData:
        return cls(
            seed=int(data["seed"]),
            moves=str(data["moves"]),
            total_turns=int(data.get("total_turns", len(data.get("moves", "")))),
            final_depth=int(data.get("final_depth", 0)),
            score=int(data.get("score", 0)),
            date=str(data.get("date", "")),
            metadata=data.get("metadata", {}),
        )

    def save(self, filepath: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load(cls, filepath: str) -> ReplayData:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)


class ReplayRecorder:
    """Records player moves into a minimal, compact string format."""

    def __init__(self, seed: int):
        self.seed = seed
        self.moves: List[str] = []

    def record_move_vector(self, dq: int, dr: int) -> None:
        char = MOVE_TO_CHAR.get((dq, dr), ".")
        self.moves.append(char)

    def record_ability(self, slot_num: int) -> None:
        self.moves.append(str(slot_num))

    def record_wait(self) -> None:
        self.moves.append(".")

    def get_move_string(self) -> str:
        return "".join(self.moves)

    def export_replay(self, final_depth: int, score: int, date_str: str = "") -> ReplayData:
        return ReplayData(
            seed=self.seed,
            moves=self.get_move_string(),
            total_turns=len(self.moves),
            final_depth=final_depth,
            score=score,
            date=date_str,
        )


class GhostPlayer:
    """
    Simulates a ghost player following a recorded replay string.
    Generates a glowing trail alongside the live player.
    """

    def __init__(self, replay: ReplayData):
        self.replay = replay
        self.moves = replay.moves
        self.step_index = 0
        self.q = 0
        self.r = 0
        self.trail: List[Tuple[int, int]] = [(0, 0)]
        self.finished = False

    def reset(self) -> None:
        self.step_index = 0
        self.q = 0
        self.r = 0
        self.trail = [(0, 0)]
        self.finished = False

    def step(self) -> Tuple[int, int]:
        """Advance ghost by one move from the replay string."""
        if self.finished or self.step_index >= len(self.moves):
            self.finished = True
            return self.q, self.r

        char = self.moves[self.step_index]
        self.step_index += 1

        if char in CHAR_TO_MOVE:
            dq, dr = CHAR_TO_MOVE[char]
            self.q += dq
            self.r += dr
            self.trail.append((self.q, self.r))
            # Keep trail bounded to last 10 steps
            if len(self.trail) > 12:
                self.trail.pop(0)

        if self.step_index >= len(self.moves):
            self.finished = True

        return self.q, self.r
