"""
hexentropy.weather
~~~~~~~~~~~~~~~~~~
Dynamic weather system and timed simulation modifiers.
Includes Entropy Rain, Zero Frost, Resonance, and Glitch Storm.
"""

from __future__ import annotations
import random
from dataclasses import dataclass
from typing import Optional, Dict, Any, List


@dataclass
class WeatherModifier:
    name: str
    display_name: str
    description: str
    turns_remaining: int
    freezes_entropy: bool = False
    entropy_rain: bool = False
    resonance: bool = False
    glitch_storm: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "turns_remaining": self.turns_remaining,
            "freezes_entropy": self.freezes_entropy,
            "entropy_rain": self.entropy_rain,
            "resonance": self.resonance,
            "glitch_storm": self.glitch_storm,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> WeatherModifier:
        return cls(**data)


def create_clear_weather(duration: int = 12) -> WeatherModifier:
    return WeatherModifier(
        name="clear",
        display_name="Clear Field",
        description="Atmospheric conditions nominal. Standard entropy cellular mechanics apply.",
        turns_remaining=duration,
    )


def create_zero_frost(duration: int = 5) -> WeatherModifier:
    return WeatherModifier(
        name="zero_frost",
        display_name="Zero Frost",
        description="Absolute thermal equilibrium. All entropy updates, diffusion, and wall changes are frozen.",
        turns_remaining=duration,
        freezes_entropy=True,
    )


def create_entropy_rain(duration: int = 8) -> WeatherModifier:
    return WeatherModifier(
        name="entropy_rain",
        display_name="Entropy Rain",
        description="Precipitation of pure disorder. Random active tiles gain +1 entropy each tick.",
        turns_remaining=duration,
        entropy_rain=True,
    )


def create_resonance(duration: int = 7) -> WeatherModifier:
    return WeatherModifier(
        name="resonance",
        display_name="Resonance",
        description="Sub-harmonic lattice echo. Alternating tiles reflect the entropy of opposing neighbors.",
        turns_remaining=duration,
        resonance=True,
    )


def create_glitch_storm(duration: int = 6) -> WeatherModifier:
    return WeatherModifier(
        name="glitch_storm",
        display_name="Glitch Storm",
        description="Critical logic paradox. Cellular rules invert: decay increases entropy, walls form rapidly.",
        turns_remaining=duration,
        glitch_storm=True,
    )


WEATHER_CREATORS = {
    "zero_frost": create_zero_frost,
    "entropy_rain": create_entropy_rain,
    "resonance": create_resonance,
    "glitch_storm": create_glitch_storm,
    "clear": create_clear_weather,
}


class WeatherManager:
    """
    Manages active environmental weather phenomena, durations, and transitions.
    """

    def __init__(self, rng_seed: Optional[int] = None):
        self.rng = random.Random(rng_seed if rng_seed is not None else 42)
        self.current_weather: WeatherModifier = create_clear_weather(10)
        self.history: List[str] = ["clear"]

    def tick(self, depth: int, weather_chance: float) -> Optional[WeatherModifier]:
        """
        Advance weather by one turn.
        If current weather expires, rolls for new weather based on depth/chance.
        Returns newly started WeatherModifier if changed, else None.
        """
        self.current_weather.turns_remaining -= 1

        if self.current_weather.turns_remaining <= 0:
            # Check if an environmental anomaly should spawn
            if depth >= 21 and (self.rng.random() < weather_chance):
                types = ["zero_frost", "entropy_rain", "resonance", "glitch_storm"]
                chosen = self.rng.choice(types)
                new_weather = WEATHER_CREATORS[chosen]()
            else:
                new_weather = create_clear_weather(self.rng.randint(8, 14))

            self.current_weather = new_weather
            self.history.append(new_weather.name)
            return new_weather

        return None
