"""
Unit tests for move logging, compact replay string serialization, and ghost playback.
"""

import os
import tempfile
import pytest
from hexentropy.replay import (
    ReplayRecorder,
    ReplayData,
    GhostPlayer,
    MOVE_TO_CHAR,
    CHAR_TO_MOVE,
)


def test_replay_recording_and_move_string():
    """Verify recording of movement vectors and ability hotkeys into compact strings."""
    recorder = ReplayRecorder(seed=123456)

    # Move East (+1, 0)
    recorder.record_move_vector(1, 0)
    # Move North-East (+1, -1)
    recorder.record_move_vector(1, -1)
    # Wait
    recorder.record_wait()
    # Ability 1
    recorder.record_ability(1)
    # Move West (-1, 0)
    recorder.record_move_vector(-1, 0)

    move_str = recorder.get_move_string()
    assert move_str == "EN.1A"

    data = recorder.export_replay(final_depth=12, score=2450, date_str="2026-09-02")
    assert data.seed == 123456
    assert data.moves == "EN.1A"
    assert data.total_turns == 5
    assert data.final_depth == 12
    assert data.score == 2450


def test_replay_file_save_and_load():
    """Verify replay data serializes and deserializes accurately to/from disk."""
    original = ReplayData(
        seed=987654,
        moves="EEEDSSSW..123",
        total_turns=13,
        final_depth=24,
        score=5800,
        date="2026-09-02",
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        fpath = os.path.join(tmpdir, "test_run.hexr")
        original.save(fpath)
        loaded = ReplayData.load(fpath)

        assert loaded.seed == original.seed
        assert loaded.moves == original.moves
        assert loaded.total_turns == original.total_turns
        assert loaded.final_depth == original.final_depth
        assert loaded.score == original.score
        assert loaded.date == original.date


def test_ghost_player_playback_simulation():
    """Verify GhostPlayer accurately reconstructs positions and trail from move string."""
    # E -> (1, 0), N (1, -1) -> (2, -1), A (-1, 0) -> (1, -1)
    moves = "ENA"
    replay = ReplayData(seed=111, moves=moves)
    ghost = GhostPlayer(replay)

    assert ghost.q == 0 and ghost.r == 0
    assert not ghost.finished

    # Step 1: E (1, 0)
    gq, gr = ghost.step()
    assert (gq, gr) == (1, 0)
    assert ghost.trail[-1] == (1, 0)

    # Step 2: N (+1, -1) -> (2, -1)
    gq, gr = ghost.step()
    assert (gq, gr) == (2, -1)
    assert ghost.trail[-1] == (2, -1)

    # Step 3: A (-1, 0) -> (1, -1)
    gq, gr = ghost.step()
    assert (gq, gr) == (1, -1)
    assert ghost.finished

    # Subsequent steps remain at final position
    gq, gr = ghost.step()
    assert (gq, gr) == (1, -1)
    assert ghost.finished
