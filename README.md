# Hex Entropy

> *"You are not escaping a maze. You are constantly creating and destroying it."*

[![Hex Entropy CI](https://github.com/hexentropy/hexentropy/actions/workflows/ci.yml/badge.svg)](https://github.com/hexentropy/hexentropy/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-cyan.svg)](LICENSE)
[![Python: 3.10+](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Engine: Pygame-CE](https://img.shields.io/badge/Engine-pygame--ce-neon.svg)](https://pyga.me/)

**Hex Entropy** is a turn-based, infinite, procedurally-simulated hex-grid roguelike built entirely in 100% Python. Every tile carries a mathematical entropy value (0–9) governing whether it remains open ground or collapses into a solid wall. 

The player's movement is the primary force perturbing the world: every step injects chaos nearby while restoring order at a distance. There is no static maze—the maze is a living cellular automaton field you are perpetually sculpting and escaping.

---

## 🌟 Key Features

- **100% Procedural Generation (Zero Asset Files)**: Hex polygons, additive bloom layers, animated pulses, cracking telegraphs, and particle systems are generated purely from code.
- **100% Procedurally Synthesized Audio**: Sound effects and generative ambient cyber drones are synthesized mathematically in real-time via NumPy waveforms. No audio files needed.
- **Three Distinct Runnable Targets from One Codebase**:
  1. **Desktop Standalone Executable**: One-click PyInstaller builds for Windows (`.exe`), Linux, and macOS.
  2. **In-Browser WebAssembly Build**: Play directly in any modern browser tab with no installation required via `pygbag`.
  3. **Desktop Widget Mode (`--widget`)**: Runs in a frameless, compact, always-on-top desktop window suitable for embedding on dashboards or second monitors.
- **Cellular Automaton Physics**: Non-linear diffusion and decay mechanics with live phase transitions (walls grow at high entropy, dissolve at low entropy).
- **Four Distinct Biomes**: Crystal Fields, Ash Region, Flux Ocean, and Golden Hive—each modifying core simulation physics.
- **Entropy-Following Enemy AI**: Enemies never chase you blindly—they follow entropy gradients (Chaos Wraith), defend calm sanctuaries (Guardian Drone), or lay tactical wall traps (Entropy Spider).
- **Tactical Mutations (Abilities)**: Discharged using harvested energy: Entropy Pulse, Temporal Rewind, Entropy Anchor, Induced Collapse, Phase Shift, and Entropy Siphon.
- **Dynamic Environmental Weather**: Entropy Rain, Zero Frost, Resonance, and Glitch Storms.
- **Daily Challenge Mode**: Seed derived deterministically from the UTC date (`YYYY-MM-DD`) with local JSON leaderboard tracking.
- **Compact Ghost Replays**: Replay past runs as glowing translucent trails directly alongside live gameplay.
- **Full Run State Persistence**: Mid-game run save/resume, persistent lifetime telemetry stats, and JSON-overridable configuration balance.
- **Accessibility**: First-class colorblind palette mode and screen shake intensity toggles.

---

## 🎮 Controls

The hexagonal grid uses pointy-topped geometry with 6 cardinal directions:

```
        [W] NW     [E] NE
           \       /
    [A] W — [ PLAYER ] — [D] E
           /       \
        [Z] SW     [X] SE
```

| Action | Primary Key | Keypad | Alternative |
|---|---|---|---|
| **Move East** | `D` | `KP 6` | Mouse Click adjacent hex |
| **Move North-East** | `E` | `KP 9` | Mouse Click adjacent hex |
| **Move North-West** | `W` | `KP 7` | Mouse Click adjacent hex |
| **Move West** | `A` | `KP 4` | Mouse Click adjacent hex |
| **Move South-West** | `Z` | `KP 1` | Mouse Click adjacent hex |
| **Move South-East** | `X` or `C` | `KP 3` | Mouse Click adjacent hex |
| **Wait Turn** | `S` | `KP 5` | `Space` |
| **Ability 1 (Pulse)** | `1` | — | Resets radius 2 to 5.0 entropy |
| **Ability 2 (Rewind)** | `2` | — | Inverts previous move & entropy |
| **Ability 3 (Anchor)** | `3` | — | Makes target hex immune to entropy |
| **Ability 4 (Collapse)** | `4` | — | Forces solid wall on target hex |
| **Ability 5 (Phase)** | `5` | — | Move through and dissolve a solid wall |
| **Ability 6 (Siphon)** | `6` | — | Drains entropy to 0.0, restoring energy |
| **Pause / Menu** | `ESC` | — | Opens pause menu |
| **Capture Screenshot** | `F12` | — | Saves PNG to `screenshots/` |
| **Record GIF Burst** | `F11` | — | Captures frames for sharing |

---

## 🔬 How the Entropy Simulation Works

### 1. The Tile State Field
Every hex tile possesses an entropy value between **0.0** (absolute calm) and **9.0** (critical disorder):

| Entropy Range | Visual State | Physical Terrain Effect |
|---|---|---|
| **0.0 – 2.0** | Deep Teal / Emerald Glow | Calm, stable ground. Dissolves existing walls. |
| **3.0 – 5.0** | Electric Cyan / Amber Glow | Normal passable terrain. |
| **6.0 – 7.0** | Coral Orange Glow | Unstable terrain. Accelerated CA diffusion. |
| **8.0** | Rapid Pulsing + Cracking Sparks | **Telegraph warning**: Imminent wall formation. |
| **9.0** | Dark Core + Laser Hazard Edge | **Tile Collapses into a Solid WALL**. Impassable. |

### 2. Player Movement Perturbation Formula
Your movement is the engine of entropy:
- **Moved-to hex**: **`+2.0` entropy**
- **Immediate ring 1 (6 hexes)**: **`+1.0` entropy**
- **Second ring 2 (12 hexes)**: **`-1.0` entropy**

> **Tension**: Rushing into unexplored space builds immediate chaos behind you, while lingering restores order at a distance. You can deliberately overload tiles to wall off pursuing enemies or seal escape routes.

### 3. Per-Tick Cellular Automaton Diffusion
Each turn, active tiles update synchronously:

```python
neighbor_average = sum(neighbor.entropy for neighbor in neighbors) / 6.0
entropy += neighbor_average * SPREAD_RATE
entropy -= DECAY_RATE
entropy = clamp(entropy, 0.0, 9.0)

if entropy >= collapse_threshold and not tile.anchored:
    tile.state = WALL
elif entropy <= dissolve_threshold and not tile.anchored:
    tile.state = OPEN
```

---

## 🗺️ Procedural Biomes

Biome selection is calculated from deterministic 2D multi-octave noise fields:

| Biome | Color Theme | Mechanical Modifier |
|---|---|---|
| **Crystal Fields** | Cyan / Crystalline | Sluggish `SPREAD_RATE = 0.05`. Entropy spreads slowly, rewarding calculated maneuvering. |
| **Ash Region** | Rust / Charcoal | Volatile crust. Lower collapse threshold (`8.0`). Walls form rapidly. |
| **Flux Ocean** | Deep Violet | Adjacency rotates dynamically every 8 turns, shifting neighbor connections. |
| **Golden Hive** | Radiant Amber | High-energy bio-nodes. Elevated resource node spawn rate (`2.5x`). |

---

## ⚡ Mutation Abilities

Players harvest Energy Shards and Void Catalysts to discharge abilities:

1. **Entropy Pulse** (Cost: 25 EN): Emits a shockwave resetting all tiles within radius 2 to exactly 5.0.
2. **Temporal Rewind** (Cost: 20 EN): Restores player position and reverses the exact entropy deltas caused by your previous move.
3. **Entropy Anchor** (Cost: 15 EN): Marks a hex as immune to entropy changes and wall collapse.
4. **Induced Collapse** (Cost: 30 EN): Forces target hex to 9.0 entropy, collapsing it into an impassable solid wall.
5. **Phase Shift** (Cost: 20 EN): Grants quantum fluidity. Your next move can penetrate a solid wall, dissolving it into open space.
6. **Entropy Siphon** (Cost: 10 EN): Drains all entropy from a target hex down to 0.0, converting the disorder into player energy.

---

## 👾 Enemy AI Heuristics

Enemies do not blindly follow pathfinding to the player—they interact with the living entropy field:

- **Chaos Wraith**: Drawn toward disorder. Always steps onto the accessible neighboring tile with the highest entropy value.
- **Guardian Drone**: Defends low-entropy sanctuaries (< 3.0). Patrols calm zones and aggressively intercepts players who intrude into them.
- **Entropy Spider**: Skulks along moderate-entropy fringes. As it moves, it deposits massive entropy (+3.5) on the tile it just vacated, trapping pursuers behind instant walls.

---

## 🌩️ Dynamic Weather

Triggered dynamically at higher exploration depths:
- **Zero Frost**: Halts all entropy changes, diffusion, and wall transitions for 5 turns.
- **Entropy Rain**: Random active tiles gain +1 entropy each tick.
- **Resonance**: Alternating tiles mirror the entropy of opposing neighbors.
- **Glitch Storm**: Inverts cellular automaton rules (decay increases entropy, spread spikes).

---

## 🚀 Game Modes & Holographic Command Hub

The opening screen features a living animated cellular automaton simulation backdrop with a glowing procedural vector emblem and interactive mode cards:

1. **Tutorial Bootcamp (Beginner)**: Interactive training matrix teaching core mechanics through 5 guided milestones:
   - *Milestone 1*: Movement & the $+2 / +1 / -1$ perturbation wave.
   - *Milestone 2*: Harvesting Energy Shards and Void Catalysts.
   - *Milestone 3*: Triggering the $9.0$ terrain collapse into solid walls.
   - *Milestone 4*: Discharging Entropy Pulse [1] and Temporal Rewind [2].
   - *Milestone 5*: Field graduation and transition to live operations.
2. **Endless Voyage (Standard)**: Infinite procedurally generated roguelike. Sculpt the cellular field and explore as deep into uncharted space as you can survive.
3. **Daily Challenge (Synchronized)**: Global seed synchronized to today's UTC date (`YYYY-MM-DD`). Compete with other operatives on the daily leaderboard.
4. **Chaos Overload (Time Attack / High Tension)**: Accelerated cellular diffusion (`spread_rate = 0.26`) and aggressive wall collapses (`threshold = 7.5`). Fast-paced survival where every movement is magnified.
5. **Zen Harmonic (Calm Matrix Sandbox)**: Relaxed exploration mode with reduced entropy spread (`0.08`), enhanced decay, and peaceful non-damaging entities. Experiment freely with cellular automaton rules and abilities.
6. **Ghost Theater (Replay Viewer)**: Watch previous runs unfold or race against recorded translucent `.hexr` ghost trails.

---

## 📖 In-Game Holographic Guidebook & Codex

Accessible from both the **Main Menu** and the **In-Game Pause Menu** (Hotkey `G`):
- **Chapter 1: The Living Cellular Matrix**: Mathematics of entropy diffusion, wall collapse at $\ge 9.0$, and wall dissolution at $\le 1.0$.
- **Chapter 2: Controls & Hex Navigation**: Complete breakdown of Letter keys, Arrow keys, Numpad, and Mouse input.
- **Chapter 3: The 4 Biomes**: Crystal Fields, Ash Region, Flux Ocean, and Golden Hive.
- **Chapter 4: Entropy-Seeking AI**: Heuristics of the Chaos Wraith, Guardian Drone, and Entropy Spider.
- **Chapter 5: Tactical Mutations**: Detailed breakdown of all 6 abilities, energy costs, and defensive strategies.
- **Chapter 6: Weather & Time Anomalies**: Deep stratum environmental events and physics inversions.

---

## 🎮 Input Controls, Arrow Keys & Dynamic Keybinding

Hex Entropy natively supports multiple control schemes tailored for hexagonal geometry:

- **Arrow Keys**:
  - `LEFT`: Move West `(-1, 0)`
  - `RIGHT`: Move East `(+1, 0)`
  - `UP`: Move North-East `(+1, -1)`
  - `DOWN`: Move South-West `(-1, +1)`
  - **Diagonal Dual-Key Chords**: Pressing `UP + LEFT` moves North-West `(0, -1)`, and `DOWN + RIGHT` moves South-East `(0, +1)`!
- **Letter Keys (WASD / QWEZXC)**:
  - `E`: North-East | `W`: North-West | `D`: East | `A`: West | `X` / `C`: South-East | `Z`: South-West
- **Numeric Keypad**: Standard roguelike hex layout (`7`, `9`, `6`, `3`, `1`, `4`, `5`).
- **Mouse Clicks**: Click any adjacent tile to move.
- **Rebindable Keybindings**: Open **Settings -> Rebind Keybindings** to interactively reassign any movement or ability key. Keybindings automatically save to `config.json` and persist across sessions.

---

## 👤 Operative Profiles & Guest Play

Hex Entropy features an offline-first, local account and profile system:

- **Instant Guest Play**: Jump immediately into gameplay with zero friction or setup.
- **Operative Registration & Login**: Create a persistent profile with a username and security passkey (salted SHA-256 password hashing).
- **Profile-Isolated Persistence**:
  - Independent mid-game run saves per player.
  - Personal lifetime telemetry statistics (turns survived, entropy generated, deepest depth, walls collapsed).
  - Profile identification on daily challenge leaderboards.

---

## 🛠️ Building & Running All Three Targets

### Prerequisites
Python 3.10, 3.11, or 3.12:
```bash
pip install -r requirements.txt
```

---

### 📦 Compiling to a Single `.exe` & Sharing with Anyone

You can compile the entire game into a **single, self-contained Windows executable file** that can be sent to anyone and runs instantly on any Windows PC **without installing Python or any dependencies**:

#### Step 1: Run the Build Command
In the root directory, execute:
```bash
python scripts/build_exe.py
```
*(Or simply double-click `scripts\build_exe.bat`)*

#### Step 2: Locate the Compiled Binary
Once the build completes, find your standalone executable at:
```
Hexentropy\dist\HexEntropy.exe
```

#### Step 3: Send It to Anyone
- **Zero Installation**: The recipient does **not** need Python, Pygame, or any libraries installed.
- **Single File**: Everything (Python runtime, Pygame-CE, NumPy, all procedural rendering, sound synthesis, and game logic) is self-contained inside `HexEntropy.exe`.
- **How to Play**: Simply copy or email `HexEntropy.exe` (or zip it). The recipient just double-clicks `HexEntropy.exe` to play immediately!

#### Linux / macOS Binaries:
```bash
chmod +x scripts/build_exe.sh
./scripts/build_exe.sh
```
Outputs standalone binary in `dist/HexEntropy`.

### 2. In-Browser Web Build (pygbag WebAssembly)

Run in your browser with zero installation:

#### Windows:
```cmd
scripts\build_web.bat
```

#### Linux / macOS:
```bash
chmod +x scripts/build_web.sh
./scripts/build_web.sh
```

#### Previewing Locally:
```bash
python -m http.server --directory build/web/ 8000
```
Navigate to `http://localhost:8000` in your web browser.

---

### 3. Desktop Widget Mode

Launch Hex Entropy as a compact, frameless, always-on-top desktop companion:

#### Windows:
```cmd
scripts\run_widget.bat
```

#### Command Line:
```bash
python -m hexentropy --widget
```

- **Frameless Window**: Clean aesthetic without title bars.
- **Always-on-Top**: Pinned above other application windows.
- **Draggable Header**: Click and drag the top 28px bar to position anywhere on screen.

---

## 📊 Automated Test Suite

Hex Entropy includes a comprehensive unit and integration test suite:

```bash
pytest -v tests
```

Tests cover:
- Pointy-topped hex coordinate math, cube rounding, distance, neighbor rings (`test_hexgrid.py`).
- Exact `+2 / +1 / -1` movement perturbation formulas, CA diffusion, and wall transitions (`test_entropy.py`).
- Deterministic world generation diff verification across seeds (`test_world_determinism.py`).
- Chaos Wraith, Guardian Drone, and Entropy Spider AI scoring heuristics (`test_ai.py`).
- Compact replay move string serialization and ghost trail simulation (`test_replay.py`).
- Full game loop lifecycle and daily challenge integration (`test_game_integration.py`).

---

## 📁 Repository Structure

```
Hexentropy/
├── hexentropy/
│   ├── __init__.py
│   ├── __main__.py          # Entry point, CLI args (--widget, --seed, --daily, --config, etc.)
│   ├── config.py            # Tunable constants, biomes, depth table, JSON override support
│   ├── hexgrid.py           # Axial & cube hex coordinate math, rings, distance, pixel projection
│   ├── world.py             # Infinite chunked generation, deterministic 2D noise, biomes, LRU cache
│   ├── entropy.py           # CA simulation rules, movement deltas, tick update, wall/open transitions
│   ├── ai.py                # Pluggable enemy AI heuristics (Chaos Wraith, Guardian Drone, Entropy Spider)
│   ├── entities.py          # Player, Enemy, Resource, Ability dataclasses & state
│   ├── abilities.py         # Mutation/ability system (Entropy Pulse, Rewind, Anchor, Collapse, Phase Shift, Siphon)
│   ├── weather.py           # Dynamic weather modifiers (Entropy Rain, Zero Frost, Resonance, Glitch Storm)
│   ├── render.py            # Procedural Tron neon glow, bloom layering, particles, screen shake
│   ├── audio.py             # 100% synthesized procedural SFX & generative ambient music via numpy
│   ├── ui.py                # HUD, menus (main, pause, settings, stats, leaderboard, mutations)
│   ├── replay.py            # Ghost recording, move string serialization, playback engine
│   ├── save.py              # Save/resume run state, settings, stats persistence (JSON)
│   ├── daily_seed.py        # Date-based deterministic seed, leaderboard tracking & hooks
│   ├── widget_mode.py       # Borderless, always-on-top widget launcher & mini-layout
│   ├── game.py              # Central game loop, state machine, event dispatch, screenshot/GIF
│   └── web/
│       └── index_template.html  # Pygbag web wrapper page with cyber styling
├── tests/
│   ├── test_hexgrid.py      # Unit tests for coordinate math, distance, rings
│   ├── test_entropy.py      # Unit tests for +2/+1/-1 rule, CA spread/decay, wall collapse
│   ├── test_world_determinism.py # Unit tests verifying identical seed regeneration
│   ├── test_ai.py           # Unit tests for enemy AI heuristic scoring & path choices
│   ├── test_replay.py       # Unit tests for move log recording & ghost verification
│   └── test_game_integration.py # Headless game loop integration tests
├── scripts/
│   ├── build_exe.py         # Cross-platform PyInstaller packaging script
│   ├── build_exe.bat        # Windows one-click executable builder
│   ├── build_exe.sh         # Linux / macOS executable builder
│   ├── build_web.sh         # pygbag WebAssembly builder
│   ├── build_web.bat        # Windows pygbag helper
│   ├── run_widget.bat       # Windows one-click widget mode launcher
│   └── run_widget.sh        # Unix widget mode launcher
├── .github/
│   ├── workflows/
│   │   └── ci.yml           # CI: lint, pytest, and multi-target build verification
│   └── ISSUE_TEMPLATE/
│       ├── bug_report.md
│       └── feature_request.md
├── requirements.txt         # Dependencies: pygame-ce, numpy, pytest, pyinstaller, pygbag
├── pyproject.toml           # Modern package definition and build configuration
├── README.md                # Comprehensive documentation
├── LICENSE                  # MIT License
├── CONTRIBUTING.md          # Open-source contribution guidelines
├── CODE_OF_CONDUCT.md       # Community standards
└── CHANGELOG.md             # Version history
```

---

## 📜 License

Hex Entropy is licensed under the [MIT License](LICENSE).
Feel free to fork, modify, redistribute, and study. Contributions are warmly welcomed!
