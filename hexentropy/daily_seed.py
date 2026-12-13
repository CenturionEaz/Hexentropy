"""
hexentropy.daily_seed
~~~~~~~~~~~~~~~~~~~~~
Deterministic date-based daily challenge seed calculation and
pluggable leaderboard tracking interface.
"""

from __future__ import annotations
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict

DEFAULT_LEADERBOARD_FILE = os.path.join(
    os.path.expanduser("~"), ".hexentropy", "leaderboard.json"
)


def get_daily_date_string() -> str:
    """Return current UTC date in YYYY-MM-DD format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def get_daily_seed(date_str: Optional[str] = None) -> int:
    """
    Generate a deterministic 64-bit seed from a date string (YYYY-MM-DD).
    Guarantees every player across the globe experiences the exact same
    world, biomes, and resource layout on that day.
    """
    target_date = date_str or get_daily_date_string()
    digest = hashlib.sha256(f"HexEntropyDailySeed:{target_date}".encode("utf-8")).digest()
    seed_64 = int.from_bytes(digest[:8], byteorder="big")
    return seed_64 & 0xFFFFFFFFFFFFFFFF


@dataclass
class LeaderboardEntry:
    date: str
    player_name: str
    score: int
    depth: int
    turns: int
    entropy_used: float
    timestamp: float = 0.0

    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> LeaderboardEntry:
        return cls(**data)


def calculate_score(depth: int, turns: int, resources: int, entropy_used: float) -> int:
    """
    Standard scoring algorithm:
    Rewards exploration depth, resources, and survival, slightly penalizing excessive entropy spikes.
    """
    base_score = depth * 150 + turns * 10 + resources * 50
    entropy_penalty = int(entropy_used * 2.0)
    return max(0, base_score - entropy_penalty)


class LeaderboardBackend:
    """Pluggable abstract interface for daily leaderboard backends."""

    def submit_score(self, entry: LeaderboardEntry) -> bool:
        raise NotImplementedError

    def get_top_scores(self, date_str: Optional[str] = None, limit: int = 10) -> List[LeaderboardEntry]:
        raise NotImplementedError


class LocalJsonLeaderboard(LeaderboardBackend):
    """
    Default local JSON file-based leaderboard implementation.
    Caches scores locally grouped by date.
    """

    def __init__(self, filepath: str = DEFAULT_LEADERBOARD_FILE):
        self.filepath = filepath

    def _load_data(self) -> Dict[str, List[Dict[str, Any]]]:
        if not os.path.isfile(self.filepath):
            return {}
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _save_data(self, data: Dict[str, List[Dict[str, Any]]]) -> None:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.filepath)), exist_ok=True)
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def submit_score(self, entry: LeaderboardEntry) -> bool:
        data = self._load_data()
        date_entries = data.setdefault(entry.date, [])
        date_entries.append(entry.to_dict())
        # Sort descending by score
        date_entries.sort(key=lambda item: item["score"], reverse=True)
        # Keep top 50 per day
        data[entry.date] = date_entries[:50]
        self._save_data(data)
        return True

    def get_top_scores(self, date_str: Optional[str] = None, limit: int = 10) -> List[LeaderboardEntry]:
        target_date = date_str or get_daily_date_string()
        data = self._load_data()
        raw_entries = data.get(target_date, [])
        return [LeaderboardEntry.from_dict(e) for e in raw_entries[:limit]]


class RemoteLeaderboardStub(LeaderboardBackend):
    """
    Documented stub for connecting to a live REST / WebSocket leaderboard server.
    Can be activated by replacing the backend in GameConfig or game startup.
    """

    def __init__(self, api_url: str = "https://api.hexentropy.example.com"):
        self.api_url = api_url

    def submit_score(self, entry: LeaderboardEntry) -> bool:
        # Example POST request stub:
        # requests.post(f"{self.api_url}/leaderboard", json=entry.to_dict(), timeout=5.0)
        return False

    def get_top_scores(self, date_str: Optional[str] = None, limit: int = 10) -> List[LeaderboardEntry]:
        # Example GET request stub:
        # resp = requests.get(f"{self.api_url}/leaderboard/{date_str}?limit={limit}", timeout=5.0)
        return []
