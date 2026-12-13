"""
tests.test_guidebook_and_tutorial
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Comprehensive tests for:
1. In-game Guidebook / Codex chapter contents, pagination, and keyboard handling.
2. Beginner Tutorial milestone state machine (Steps 1 through 5).
3. Arrow Keys navigation and diagonal chord translations.
4. Interactive keybinding remapping and persistence.
"""

import os
import tempfile
import pygame
import pytest

from hexentropy.config import GameConfig, DEFAULT_KEYBINDINGS
from hexentropy.guidebook import CHAPTERS, UIGuidebookViewer
from hexentropy.game import (
    Game,
    STATE_MENU,
    STATE_PLAYING,
    STATE_PAUSED,
    STATE_SETTINGS,
    STATE_GUIDEBOOK,
    STATE_KEYBINDINGS,
    MODE_TUTORIAL,
    MODE_ENDLESS,
)
from hexentropy.world import RESOURCE_ENERGY


@pytest.fixture(autouse=True)
def setup_headless_pygame():
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    pygame.init()
    yield
    pygame.quit()


def test_guidebook_chapters_and_pagination():
    """Verify all 6 guidebook chapters are complete and pagination navigates correctly."""
    assert len(CHAPTERS) == 6

    # Verify each chapter has full contents
    expected_titles = [
        "1. THE ENTROPY SIMULATION",
        "2. CONTROLS & NAVIGATION",
        "3. THE FOUR BIOMES",
        "4. ENTROPY-SEEKING AI",
        "5. TACTICAL ABILITIES",
        "6. WEATHER & ANOMALIES",
    ]
    for idx, ch in enumerate(CHAPTERS):
        assert ch.title == expected_titles[idx]
        assert len(ch.paragraphs) >= 2
        assert len(ch.callouts) >= 3
        assert len(ch.accent_color) == 3

    # Viewer pagination
    viewer = UIGuidebookViewer(pygame.Rect(0, 0, 800, 600))
    assert viewer.current_page == 0

    viewer.next_page()
    assert viewer.current_page == 1

    viewer.prev_page()
    assert viewer.current_page == 0

    # Wrap around backward
    viewer.prev_page()
    assert viewer.current_page == 5

    # Wrap around forward
    viewer.next_page()
    assert viewer.current_page == 0

    # Keyboard event handling
    ev_next = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT)
    assert viewer.handle_event(ev_next) == "page"
    assert viewer.current_page == 1

    ev_close = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
    assert viewer.handle_event(ev_close) == "close"


def test_keybinding_configuration_and_rebind():
    """Verify dynamic keybinding changes, label mapping, and reset functionality."""
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg_path = os.path.join(tmpdir, "test_config.json")
        cfg = GameConfig()

        # Check default key
        assert cfg.get_key_name("move_e") == "d"
        assert cfg.get_key_name("ability_1") == "1"

        # Rebind keys
        cfg.set_key_binding("move_e", "right")
        cfg.set_key_binding("ability_1", "f")
        assert cfg.get_key_name("move_e") == "right"
        assert cfg.get_key_name("ability_1") == "f"

        # Save and reload
        cfg.save(cfg_path)
        loaded = GameConfig.load(cfg_path)
        assert loaded.get_key_name("move_e") == "right"
        assert loaded.get_key_name("ability_1") == "f"

        # Reset to defaults
        loaded.reset_key_bindings()
        assert loaded.get_key_name("move_e") == "d"
        assert loaded.get_key_name("ability_1") == "1"


