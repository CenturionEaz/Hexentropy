"""
Integration test for full Game loop lifecycle, turns, abilities, and persistence.
"""

import os
import pytest
import pygame
from hexentropy.config import GameConfig
from hexentropy.game import Game, STATE_PLAYING, STATE_MENU, STATE_GAMEOVER
from hexentropy.abilities import ABILITIES
from hexentropy.daily_seed import get_daily_seed


def test_game_initialization_and_turn_progression():
    """Verify headless game run loop, turn execution, movement, and abilities."""
    # Ensure headless environment for SDL
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"

    config = GameConfig(window_width=800, window_height=600)
    game = Game(config=config, seed=12345, no_audio=True)

    assert game.state == STATE_MENU

    # Start run
    game.start_new_run(seed=12345)
    assert game.state == STATE_PLAYING
    assert game.player.q == 0 and game.player.r == 0
    assert game.turn_number == 1

    # Move East (+1, 0)
    game.execute_player_move(1, 0)
    assert game.player.q == 1 and game.player.r == 0
    assert game.turn_number == 2
    assert game.player.turns_survived == 1
    assert game.player.total_entropy_generated > 0

    # Move North-East (+1, -1)
    game.execute_player_move(1, -1)
    assert game.player.q == 2 and game.player.r == -1
    assert game.turn_number == 3

    # Wait turn
    game.execute_player_wait()
    assert game.turn_number == 4

    # Execute Ability 1: Entropy Pulse
    game.execute_player_ability("entropy_pulse")
    assert game.turn_number == 5
    assert game.player.ability_cooldowns.get("entropy_pulse", 0) > 0

    # Execute Ability 2: Rewind
    game.execute_player_ability("rewind")
    assert game.turn_number == 6

    # Verify frame update and draw execute without throwing
    game.update()
    game.draw()

    game.quit()


def test_daily_challenge_mode_integration():
    """Verify daily mode launches properly with deterministic date seed."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"

    game = Game(seed=get_daily_seed(), daily_mode=True, no_audio=True)
    assert game.daily_mode is True
    assert game.state == STATE_PLAYING
    assert game.seed == get_daily_seed()
    game.quit()


def test_config_json_roundtrip():
    """Verify config.json serializes and deserializes accurately."""
    import tempfile
    original = GameConfig(
        window_width=1600,
        window_height=900,
        baseline_spread_rate=0.22,
        collapse_threshold=8.5,
    )
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "test_config.json")
        original.save(path)
        loaded = GameConfig.load(path)
        assert loaded.window_width == 1600
        assert loaded.window_height == 900
        assert pytest.approx(loaded.baseline_spread_rate, 0.001) == 0.22
        assert pytest.approx(loaded.collapse_threshold, 0.001) == 8.5


def test_replay_saving_and_gif_toggle():
    """Verify in-game replay saving and GIF recording toggling."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"

    game = Game(seed=554433, no_audio=True)
    game.start_new_run()

    # Move a few times
    game.execute_player_move(1, 0)
    game.execute_player_move(0, 1)

    # Save replay
    game.save_current_replay()
    assert os.path.isdir("replays")

    # Toggle GIF recording
    assert not game.gif_recording
    game.toggle_gif_recording()
    assert game.gif_recording
    game.toggle_gif_recording()
    assert not game.gif_recording

    game.quit()


def test_game_modes_and_account_switching():
    """Verify distinct game modes (Chaos Overload, Zen Harmonic) and profile switching."""
    from hexentropy.game import MODE_ENDLESS, MODE_CHAOS, MODE_ZEN
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"

    game = Game(seed=123987, no_audio=True)

    # Initial profile is Guest
    assert game.account_mgr.is_guest() is True
    assert game.account_mgr.get_username() == "Guest"

    # Start Chaos Overload
    game.start_new_run(mode=MODE_CHAOS)
    assert game.current_mode == MODE_CHAOS
    assert game.config.baseline_spread_rate == 0.26
    assert game.config.collapse_threshold == 7.5

    # Start Zen Harmonic
    game.start_new_run(mode=MODE_ZEN)
    assert game.current_mode == MODE_ZEN
    assert game.config.baseline_spread_rate == 0.08
    assert game.config.collapse_threshold == 9.0

    # Start Endless Voyage
    game.start_new_run(mode=MODE_ENDLESS)
    assert game.current_mode == MODE_ENDLESS
    assert game.config.baseline_spread_rate == 0.15

    # Point account manager to temporary file for isolated test execution
    import tempfile
    from hexentropy.accounts import AccountManager
    with tempfile.TemporaryDirectory() as tmpdir:
        game.account_mgr = AccountManager(filepath=os.path.join(tmpdir, "test_acc.json"))
        ok, _ = game.account_mgr.register("Valkyrie", "pass1234")
        assert ok is True
        assert game.account_mgr.get_username() == "Valkyrie"

    game.quit()


def test_settings_toggles_and_visual_feedback():
    """Verify settings toggles update config, button text, and colors dynamically."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"

    game = Game(seed=5555, no_audio=True)
    game.set_state("settings")

    # Initial states
    initial_cb = game.config.colorblind_mode
    initial_shake = game.config.screen_shake_enabled
    initial_mute = game.audio.muted

    assert ("ON" in game.settings_buttons[0].text) if initial_cb else ("OFF" in game.settings_buttons[0].text)
    assert ("ENABLED" in game.settings_buttons[1].text) if initial_shake else ("DISABLED" in game.settings_buttons[1].text)

    # Toggle colorblind
    game.toggle_colorblind()
    assert game.config.colorblind_mode is not initial_cb
    assert ("ON" in game.settings_buttons[0].text) if (not initial_cb) else ("OFF" in game.settings_buttons[0].text)

    # Toggle screen shake
    game.toggle_screen_shake()
    assert game.config.screen_shake_enabled is not initial_shake
    assert ("ENABLED" in game.settings_buttons[1].text) if (not initial_shake) else ("DISABLED" in game.settings_buttons[1].text)

    # Toggle mute
    game.toggle_mute()
    assert game.audio.muted is not initial_mute
    assert ("MUTED" in game.settings_buttons[2].text) if (not initial_mute) else ("ACTIVE" in game.settings_buttons[2].text)

    game.quit()


def test_audio_engine_synthesis_and_stereo_compatibility():
    """Verify procedural waveforms synthesize cleanly into stereo/mono sounds."""
    from hexentropy.audio import ProceduralAudioEngine
    import numpy as np

    engine = ProceduralAudioEngine()
    assert engine.enabled is True
    assert engine.ambient_sound is not None

    # Verify all SFX were generated and cached
    for sfx_name in ["move", "crack", "collapse", "dissolve", "resource", "ability", "hurt"]:
        assert sfx_name in engine.sfx_cache
        assert engine.sfx_cache[sfx_name] is not None

    # Test custom 1D array synthesis
    sine_1d = np.sin(np.linspace(0, 2 * np.pi, 4410)) * 0.5
    sound = engine._make_sound(sine_1d)
    assert sound is not None

    # Test mute toggle starts/stops music
    engine.start_music()
    assert engine.muted is False
    engine.toggle_mute()
    assert engine.muted is True
    engine.toggle_mute()
    assert engine.muted is False



