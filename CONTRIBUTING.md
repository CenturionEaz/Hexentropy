# Contributing to Hex Entropy

Thank you for contributing to **Hex Entropy**! We welcome bug reports, algorithmic improvements, new procedural biomes, enemy AI strategies, and packaging enhancements.

## Code of Conduct

All contributors are expected to adhere to the [Code of Conduct](CODE_OF_CONDUCT.md).

## Development Setup

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/hexentropy/hexentropy.git
   cd hexentropy
   ```

2. **Create a Virtual Environment**:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux/macOS:
   source .venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   pip install -e .
   ```

4. **Run the Game Locally**:
   ```bash
   # Standard Desktop Mode:
   python -m hexentropy

   # Frameless Always-On-Top Desktop Widget Mode:
   python -m hexentropy --widget

   # Today's Deterministic Daily Challenge:
   python -m hexentropy --daily
   ```

## Architectural Guidelines

- **Zero Asset Files**: Hex Entropy generates all art, polygons, glows, particles, sound effects, and music procedurally via code (`render.py` and `audio.py`). Do not commit PNG, JPEG, WAV, or MP3 asset files.
- **Strict Decoupling**: Simulation modules (`world.py`, `entropy.py`, `hexgrid.py`, `ai.py`, `abilities.py`) must never import Pygame or rendering modules. Headless simulation must remain 100% possible.
- **Mathematical Determinism**: Procedural generation in `world.py` must remain provably deterministic with respect to the 64-bit integer seed.

## Running Tests

Hex Entropy uses `pytest` for automated testing:

```bash
# Run all unit and integration tests
pytest -v tests

# Run specific module tests
pytest -v tests/test_entropy.py
pytest -v tests/test_world_determinism.py
```

All pull requests must pass the full test suite with 100% success rate.

## Submitting Pull Requests

1. Fork the repository and create a feature branch (`git checkout -b feature/amazing-biome`).
2. Implement your changes following PEP 8 conventions and type annotations.
3. Add unit tests in `tests/` covering any new mechanics, AI heuristics, or simulation rules.
4. Verify all tests pass locally.
5. Push to your branch and open a Pull Request with a clear summary of mechanical changes.
