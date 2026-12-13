# Changelog

All notable changes to **Hex Entropy** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-09-02

### Added
- **Core Engine**: Full 100% Python engine built on `pygame-ce` and `numpy`.
- **Procedural Visuals**: Tron-style neon glow aesthetic with layered translucent additive bloom passes, animated entropy pulses, cracking telegraphs, and screen shake.
- **Procedural Audio**: 100% synthesized sound effects (movement blips, warning cracks, wall collapse rumbles, chime dissolves, ability triggers) and generative 8-second ambient cyber music loop via NumPy waveforms. Safe fallback for headless CI environments.
- **Three Runnable Targets**:
  - Desktop Standalone Binary (PyInstaller for Windows, Linux, macOS)
  - WebAssembly In-Browser Build (`pygbag` WASM with `index_template.html`)
  - Desktop Widget Mode (`--widget` frameless always-on-top window with OS-level pinning and mouse dragging)
- **Cellular Automaton Entropy Mechanics**:
  - Movement perturbation formula: target (+2), immediate ring (+1), second ring (-1).
  - Per-tick diffusion formula: `entropy += neighbor_average * SPREAD_RATE - DECAY_RATE`.
  - Wall collapse at entropy >= 9.0; wall dissolution at entropy <= 1.0.
- **Biomes**: Four mechanically distinct procedural biomes:
  - Crystal Fields (sluggish entropy spread)
  - Ash Region (aggressive wall collapse thresholds)
  - Flux Ocean (periodic dynamic neighbor adjacency rotations)
  - Golden Hive (elevated energy resource density)
- **Enemy AI System**: Pluggable heuristic strategies:
  - Chaos Wraith (entropy gradient climber)
  - Guardian Drone (calm zone defender / interceptor)
  - Entropy Spider (lays tactical entropy web traps)
- **Ability System**: 6 tactical active abilities:
  - Entropy Pulse (resets radius 2 to 5.0)
  - Temporal Rewind (inverts position and exact entropy deltas)
  - Entropy Anchor (renders tile immune to simulation changes)
  - Induced Collapse (forces immediate solid wall barrier)
  - Phase Shift (allows passing through and dissolving a wall)
  - Entropy Siphon (drains tile to 0.0, restoring player energy)
- **Dynamic Weather System**:
  - Zero Frost (freezes all entropy changes for 5 turns)
  - Entropy Rain (random +1 entropy drops)
  - Resonance (alternating hexes mirror opposite neighbors)
  - Glitch Storm (inverts cellular decay/spread rules)
- **Daily Challenge Mode**: Seed derived deterministically from UTC date (`YYYY-MM-DD`) with local JSON leaderboard tracking and pluggable backend stub.
- **Replay & Ghost System**: Move-string recording format (`.hexr`) and ghost player rendering alongside live gameplay.
- **Full Run State Persistence**: Mid-game save and resume (`run_save.json`), lifetime telemetry statistics (`statistics.json`), and custom JSON configuration loading.
- **Accessibility & Settings**: Colorblind-friendly palette toggle (blue/yellow/white scale) and screen shake toggle.
- **Testing & CI**: 24 automated unit and integration tests passing with 100% coverage across coordinates, simulation math, determinism, AI, and replay. GitHub Actions CI matrix.