def test_arrow_keys_and_hotkeys_gameplay():
    """Verify Arrow Keys translate to correct axial directions on pointy-topped grid."""
    game = Game(seed=4242, no_audio=True)
    game.start_new_run(mode=MODE_ENDLESS)

    # Player starts at (0, 0)
    assert (game.player.q, game.player.r) == (0, 0)

    # Arrow Key Right -> East (1, 0)
    ev_right = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT)
    game._handle_playing_events(ev_right)
    assert (game.player.q, game.player.r) == (1, 0)

    # Arrow Key Left -> West (-1, 0) from (1, 0) returns to (0, 0)
    ev_left = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT)
    game._handle_playing_events(ev_left)
    assert (game.player.q, game.player.r) == (0, 0)

    # Arrow Key Up -> North-East (1, -1)
    ev_up = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP)
    game._handle_playing_events(ev_up)
    assert (game.player.q, game.player.r) == (1, -1)

    # Arrow Key Down -> South-West (-1, 1) returns to (0, 0)
    ev_down = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)
    game._handle_playing_events(ev_down)
    assert (game.player.q, game.player.r) == (0, 0)

    game.quit()


def test_tutorial_bootcamp_milestone_progression():
    """Verify the 5 interactive tutorial milestones from initiation to graduation."""
    game = Game(seed=98765, no_audio=True)
    game.start_new_run(mode=MODE_TUTORIAL)

    assert game.current_mode == MODE_TUTORIAL
    assert game.tutorial_step == 1
    assert game.tutorial_moves_taken == 0
    assert game.tutorial_completed is False

    # Step 1: Take 3 steps
    game.execute_player_move(1, 0)
    assert game.tutorial_step == 1
    assert game.tutorial_moves_taken == 1

    game.execute_player_move(0, 1)
    assert game.tutorial_step == 1
    assert game.tutorial_moves_taken == 2

    game.execute_player_move(-1, 0)
    # 3 moves reached -> transitions to Step 2 and generates an energy shard
    assert game.tutorial_step == 2
    eq, er = game.player.q + 1, game.player.r
    assert game.world.get_tile(eq, er).resource == RESOURCE_ENERGY

    # Step 2: Step onto the Energy Shard
    initial_resources = game.player.resources_collected
    game.execute_player_move(1, 0)
    assert game.player.resources_collected == initial_resources + 1
    # Resource collected -> transitions to Step 3 and primes unstable cluster
    assert game.tutorial_step == 3
    cq, cr = game.player.q + 1, game.player.r
    assert game.world.get_tile(cq, cr).entropy >= 7.5

    # Step 3: Trigger a wall collapse
    # Step next to or onto the unstable tile to push entropy >= 9.0
    game.execute_player_move(1, 0)
    assert game.tutorial_step == 4
    assert game.player.energy >= 80

    # Step 4: Discharge Pulse [1] and Rewind [2]
    assert game.tutorial_pulse_used is False
    assert game.tutorial_rewind_used is False

    game.execute_player_ability("entropy_pulse")
    assert game.tutorial_pulse_used is True
    assert game.tutorial_step == 4  # Still need rewind

    game.execute_player_ability("rewind")
    assert game.tutorial_rewind_used is True

    # Step 5: Graduation Complete
    assert game.tutorial_step == 5
    assert game.tutorial_completed is True

    game.quit()


def test_menu_guidebook_and_settings_navigation():
    """Verify navigating between Menu, Guidebook, Settings, and Keybindings states."""
    game = Game(seed=1111, no_audio=True)
    assert game.state == STATE_MENU

    # Open Guidebook from Menu
    game.open_guidebook()
    assert game.state == STATE_GUIDEBOOK
    assert game.previous_menu_state == STATE_MENU

    # Close Guidebook -> returns to Menu
    res = game.guidebook_viewer.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert res == "close"
    game.set_state(game.previous_menu_state)
    assert game.state == STATE_MENU

    # Open Settings -> Rebind Keybindings
    game.set_state(STATE_SETTINGS)
    assert game.state == STATE_SETTINGS

    game.set_state(STATE_KEYBINDINGS)
    assert game.state == STATE_KEYBINDINGS

    # Back from Keybindings returns to Settings
    game.keybinds_menu.on_back()
    assert game.state == STATE_SETTINGS

    game.quit()
