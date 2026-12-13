"""
hexentropy.save
~~~~~~~~~~~~~~~
Run state serialization, save/resume mechanics, and persistent player statistics.
"""

from __future__ import annotations
import json
import os
from typing import Dict, Any, Optional

DEFAULT_SAVES_DIR = os.path.join(os.path.expanduser("~"), ".hexentropy")
if not os.path.exists(DEFAULT_SAVES_DIR):
    try:
        os.makedirs(DEFAULT_SAVES_DIR, exist_ok=True)
    except Exception:
        DEFAULT_SAVES_DIR = "saves"

RUN_SAVE_FILE = os.path.join(DEFAULT_SAVES_DIR, "run_save.json")
STATS_SAVE_FILE = os.path.join(DEFAULT_SAVES_DIR, "statistics.json")
SETTINGS_SAVE_FILE = os.path.join(DEFAULT_SAVES_DIR, "settings.json")


def has_active_save(filepath: str = RUN_SAVE_FILE) -> bool:
    """Check if a saved mid-game run exists."""
    return os.path.isfile(filepath)


def save_run_state(state: Dict[str, Any], filepath: str = RUN_SAVE_FILE) -> bool:
    """Serialize full run state to JSON file."""
    try:
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
        return True
    except Exception:
        return False


def load_run_state(filepath: str = RUN_SAVE_FILE) -> Optional[Dict[str, Any]]:
    """Deserialize run state from JSON file."""
    if not os.path.isfile(filepath):
        return None
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def delete_run_save(filepath: str = RUN_SAVE_FILE) -> None:
    """Delete run save file upon run completion or game over."""
    if os.path.isfile(filepath):
        try:
            os.remove(filepath)
        except Exception:
            pass


def get_default_stats() -> Dict[str, Any]:
    return {
        "games_played": 0,
        "deepest_depth_all_time": 0,
        "total_turns_survived": 0,
        "total_resources_collected": 0,
        "total_entropy_generated": 0.0,
        "total_walls_collapsed": 0,
        "total_abilities_used": 0,
        "daily_runs_completed": 0,
    }


def load_stats(filepath: str = STATS_SAVE_FILE) -> Dict[str, Any]:
    """Load persistent global gameplay statistics."""
    defaults = get_default_stats()
    if not os.path.isfile(filepath):
        return defaults
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            defaults.update(data)
            return defaults
    except Exception:
        return defaults


def record_run_stats(
    depth: int,
    turns: int,
    resources: int,
    entropy_gen: float,
    abilities_used: int = 0,
    walls_collapsed: int = 0,
    is_daily: bool = False,
    filepath: str = STATS_SAVE_FILE,
) -> Dict[str, Any]:
    """Update global lifetime stats with the results of a finished run."""
    stats = load_stats(filepath)
    stats["games_played"] += 1
    stats["deepest_depth_all_time"] = max(stats["deepest_depth_all_time"], depth)
    stats["total_turns_survived"] += turns
    stats["total_resources_collected"] += resources
    stats["total_entropy_generated"] = round(stats["total_entropy_generated"] + entropy_gen, 2)
    stats["total_abilities_used"] += abilities_used
    stats["total_walls_collapsed"] += walls_collapsed
    if is_daily:
        stats["daily_runs_completed"] += 1

    try:
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(stats, f, indent=2)
    except Exception:
        pass

    return stats
