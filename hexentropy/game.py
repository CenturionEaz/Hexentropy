"""
hexentropy.game
~~~~~~~~~~~~~~~
Central Game engine, state machine, turn dispatch cycle, input handling,
screenshot/GIF capture, and integration of all simulation subsystems.
"""

from __future__ import annotations
import os
import sys
import time
import random
from typing import Dict, List, Tuple, Optional, Any
import pygame

from hexentropy.config import (
    GameConfig,
    BIOMES,
    get_difficulty_for_depth,
)
from hexentropy.hexgrid import (
    hex_distance,
    get_neighbors,
    hex_to_pixel,
    pixel_to_hex,
    HEX_DIRECTIONS,
)
from hexentropy.world import (
    World,
    Tile,
    STATE_OPEN,
    STATE_WALL,
    RESOURCE_ENERGY,
    RESOURCE_STABILIZER,
    RESOURCE_CATALYST,
)
from hexentropy.entropy import (
    EntropySimulator,
    SimulationEvent,
)
from hexentropy.entities import Player, Enemy
from hexentropy.ai import execute_enemy_turn, AIResult
from hexentropy.abilities import ABILITIES, execute_ability
from hexentropy.weather import WeatherManager, WeatherModifier, create_clear_weather
from hexentropy.audio import ProceduralAudioEngine
from hexentropy.render import ProceduralRenderer, Camera
from hexentropy.ui import UIManager, UIButton, UIModeCard, UIAccountModal, UIKeybindsMenu
from hexentropy.accounts import AccountManager
from hexentropy.guidebook import UIGuidebookViewer
from hexentropy.replay import ReplayRecorder, GhostPlayer, ReplayData
from hexentropy.save import (
    save_run_state,
    load_run_state,
    delete_run_save,
    has_active_save,
    record_run_stats,
    load_stats,
)
from hexentropy.daily_seed import (
    get_daily_seed,
    get_daily_date_string,
    calculate_score,
    LocalJsonLeaderboard,
    LeaderboardEntry,
)
from hexentropy.widget_mode import (
    apply_always_on_top,
    WidgetController,
    WIDGET_WIDTH,
    WIDGET_HEIGHT,
)

# Game State Machine Enums
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_MUTATION_SELECT = "mutation_select"
STATE_PAUSED = "paused"
STATE_GAMEOVER = "gameover"
STATE_SETTINGS = "settings"
STATE_STATS = "stats"
STATE_LEADERBOARD = "leaderboard"
STATE_GUIDEBOOK = "guidebook"
STATE_KEYBINDINGS = "keybindings"

# Distinct Game Modes
MODE_TUTORIAL = "tutorial"
MODE_ENDLESS = "endless"
MODE_DAILY = "daily"
MODE_CHAOS = "chaos"
MODE_ZEN = "zen"


class Game:
    """
    Main Hex Entropy application. Coordinates turns, simulation updates,
    audio-visual pipeline, and user interactions.
    """

    def __init__(
        self,
        config: Optional[GameConfig] = None,
        seed: Optional[int] = None,
        widget_mode: bool = False,
        daily_mode: bool = False,
        replay_path: Optional[str] = None,
        no_audio: bool = False,
    ):
        self.config = config or GameConfig()
        self.widget_mode = widget_mode
        self.daily_mode = daily_mode
        self.replay_path = replay_path
        self.no_audio = no_audio

        # Screen & Display initialization
        pygame.init()
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = STATE_MENU

        # Display Setup
        if self.widget_mode:
            self.width = WIDGET_WIDTH
            self.height = WIDGET_HEIGHT
            flags = pygame.NOFRAME
            self.config.hex_size = 26.0
        else:
            self.width = self.config.window_width
            self.height = self.config.window_height
            flags = pygame.FULLSCREEN if self.config.fullscreen else 0

        self.screen = pygame.display.set_mode((self.width, self.height), flags)
        pygame.display.set_caption("Hex Entropy - The Living Roguelike")

        if self.widget_mode:
            apply_always_on_top(self.screen)
            self.widget_ctrl = WidgetController()
        else:
            self.widget_ctrl = None

        # Core subsystems
        self.audio = ProceduralAudioEngine(
            master_volume=self.config.master_volume,
            sfx_volume=self.config.sfx_volume,
            music_volume=self.config.music_volume,
            muted=self.config.muted or self.no_audio,
        )
        self.renderer = ProceduralRenderer(self.config)
        self.camera = Camera(self.width, self.height)
        self.ui = UIManager(self.config)
        self.leaderboard = LocalJsonLeaderboard()
        self.entropy_sim = EntropySimulator(self.config)

        # Simulation & Run variables
        self.seed = seed or (get_daily_seed() if self.daily_mode else random.randint(10000, 999999))
        self.world: Optional[World] = None
        self.player: Optional[Player] = None
        self.enemies: List[Enemy] = []
        self.weather_mgr: Optional[WeatherManager] = None
        self.turn_number: int = 0
        self.score: int = 0
        self.messages: List[str] = []
        self.recorder: Optional[ReplayRecorder] = None
        self.ghost: Optional[GhostPlayer] = None
        self.hovered_hex: Optional[Tuple[int, int]] = None

        # Statistics cache
        self.total_walls_collapsed = 0
        self.total_abilities_used = 0
        self.gif_recording: bool = False
        self.gif_frames: List[pygame.Surface] = []

        # Account & Profile Management
        self.account_mgr = AccountManager()
        self.current_mode = MODE_ENDLESS
        self.mode_cards: List[UIModeCard] = []

        modal_w, modal_h = 320, 310
        self.account_modal = UIAccountModal(
            pygame.Rect((self.width - modal_w) // 2, (self.height - modal_h) // 2, modal_w, modal_h),
            self.account_mgr,
        )
        self.account_btn = UIButton(
            pygame.Rect(self.width - 170, 8, 155, 28),
            "OPERATIVE ACCESS",
            lambda: self.account_modal.open(),
            color=(0, 255, 180),
        )

        # Guidebook & Keybindings
        self.guidebook_viewer = UIGuidebookViewer(
            pygame.Rect((self.width - 820) // 2, (self.height - 540) // 2, 820, 540)
        )
        self.keybinds_menu = UIKeybindsMenu(
            config=self.config,
            on_back=lambda: self.set_state(STATE_SETTINGS),
        )
        self.previous_menu_state = STATE_MENU

        # Tutorial Mission Progression
        self.tutorial_step: int = 1
        self.tutorial_moves_taken: int = 0
        self.tutorial_pulse_used: bool = False
        self.tutorial_rewind_used: bool = False
        self.tutorial_completed: bool = False

        # UI Menus
        self.menu_buttons: List[UIButton] = []
        self.pause_buttons: List[UIButton] = []
        self.gameover_buttons: List[UIButton] = []
        self.settings_buttons: List[UIButton] = []
        self.stats_buttons: List[UIButton] = []
        self.mutation_buttons: List[UIButton] = []
        self._build_ui_buttons()

        # Start generative music
        self.audio.start_music()

        # If daily mode or replay mode requested directly via CLI, start run immediately
        if self.daily_mode:
            self.start_new_run(seed=get_daily_seed(), mode=MODE_DAILY)
        elif self.replay_path and os.path.isfile(self.replay_path):
            self.load_and_start_replay(self.replay_path)

    def _build_ui_buttons(self) -> None:
        """Create clickable UI buttons and mode cards for menus."""
        cx = self.width // 2
        bw = 240
        bh = 38
        gap = 46

        if not self.widget_mode:
            # Cinematic Mode Selection Cards - 6 Cards in 3x2 Grid
            c_w = 340
            c_h = 138
            gap_x = 22
            r1_total = 3 * c_w + 2 * gap_x
            r1_start_x = (self.width - r1_total) // 2
            r1_y = 145

            self.mode_cards = [
                UIModeCard(
                    rect=pygame.Rect(r1_start_x, r1_y, c_w, c_h),
                    mode_id=MODE_TUTORIAL,
                    title="TUTORIAL BOOTCAMP",
                    badge="BEGINNER",
                    badge_color=(0, 255, 180),
                    description="Guided training simulation. Master movement ripples, wall collapses, and tactical abilities.",
                    hotkey_str="1",
                    callback=lambda: self.start_new_run(mode=MODE_TUTORIAL),
                ),
                UIModeCard(
                    rect=pygame.Rect(r1_start_x + c_w + gap_x, r1_y, c_w, c_h),
                    mode_id=MODE_ENDLESS,
                    title="ENDLESS VOYAGE",
                    badge="STANDARD",
                    badge_color=(0, 200, 255),
                    description="Infinite procedural roguelike. Sculpt the living cellular field as deep as you can survive.",
                    hotkey_str="2",
                    callback=lambda: self.start_new_run(mode=MODE_ENDLESS),
                ),
                UIModeCard(
                    rect=pygame.Rect(r1_start_x + 2 * (c_w + gap_x), r1_y, c_w, c_h),
                    mode_id=MODE_DAILY,
                    title="DAILY CHALLENGE",
                    badge="COMPETITIVE",
                    badge_color=(255, 200, 20),
                    description="Synchronized UTC date seed. Compete against global operatives on today's leaderboard.",
                    hotkey_str="3",
                    callback=lambda: self.start_new_run(mode=MODE_DAILY),
                ),
                UIModeCard(
                    rect=pygame.Rect(r1_start_x, 300, c_w, c_h),
                    mode_id=MODE_CHAOS,
                    title="CHAOS OVERLOAD",
                    badge="HIGH TENSION",
                    badge_color=(255, 30, 90),
                    description="Accelerated cellular spread and aggressive early collapses. Fast reflexes mandatory.",
                    hotkey_str="4",
                    callback=lambda: self.start_new_run(mode=MODE_CHAOS),
                ),
                UIModeCard(
                    rect=pygame.Rect(r1_start_x + c_w + gap_x, 300, c_w, c_h),
                    mode_id=MODE_ZEN,
                    title="ZEN HARMONIC",
                    badge="CALM MATRIX",
                    badge_color=(0, 240, 210),
                    description="Reduced entropy accumulation and peaceful simulation. Perfect for experimenting with mechanics.",
                    hotkey_str="5",
                    callback=lambda: self.start_new_run(mode=MODE_ZEN),
                ),
                UIModeCard(
                    rect=pygame.Rect(r1_start_x + 2 * (c_w + gap_x), 300, c_w, c_h),
                    mode_id="replay",
                    title="GHOST THEATER",
                    badge="REPLAY VIEWER",
                    badge_color=(180, 80, 255),
                    description="Inspect and race against past operative run trails. Load recorded .hexr telemetry.",
                    hotkey_str="6",
                    callback=lambda: self.launch_latest_replay(),
                ),
            ]

            # Bottom Bar (Horizontal row of 6 utility buttons)
            btn_w = 166
            btn_h = 36
            btn_gap = 12
            b_total = 6 * btn_w + 5 * btn_gap
            b_start_x = (self.width - b_total) // 2
            b_y = self.height - 50

            has_save = has_active_save(self.account_mgr.get_profile_run_save_path())
            cont_color = (0, 255, 180) if has_save else (90, 110, 130)

            self.menu_buttons = [
                UIButton(pygame.Rect(b_start_x, b_y, btn_w, btn_h), "CONTINUE RUN", lambda: self.resume_saved_run(), hotkey_str="C", color=cont_color),
                UIButton(pygame.Rect(b_start_x + (btn_w + btn_gap), b_y, btn_w, btn_h), "GUIDEBOOK", lambda: self.open_guidebook(), hotkey_str="G", color=(0, 255, 180)),
                UIButton(pygame.Rect(b_start_x + 2 * (btn_w + btn_gap), b_y, btn_w, btn_h), "LEADERBOARD", lambda: self.set_state(STATE_LEADERBOARD), hotkey_str="L"),
                UIButton(pygame.Rect(b_start_x + 3 * (btn_w + btn_gap), b_y, btn_w, btn_h), "TELEMETRY", lambda: self.set_state(STATE_STATS), hotkey_str="T"),
                UIButton(pygame.Rect(b_start_x + 4 * (btn_w + btn_gap), b_y, btn_w, btn_h), "SETTINGS", lambda: self.set_state(STATE_SETTINGS), hotkey_str="O"),
                UIButton(pygame.Rect(b_start_x + 5 * (btn_w + btn_gap), b_y, btn_w, btn_h), "ABORT PROGRAM", lambda: self.quit(), hotkey_str="Q", color=(255, 60, 90)),
            ]
        else:
            # Compact Widget Mode
            y0 = 60
            self.mode_cards = []
            self.menu_buttons = [
                UIButton(pygame.Rect(cx - bw // 2, y0, bw, bh), "TUTORIAL", lambda: self.start_new_run(mode=MODE_TUTORIAL), hotkey_str="1"),
                UIButton(pygame.Rect(cx - bw // 2, y0 + gap, bw, bh), "ENDLESS VOYAGE", lambda: self.start_new_run(mode=MODE_ENDLESS), hotkey_str="2"),
                UIButton(pygame.Rect(cx - bw // 2, y0 + gap * 2, bw, bh), "DAILY CHALLENGE", lambda: self.start_new_run(mode=MODE_DAILY), hotkey_str="3"),
                UIButton(pygame.Rect(cx - bw // 2, y0 + gap * 3, bw, bh), "GUIDEBOOK", lambda: self.open_guidebook(), hotkey_str="G"),
                UIButton(pygame.Rect(cx - bw // 2, y0 + gap * 4, bw, bh), "CONTINUE RUN", lambda: self.resume_saved_run(), hotkey_str="C"),
                UIButton(pygame.Rect(cx - bw // 2, y0 + gap * 5, bw, bh), "SETTINGS", lambda: self.set_state(STATE_SETTINGS), hotkey_str="O"),
                UIButton(pygame.Rect(cx - bw // 2, y0 + gap * 6, bw, bh), "QUIT", lambda: self.quit(), hotkey_str="Q"),
            ]

        # Pause Menu
        py0 = self.height // 2 - 80
        self.pause_buttons = [
            UIButton(pygame.Rect(cx - bw // 2, py0, bw, bh), "RESUME", lambda: self.set_state(STATE_PLAYING), hotkey_str="ESC"),
            UIButton(pygame.Rect(cx - bw // 2, py0 + gap, bw, bh), "GUIDEBOOK / MANUAL", lambda: self.open_guidebook(), hotkey_str="G", color=(0, 255, 180)),
            UIButton(pygame.Rect(cx - bw // 2, py0 + gap * 2, bw, bh), "SAVE & QUIT", lambda: self.save_and_quit()),
            UIButton(pygame.Rect(cx - bw // 2, py0 + gap * 3, bw, bh), "MAIN MENU", lambda: self.set_state(STATE_MENU)),
        ]

        # Game Over Menu
        gy0 = self.height // 2 + 40
        self.gameover_buttons = [
            UIButton(pygame.Rect(cx - bw // 2, gy0, bw, bh), "TRY AGAIN", lambda: self.start_new_run(mode=self.current_mode), hotkey_str="SPACE"),
            UIButton(pygame.Rect(cx - bw // 2, gy0 + gap, bw, bh), "SAVE REPLAY", lambda: self.save_current_replay(), hotkey_str="R"),
            UIButton(pygame.Rect(cx - bw // 2, gy0 + gap * 2, bw, bh), "MAIN MENU", lambda: self.set_state(STATE_MENU)),
        ]

        # Settings Menu
        self._build_settings_buttons()

    def _build_settings_buttons(self) -> None:
        """Construct settings menu buttons reflecting current toggle states and colors."""
        cx = self.width // 2
        bw = 360
        bh = 40
        gap = 48
        sy0 = self.height // 2 - 130

        cb_active = self.config.colorblind_mode
        cb_txt = f"COLORBLIND: {'ON (ACCESSIBLE)' if cb_active else 'OFF (TRON NEON)'}"
        cb_col = (0, 255, 180) if cb_active else (0, 200, 255)

        shake_active = self.config.screen_shake_enabled
        shake_txt = f"SCREEN SHAKE: {'ENABLED' if shake_active else 'DISABLED'}"
        shake_col = (0, 255, 180) if shake_active else (255, 70, 90)

        audio_muted = self.audio.muted
        audio_txt = f"AUDIO: {'MUTED (OFF)' if audio_muted else 'ACTIVE (ON)'}"
        audio_col = (255, 70, 90) if audio_muted else (0, 255, 180)

        self.settings_buttons = [
            UIButton(pygame.Rect(cx - bw // 2, sy0, bw, bh), cb_txt, lambda: self.toggle_colorblind(), color=cb_col),
            UIButton(pygame.Rect(cx - bw // 2, sy0 + gap, bw, bh), shake_txt, lambda: self.toggle_screen_shake(), color=shake_col),
            UIButton(pygame.Rect(cx - bw // 2, sy0 + gap * 2, bw, bh), audio_txt, lambda: self.toggle_mute(), color=audio_col),
            UIButton(pygame.Rect(cx - bw // 2, sy0 + gap * 3, bw, bh), "REBIND KEYBINDINGS", lambda: self.set_state(STATE_KEYBINDINGS), color=(0, 240, 255)),
            UIButton(pygame.Rect(cx - bw // 2, sy0 + gap * 4, bw, bh), "BACK TO MENU", lambda: self.set_state(STATE_MENU)),
        ]

    def open_guidebook(self) -> None:
        """Open interactive in-game codex and record previous state."""
        self.previous_menu_state = self.state
        self.set_state(STATE_GUIDEBOOK)

    def set_state(self, new_state: str) -> None:
        self.state = new_state
        if new_state == STATE_MENU:
            self._build_ui_buttons()
        elif new_state == STATE_SETTINGS:
            self._build_settings_buttons()

    def toggle_colorblind(self) -> None:
        self.config.colorblind_mode = not self.config.colorblind_mode
        self.config.save("config.json")
        self._build_settings_buttons()
        self.audio.play_sfx("move")

    def toggle_screen_shake(self) -> None:
        self.config.screen_shake_enabled = not self.config.screen_shake_enabled
        self.config.save("config.json")
        self._build_settings_buttons()
        self.audio.play_sfx("move")

    def toggle_mute(self) -> None:
        self.audio.toggle_mute()
        self.config.muted = self.audio.muted
        self.config.save("config.json")
        self._build_settings_buttons()
        if not self.audio.muted:
            self.audio.play_sfx("move")

    def start_new_run(self, seed: Optional[int] = None, mode: str = MODE_ENDLESS) -> None:
        """Initialize a fresh procedurally generated run under the selected mode."""
        self.current_mode = mode
        self.daily_mode = (mode == MODE_DAILY)
        self.seed = seed or (get_daily_seed() if self.daily_mode else random.randint(10000, 999999))

        # Mode-specific simulation balance
        if mode == MODE_TUTORIAL:
            self.tutorial_step = 1
            self.tutorial_moves_taken = 0
            self.tutorial_pulse_used = False
            self.tutorial_rewind_used = False
            self.tutorial_completed = False
            self.config.baseline_spread_rate = 0.04
            self.config.collapse_threshold = 9.0
        elif mode == MODE_CHAOS:
            self.config.baseline_spread_rate = 0.26
            self.config.collapse_threshold = 7.5
        elif mode == MODE_ZEN:
            self.config.baseline_spread_rate = 0.08
            self.config.baseline_decay_rate = 0.08
            self.config.collapse_threshold = 9.0
        else:
            self.config.baseline_spread_rate = 0.15
            self.config.collapse_threshold = 9.0

        self.world = World(seed=self.seed, config=self.config)
        self.player = Player(q=0, r=0)

        # Clear starting arena for Tutorial Bootcamp
        if mode == MODE_TUTORIAL:
            self.player.energy = 50
            for dq in range(-3, 4):
                for dr in range(-3, 4):
                    if hex_distance((0, 0), (dq, dr)) <= 3:
                        t = self.world.get_tile(dq, dr)
                        t.state = STATE_OPEN
                        t.entropy = 1.0
                        t.resource = "none"
                        self.world.set_tile(t)

        self.enemies = []
        self.weather_mgr = WeatherManager(rng_seed=self.seed)
        self.turn_number = 1
        self.score = 0

        mode_titles = {
            MODE_TUTORIAL: "TUTORIAL BOOTCAMP [INITIATION]",
            MODE_ENDLESS: "ENDLESS VOYAGE",
            MODE_DAILY: "DAILY CHALLENGE",
            MODE_CHAOS: "CHAOS OVERLOAD [ACCELERATED]",
            MODE_ZEN: "ZEN HARMONIC [CALM MATRIX]",
        }
        self.messages = [
            f"OPERATIVE LOGGED: {self.account_mgr.get_username().upper()}",
            f"Mode: {mode_titles.get(mode, 'VOYAGE')} | Seed: {self.seed}",
            "Move to perturb local entropy. Survive the living labyrinth.",
        ]
        self.recorder = ReplayRecorder(seed=self.seed)
        self.ghost = None
        self.total_walls_collapsed = 0
        self.total_abilities_used = 0

        # Prime initial camera and active chunk area
        self.camera.x, self.camera.y = hex_to_pixel(0, 0, self.config.hex_size)
        self.camera.target_x, self.camera.target_y = self.camera.x, self.camera.y
        self.world.ensure_area(0, 0, self.config.active_simulation_radius)

        self.state = STATE_PLAYING

    def start_daily_run(self) -> None:
        self.start_new_run(seed=get_daily_seed(), is_daily=True)

    def load_and_start_replay(self, replay_path: str) -> None:
        """Load and run a replay file with ghost playback."""
        try:
            rep = ReplayData.load(replay_path)
            self.start_new_run(seed=rep.seed, is_daily=False)
            self.ghost = GhostPlayer(rep)
            self.messages.append(f"GHOST REPLAY LOADED ({rep.total_turns} recorded turns).")
        except Exception as e:
            self.messages.append(f"Failed to load replay: {e}")

    def resume_saved_run(self) -> None:
        """Restore active mid-game run state from save file."""
        save_path = self.account_mgr.get_profile_run_save_path()
        saved = load_run_state(save_path)
        if not saved:
            self.messages.append(f"No active save found for Operative {self.account_mgr.get_username()}.")
            return

        self.seed = saved["seed"]
        self.daily_mode = saved.get("daily_mode", False)
        self.current_mode = saved.get("current_mode", MODE_ENDLESS)
        self.world = World(seed=self.seed, config=self.config)
        self.player = Player.from_dict(saved["player"])
        self.enemies = [Enemy.from_dict(e) for e in saved.get("enemies", [])]
        self.weather_mgr = WeatherManager(rng_seed=self.seed)
        if "weather" in saved:
            self.weather_mgr.current_weather = WeatherModifier.from_dict(saved["weather"])
        self.turn_number = saved.get("turn_number", 1)
        self.score = saved.get("score", 0)
        self.messages = saved.get("messages", ["RUN RESTORED."])
        self.recorder = ReplayRecorder(seed=self.seed)

        # Restore modified active tiles
        for t_dict in saved.get("active_tiles", []):
            tile = Tile.from_dict(t_dict)
            self.world.set_tile(tile)

        self.camera.x, self.camera.y = hex_to_pixel(self.player.q, self.player.r, self.config.hex_size)
        self.camera.target_x, self.camera.target_y = self.camera.x, self.camera.y
        self.state = STATE_PLAYING

    def save_and_quit(self) -> None:
        """Serialize run and return to main menu."""
        if self.player and self.world and self.weather_mgr:
            active_list = [t.to_dict() for t in self.world.active_tiles.values()]
            state_data = {
                "seed": self.seed,
                "daily_mode": self.daily_mode,
                "current_mode": self.current_mode,
                "turn_number": self.turn_number,
                "score": self.score,
                "player": self.player.to_dict(),
                "enemies": [e.to_dict() for e in self.enemies],
                "weather": self.weather_mgr.current_weather.to_dict(),
                "messages": self.messages[-5:],
                "active_tiles": active_list,
            }
            save_run_state(state_data, filepath=self.account_mgr.get_profile_run_save_path())
        self.set_state(STATE_MENU)

    def capture_screenshot(self) -> None:
        """Capture high-resolution PNG screenshot."""
        os.makedirs("screenshots", exist_ok=True)
        filename = f"screenshots/hexentropy_{int(time.time())}.png"
        try:
            pygame.image.save(self.screen, filename)
            self.messages.append(f"SCREENSHOT SAVED: {os.path.basename(filename)}")
            self.renderer.add_floating_text("SCREENSHOT CAPTURED", self.camera.x, self.camera.y - 40, (0, 255, 200))
            self.audio.play_sfx("resource")
        except Exception as e:
            self.messages.append(f"Screenshot failed: {e}")

    def save_current_replay(self) -> None:
        """Export completed run move log to a replay file."""
        if not self.recorder or not self.player:
            return
        os.makedirs("replays", exist_ok=True)
        rep = self.recorder.export_replay(
            final_depth=self.player.max_depth,
            score=self.score,
            date_str=get_daily_date_string(),
        )
        fname = f"replays/run_{self.seed}_{int(time.time())}.hexr"
        rep.save(fname)
        self.messages.append(f"REPLAY EXPORTED: {os.path.basename(fname)}")
        self.renderer.add_floating_text("REPLAY SAVED", self.camera.x, self.camera.y - 40, (0, 255, 255))
        self.audio.play_sfx("resource")

    def launch_latest_replay(self) -> None:
        """Load the most recent replay on disk and run alongside ghost player."""
        rep_dir = "replays"
        if os.path.isdir(rep_dir):
            files = [
                os.path.join(rep_dir, f)
                for f in os.listdir(rep_dir)
                if f.endswith(".hexr") or f.endswith(".json")
            ]
            if files:
                files.sort(key=os.path.getmtime, reverse=True)
                self.load_and_start_replay(files[0])
                return
        self.start_new_run()
        self.messages.append("No saved replay found in replays/. Started fresh run.")

    def toggle_gif_recording(self) -> None:
        """Toggle frame capture to generate an animated GIF."""
        if not self.gif_recording:
            self.gif_recording = True
            self.gif_frames = []
            self.messages.append("RECORDING GIF: Capturing 40 frames...")
            self.renderer.add_floating_text("REC GIF...", self.camera.x, self.camera.y - 40, (255, 50, 100))
        else:
            self.gif_recording = False
            self._finalize_gif()

    def _finalize_gif(self) -> None:
        if not self.gif_frames:
            return
        os.makedirs("screenshots", exist_ok=True)
        out_path = f"screenshots/hexentropy_{int(time.time())}.gif"
        try:
            from PIL import Image
            pil_frames = [
                Image.frombytes("RGB", frame.get_size(), pygame.image.tostring(frame, "RGB"))
                for frame in self.gif_frames
            ]
            pil_frames[0].save(
                out_path,
                save_all=True,
                append_images=pil_frames[1:],
                duration=60,
                loop=0,
            )
            self.messages.append(f"ANIMATED GIF SAVED: {os.path.basename(out_path)}")
            self.renderer.add_floating_text("GIF SAVED!", self.camera.x, self.camera.y - 40, (0, 255, 180))
            self.audio.play_sfx("resource")
        except Exception as e:
            self.messages.append(f"GIF encoding error: {e}")
        finally:
            self.gif_frames = []
            self.gif_recording = False

    # =========================================================================
    # CORE TURN CYCLE
    # =========================================================================

    def execute_player_move(self, dq: int, dr: int) -> None:
        """
        Execute player move step:
          1. Check movement validity (walls, phase shift).
          2. Apply non-negotiable movement entropy rule (+2 target, +1 ring 1, -1 ring 2).
          3. Advance world cellular automaton simulation tick.
          4. Execute enemy AI actions.
          5. Update difficulty, weather, and check end conditions.
        """
        if not self.player or not self.world:
            return

        target_q = self.player.q + dq
        target_r = self.player.r + dr
        target_tile = self.world.get_tile(target_q, target_r)

        # Check wall collision
        if target_tile.is_wall:
            if self.player.phase_active:
                # Phase shift consumed: dissolve wall into open space with high entropy
                target_tile.state = STATE_OPEN
                target_tile.entropy = 7.0
                self.world.set_tile(target_tile)
                self.player.phase_active = False
                self.messages.append("Phase Shift dissolved wall barrier!")
                self.audio.play_sfx("dissolve")
            else:
                self.messages.append("Passage blocked: Hex is solid WALL.")
                self.audio.play_sfx("crack")
                return

        # 1. Update player position & record previous step for Rewind
        self.player.last_position = (self.player.q, self.player.r)
        self.player.q = target_q
        self.player.r = target_r
        self.player.update_depth()

        # Record replay move
        if self.recorder:
            self.recorder.record_move_vector(dq, dr)

        # Step ghost replay if active
        if self.ghost:
            self.ghost.step()

        # Check Resource Pickup
        if target_tile.resource != "none":
            self._collect_resource(target_tile)

        # 2. Apply movement perturbation formula (+2 target, +1 ring 1, -1 ring 2)
        deltas, perturb_events = self.entropy_sim.apply_movement_perturbation(
            self.world, target_q, target_r
        )
        self.player.last_movement_deltas = deltas
        self.player.total_entropy_generated += sum(max(0.0, d) for d in deltas.values())
        self.audio.play_sfx("move")

        # 3. Advance Cellular Automaton Simulation Tick
        self._advance_simulation_tick()

        # Tutorial Step 1 Milestone
        if self.current_mode == MODE_TUTORIAL and self.tutorial_step == 1:
            self.tutorial_moves_taken += 1
            if self.tutorial_moves_taken >= 3:
                self.tutorial_step = 2
                eq, er = self.player.q + 1, self.player.r
                etile = self.world.get_tile(eq, er)
                etile.resource = RESOURCE_ENERGY
                etile.state = STATE_OPEN
                self.world.set_tile(etile)
                self.messages.append("MILESTONE: Step 1 complete! Energy Shard generated ahead.")
                self.renderer.add_floating_text("STEP 1 COMPLETE!", self.camera.x, self.camera.y - 40, (0, 255, 180))

    def execute_player_wait(self) -> None:
        """Skip movement; advance simulation and enemy actions in place."""
        if not self.player or not self.world:
            return

        self.player.last_position = (self.player.q, self.player.r)
        self.player.last_movement_deltas = {}
        if self.recorder:
            self.recorder.record_wait()
        if self.ghost:
            self.ghost.step()

        self.messages.append("Turn held. Energy stabilized.")
        self._advance_simulation_tick()

    def execute_player_ability(self, ability_id: str, target_q: Optional[int] = None, target_r: Optional[int] = None) -> None:
        """Execute player mutation ability."""
        if not self.player or not self.world:
            return

        success, msg, event_data = execute_ability(
            ability_id, self.player, self.world, target_q, target_r
        )
        self.messages.append(msg)

        if success:
            self.total_abilities_used += 1
            self.audio.play_sfx("ability")
            self.renderer.add_floating_text(
                ABILITIES[ability_id].name.upper(),
                self.camera.x,
                self.camera.y - 30,
                (0, 240, 255),
            )
            if self.recorder:
                slot_idx = list(ABILITIES.keys()).index(ability_id) + 1
                self.recorder.record_ability(slot_idx)

            # Advance world tick after ability use
            self._advance_simulation_tick()

            # Tutorial Step 4 Milestone
            if self.current_mode == MODE_TUTORIAL and self.tutorial_step == 4:
                if ability_id == "entropy_pulse":
                    self.tutorial_pulse_used = True
                elif ability_id == "rewind":
                    self.tutorial_rewind_used = True

                if self.tutorial_pulse_used and self.tutorial_rewind_used:
                    self.tutorial_step = 5
                    self.tutorial_completed = True
                    self.messages.append("BOOTCAMP GRADUATION! You have mastered Hex Entropy fundamentals.")
                    self.renderer.add_floating_text("TUTORIAL COMPLETE!", self.camera.x, self.camera.y - 40, (255, 215, 0))
                    self.audio.play_sfx("resource")
        else:
            self.audio.play_sfx("crack")

    def _collect_resource(self, tile: Tile) -> None:
        """Handle player collecting a procedural resource node."""
        res = tile.resource
        tile.resource = "none"
        self.world.set_tile(tile)
        self.player.resources_collected += 1

        if res == RESOURCE_ENERGY:
            gain = 25
            self.player.add_energy(gain)
            self.messages.append(f"ENERGY SHARD SECURED (+{gain} EN).")
        elif res == RESOURCE_STABILIZER:
            # Calms immediate hexes
            for nq, nr in get_neighbors(tile.q, tile.r):
                ntile = self.world.get_tile(nq, nr)
                ntile.entropy = max(0.0, ntile.entropy - 3.0)
                self.world.set_tile(ntile)
            self.messages.append("STABILIZER CELL ACTIVATED (Neighborhood calmed).")
        elif res == RESOURCE_CATALYST:
            self.player.add_energy(40)
            self.player.heal(1)
            self.messages.append("VOID CATALYST HARVESTED! (+40 EN, +1 HP).")

        self.audio.play_sfx("resource")
        px, py = hex_to_pixel(tile.q, tile.r, self.config.hex_size)
        self.renderer.particles.spawn_burst(px, py, (0, 255, 220), count=20)

        # Tutorial Step 2 Milestone
        if self.current_mode == MODE_TUTORIAL and self.tutorial_step == 2:
            self.tutorial_step = 3
            cq, cr = self.player.q + 1, self.player.r
            ctile = self.world.get_tile(cq, cr)
            ctile.entropy = 7.0
            self.world.set_tile(ctile)
            self.messages.append("MILESTONE: Step 2 complete! Unstable cluster primed for collapse.")
            self.renderer.add_floating_text("STEP 2 COMPLETE!", self.camera.x, self.camera.y - 40, (0, 255, 180))

    def _advance_simulation_tick(self) -> None:
        """Run the world CA tick, enemy AI, weather updates, and depth mechanics."""
        self.turn_number += 1
        self.player.turns_survived += 1
        self.player.tick_cooldowns()

        # Passive energy regeneration
        self.player.add_energy(2)

        # Weather Tick
        difficulty = get_difficulty_for_depth(self.player.depth)
        new_weather = self.weather_mgr.tick(self.player.depth, difficulty.weather_chance)
        if new_weather:
            self.messages.append(f"WEATHER ALERT: {new_weather.display_name.upper()} initiated!")
            self.audio.play_sfx("crack")

        # Cellular Automaton Tick
        sim_events = self.entropy_sim.tick(
            self.world,
            center_q=self.player.q,
            center_r=self.player.r,
            turn_number=self.turn_number,
            weather_modifier=self.weather_mgr.current_weather,
        )

        # Process simulation events
        for ev in sim_events:
            if ev.event_type == "collapse":
                self.total_walls_collapsed += 1
                self.camera.add_trauma(0.35)
                self.audio.play_sfx("collapse")
                cpx, cpy = hex_to_pixel(ev.q, ev.r, self.config.hex_size)
                self.renderer.particles.spawn_burst(cpx, cpy, (255, 40, 90), count=24)
                # If wall collapses on player hex, player takes damage!
                if ev.q == self.player.q and ev.r == self.player.r:
                    still_alive = self.player.take_damage(1)
                    self.messages.append("CRITICAL: Terrain collapsed under your position! (-1 HP)")
                    self.audio.play_sfx("hurt")
                    if not still_alive:
                        self._trigger_game_over()
                        return
            elif ev.event_type == "dissolve":
                self.audio.play_sfx("dissolve")
                dpx, dpy = hex_to_pixel(ev.q, ev.r, self.config.hex_size)
                self.renderer.particles.spawn_burst(dpx, dpy, (100, 240, 255), count=16)

        # Tutorial Step 3 Milestone: Check for any wall collapse
        if self.current_mode == MODE_TUTORIAL and self.tutorial_step == 3:
            if any(ev.event_type == "collapse" for ev in sim_events):
                self.tutorial_step = 4
                self.player.energy = 90
                self.messages.append("MILESTONE: Terrain collapsed! Ability energy reserves charged to 90 EN.")
                self.renderer.add_floating_text("STEP 3 COMPLETE!", self.camera.x, self.camera.y - 40, (0, 255, 180))

        # Spawn Enemies according to difficulty tier
        if difficulty.enemy_spawn_rate > 0 and len(self.enemies) < 6:
            if random.random() < difficulty.enemy_spawn_rate:
                self._spawn_procedural_enemy()

        # Advance Enemy AI
        self._execute_enemies_turn()

        # Time Anomalies: at depth 36+, periodic fast CA jitter
        if difficulty.time_anomaly and (self.turn_number % 7 == 0):
            self.messages.append("TEMPORAL JITTER: Time anomaly caused dual cellular update!")
            self.entropy_sim.tick(
                self.world,
                self.player.q,
                self.player.r,
                self.turn_number,
                weather_modifier=self.weather_mgr.current_weather,
            )

        # Update Score
        self.score = calculate_score(
            self.player.max_depth,
            self.player.turns_survived,
            self.player.resources_collected,
            self.player.total_entropy_generated,
        )

        # Check Mutation Selection milestone (every 10 depths)
        if self.player.depth > 0 and (self.player.depth % 10 == 0) and (self.player.depth > getattr(self, "_last_mutation_depth", 0)):
            self._last_mutation_depth = self.player.depth
            self._show_mutation_selection()

        # Check death
        if self.player.health <= 0:
            self._trigger_game_over()

    def _spawn_procedural_enemy(self) -> None:
        """Spawn an enemy in the ring around the player."""
        types = ["chaos_wraith", "guardian_drone", "entropy_spider"]
        chosen_type = random.choice(types)
        # Pick random open tile at distance 5-8
        for _ in range(12):
            dq = random.randint(-7, 7)
            dr = random.randint(-7, 7)
            eq = self.player.q + dq
            er = self.player.r + dr
            dist = hex_distance((self.player.q, self.player.r), (eq, er))
            if 4 <= dist <= 8:
                tile = self.world.get_tile(eq, er)
                if tile.is_open and not any(e.q == eq and e.r == er for e in self.enemies):
                    enemy = Enemy(
                        id=f"e_{self.turn_number}_{len(self.enemies)}",
                        enemy_type=chosen_type,
                        q=eq,
                        r=er,
                        spawn_turn=self.turn_number,
                    )
                    self.enemies.append(enemy)
                    break

    def _execute_enemies_turn(self) -> None:
        """Execute AI heuristics for each active enemy."""
        surviving = []
        for enemy in self.enemies:
            # Despawn if too far away
            if hex_distance((self.player.q, self.player.r), (enemy.q, enemy.r)) > 24:
                continue

            result = execute_enemy_turn(enemy, self.world, self.player, self.enemies)

            if result.attacked_player:
                if self.current_mode != MODE_ZEN:
                    alive = self.player.take_damage(enemy.damage)
                    self.messages.append(f"{enemy.enemy_type.replace('_', ' ').title()} intercepted you! (-{enemy.damage} HP)")
                    self.audio.play_sfx("hurt")
                    self.camera.add_trauma(0.5)
                    if not alive:
                        self._trigger_game_over()
                        return
                else:
                    self.messages.append(f"{enemy.enemy_type.replace('_', ' ').title()} drifted past peacefully (Zen Mode).")
            else:
                enemy.previous_q = enemy.q
                enemy.previous_r = enemy.r
                enemy.q = result.next_q
                enemy.r = result.next_r

            # Handle side-effects (e.g. Entropy Spider laying wall web)
            if result.side_effects:
                if "entomb_tile" in result.side_effects:
                    tq, tr = result.side_effects["entomb_tile"]
                    tile = self.world.get_tile(tq, tr)
                    tile.entropy = min(9.0, tile.entropy + result.side_effects.get("entropy_boost", 3.0))
                    self.world.set_tile(tile)

            surviving.append(enemy)

        self.enemies = surviving

    def _show_mutation_selection(self) -> None:
        """Display ability upgrade/mutation modal."""
        self.state = STATE_MUTATION_SELECT
        cx = self.width // 2
        cy = self.height // 2
        self.mutation_buttons = [
            UIButton(pygame.Rect(cx - 150, cy - 40, 300, 40), "OVERCHARGE ENERGY (+50 EN)", lambda: self._apply_mutation("energy")),
            UIButton(pygame.Rect(cx - 150, cy + 15, 300, 40), "REPAIR INTEGRITY (+2 HP)", lambda: self._apply_mutation("heal")),
            UIButton(pygame.Rect(cx - 150, cy + 70, 300, 40), "CALM HARMONICS (Clear Local Chaos)", lambda: self._apply_mutation("calm")),
        ]

    def _apply_mutation(self, mut_type: str) -> None:
        if mut_type == "energy":
            self.player.add_energy(50)
            self.messages.append("MUTATION APPLIED: +50 Energy stored.")
        elif mut_type == "heal":
            self.player.heal(2)
            self.messages.append("MUTATION APPLIED: Integrity restored.")
        elif mut_type == "calm":
            for nq, nr in get_neighbors(self.player.q, self.player.r):
                t = self.world.get_tile(nq, nr)
                t.entropy = 1.0
                if t.state == STATE_WALL:
                    t.state = STATE_OPEN
                self.world.set_tile(t)
            self.messages.append("MUTATION APPLIED: Local field stabilized.")
        self.state = STATE_PLAYING

    def _trigger_game_over(self) -> None:
        """Handle game over transition and record statistics."""
        self.state = STATE_GAMEOVER
        delete_run_save(self.account_mgr.get_profile_run_save_path())
        self.audio.play_sfx("collapse")
        self.messages.append("SYSTEM FAILURE: Entity dissolved by entropy.")

        # Update persistent stats for active profile
        record_run_stats(
            depth=self.player.max_depth,
            turns=self.player.turns_survived,
            resources=self.player.resources_collected,
            entropy_gen=self.player.total_entropy_generated,
            abilities_used=self.total_abilities_used,
            walls_collapsed=self.total_walls_collapsed,
            is_daily=self.daily_mode,
            filepath=self.account_mgr.get_profile_stats_path(),
        )

        # Submit daily leaderboard score if in daily mode
        if self.daily_mode:
            entry = LeaderboardEntry(
                date=get_daily_date_string(),
                player_name=self.account_mgr.get_username(),
                score=self.score,
                depth=self.player.max_depth,
                turns=self.player.turns_survived,
                entropy_used=self.player.total_entropy_generated,
            )
            self.leaderboard.submit_score(entry)
            self.messages.append("Daily challenge score submitted to Leaderboard!")

    # =========================================================================
    # EVENT HANDLING & INPUT
    # =========================================================================

    def handle_events(self) -> None:
        """Dispatch Pygame events based on active game state."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
                return

            if self.widget_ctrl and self.widget_ctrl.handle_event(event):
                continue

            # Global Hotkeys (Screenshot F12)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F12:
                    self.capture_screenshot()
                    continue
                elif event.key == pygame.K_F11:
                    self.toggle_gif_recording()
                    continue

            # Account Modal intercepts input if active
            if self.account_modal and self.account_modal.is_open:
                if self.account_modal.handle_event(event):
                    continue

            # State-specific event dispatch
            if self.state == STATE_PLAYING:
                self._handle_playing_events(event)
            elif self.state == STATE_GUIDEBOOK:
                res = self.guidebook_viewer.handle_event(event)
                if res == "close":
                    self.set_state(self.previous_menu_state)
            elif self.state == STATE_KEYBINDINGS:
                self.keybinds_menu.handle_event(event, self.width, self.height)
            elif self.state == STATE_MENU:
                if self.account_btn.handle_event(event):
                    continue
                for card in self.mode_cards:
                    card.handle_event(event)
                for btn in self.menu_buttons:
                    btn.handle_event(event)

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_1:
                        self.start_new_run(mode=MODE_TUTORIAL)
                    elif event.key == pygame.K_2:
                        self.start_new_run(mode=MODE_ENDLESS)
                    elif event.key == pygame.K_3:
                        self.start_new_run(mode=MODE_DAILY)
                    elif event.key == pygame.K_4:
                        self.start_new_run(mode=MODE_CHAOS)
                    elif event.key == pygame.K_5:
                        self.start_new_run(mode=MODE_ZEN)
                    elif event.key == pygame.K_6:
                        self.launch_latest_replay()
                    elif event.key == pygame.K_g:
                        self.open_guidebook()
                    elif event.key == pygame.K_c:
                        self.resume_saved_run()
            elif self.state == STATE_PAUSED:
                for btn in self.pause_buttons:
                    btn.handle_event(event)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.set_state(STATE_PLAYING)
                    elif event.key == pygame.K_g:
                        self.open_guidebook()
            elif self.state == STATE_GAMEOVER:
                for btn in self.gameover_buttons:
                    btn.handle_event(event)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        self.start_new_run(mode=self.current_mode)
                    elif event.key == pygame.K_r:
                        self.save_current_replay()
            elif self.state == STATE_SETTINGS:
                for btn in self.settings_buttons:
                    btn.handle_event(event)
            elif self.state == STATE_STATS or self.state == STATE_LEADERBOARD:
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    self.set_state(STATE_MENU)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.set_state(STATE_MENU)
            elif self.state == STATE_MUTATION_SELECT:
                for btn in self.mutation_buttons:
                    btn.handle_event(event)

    def _handle_playing_events(self, event: pygame.event.Event) -> None:
        """Handle gameplay movement, mouse targeting, and ability hotkeys."""
        if event.type == pygame.KEYDOWN:
            k = event.key
            # Pause or Tutorial Exit
            if k == pygame.K_ESCAPE:
                if self.current_mode == MODE_TUTORIAL and self.tutorial_step == 5:
                    self.set_state(STATE_MENU)
                else:
                    self.set_state(STATE_PAUSED)
                return

            if self.current_mode == MODE_TUTORIAL and self.tutorial_step == 5 and k == pygame.K_SPACE:
                self.set_state(STATE_MENU)
                return

            # 1. Native Arrow Keys Support (including diagonal chords)
            keys = pygame.key.get_pressed()
            if k in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
                if (keys[pygame.K_UP] and keys[pygame.K_LEFT]) or (k == pygame.K_UP and keys[pygame.K_LEFT]) or (k == pygame.K_LEFT and keys[pygame.K_UP]):
                    self.execute_player_move(0, -1)  # NW
                    return
                elif (keys[pygame.K_UP] and keys[pygame.K_RIGHT]) or (k == pygame.K_UP and keys[pygame.K_RIGHT]) or (k == pygame.K_RIGHT and keys[pygame.K_UP]):
                    self.execute_player_move(1, -1)  # NE
                    return
                elif (keys[pygame.K_DOWN] and keys[pygame.K_LEFT]) or (k == pygame.K_DOWN and keys[pygame.K_LEFT]) or (k == pygame.K_LEFT and keys[pygame.K_DOWN]):
                    self.execute_player_move(-1, 1)  # SW
                    return
                elif (keys[pygame.K_DOWN] and keys[pygame.K_RIGHT]) or (k == pygame.K_DOWN and keys[pygame.K_RIGHT]) or (k == pygame.K_RIGHT and keys[pygame.K_DOWN]):
                    self.execute_player_move(0, 1)   # SE
                    return
                elif k == pygame.K_LEFT:
                    self.execute_player_move(-1, 0)  # W
                    return
                elif k == pygame.K_RIGHT:
                    self.execute_player_move(1, 0)   # E
                    return
                elif k == pygame.K_UP:
                    self.execute_player_move(1, -1)  # Default UP -> NE
                    return
                elif k == pygame.K_DOWN:
                    self.execute_player_move(-1, 1)  # Default DOWN -> SW
                    return

            # 2. Dynamic Config Keybindings & WASD / Numpad Fallbacks
            k_name = pygame.key.name(k).lower()
            if k_name == self.config.get_key_name("move_e") or k in (pygame.K_d, pygame.K_KP6):
                self.execute_player_move(1, 0)
            elif k_name == self.config.get_key_name("move_ne") or k in (pygame.K_e, pygame.K_KP9):
                self.execute_player_move(1, -1)
            elif k_name == self.config.get_key_name("move_nw") or k in (pygame.K_w, pygame.K_KP7):
                self.execute_player_move(0, -1)
            elif k_name == self.config.get_key_name("move_w") or k in (pygame.K_a, pygame.K_KP4):
                self.execute_player_move(-1, 0)
            elif k_name == self.config.get_key_name("move_sw") or k in (pygame.K_z, pygame.K_KP1):
                self.execute_player_move(-1, 1)
            elif k_name == self.config.get_key_name("move_se") or k in (pygame.K_x, pygame.K_c, pygame.K_KP3):
                self.execute_player_move(0, 1)
            elif k_name == self.config.get_key_name("wait") or k in (pygame.K_s, pygame.K_SPACE, pygame.K_KP5):
                self.execute_player_wait()

            # 3. Dynamic Ability Hotkeys
            elif k_name == self.config.get_key_name("ability_1") or k == pygame.K_1:
                self.execute_player_ability("entropy_pulse")
            elif k_name == self.config.get_key_name("ability_2") or k == pygame.K_2:
                self.execute_player_ability("rewind")
            elif k_name == self.config.get_key_name("ability_3") or k == pygame.K_3:
                self.execute_player_ability("anchor", self.player.q, self.player.r)
            elif k_name == self.config.get_key_name("ability_4") or k == pygame.K_4:
                t = (self.enemies[0].q, self.enemies[0].r) if self.enemies else (self.player.q + 1, self.player.r)
                self.execute_player_ability("collapse", t[0], t[1])
            elif k_name == self.config.get_key_name("ability_5") or k == pygame.K_5:
                self.execute_player_ability("phase_shift")
            elif k_name == self.config.get_key_name("ability_6") or k == pygame.K_6:
                neighbors = get_neighbors(self.player.q, self.player.r)
                best_n = max(neighbors, key=lambda n: self.world.get_tile(n[0], n[1]).entropy)
                self.execute_player_ability("entropy_siphon", best_n[0], best_n[1])

        # Mouse click to move to adjacent hex or use ability
        elif event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            # Convert screen mouse pos to hex coordinate
            hex_size = self.config.hex_size
            world_x = mx + self.camera.x - (self.width / 2.0)
            world_y = my + self.camera.y - (self.height / 2.0)
            hq, hr = pixel_to_hex(world_x, world_y, hex_size)
            self.hovered_hex = (hq, hr)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.hovered_hex:
                hq, hr = self.hovered_hex
                dist = hex_distance((self.player.q, self.player.r), (hq, hr))
                if dist == 1:
                    # Move to adjacent clicked hex
                    dq = hq - self.player.q
                    dr = hr - self.player.r
                    self.execute_player_move(dq, dr)
                elif dist == 0:
                    self.execute_player_wait()

    # =========================================================================
    # MAIN LOOP & RENDERING
    # =========================================================================

    def update(self) -> None:
        """Advance smooth camera lerp, particle physics, and animations."""
        dt = 1.0
        if self.player and self.world:
            # Smooth camera tracking player
            pw_x, pw_y = hex_to_pixel(self.player.q, self.player.r, self.config.hex_size)
            self.camera.target_x = pw_x
            self.camera.target_y = pw_y

        self.camera.update(dt, self.config.screen_shake_enabled)
        self.renderer.update(dt)

        # Weather particle ambient drops
        if self.weather_mgr and self.weather_mgr.current_weather.entropy_rain:
            if random.random() < 0.3:
                self.renderer.particles.spawn_rain_drop(self.width, self.height)

    def draw(self) -> None:
        """Render frame according to current state machine."""
        if self.state in (STATE_PLAYING, STATE_PAUSED, STATE_GAMEOVER, STATE_MUTATION_SELECT):
            if self.world and self.player:
                # Render world simulation
                current_tile = self.world.get_tile(self.player.q, self.player.r)
                self.renderer.render_world(
                    surface=self.screen,
                    world_tiles=self.world.active_tiles,
                    camera=self.camera,
                    player=self.player,
                    enemies=self.enemies,
                    ghost_trail=self.ghost.trail if self.ghost else None,
                    hovered_hex=self.hovered_hex,
                )

                # Render HUD
                self.ui.draw_hud(
                    surface=self.screen,
                    player=self.player,
                    current_biome_name=current_tile.biome,
                    weather=self.weather_mgr.current_weather if self.weather_mgr else create_clear_weather(),
                    score=self.score,
                    turn=self.turn_number,
                    messages=self.messages,
                    widget_mode=self.widget_mode,
                )

                # Render Tutorial Mission Guidance Banner if active
                if self.current_mode == MODE_TUTORIAL:
                    t_titles = {
                        1: "STEP 1: MOVEMENT & PERTURBATION",
                        2: "STEP 2: HARVESTING ENERGY",
                        3: "STEP 3: 9.0 TERRAIN COLLAPSE",
                        4: "STEP 4: TACTICAL PULSE & REWIND",
                        5: "STEP 5: BOOTCAMP GRADUATION",
                    }
                    t_insts = {
                        1: "Use Arrow Keys, WASD, or Left-Click to move. Observe the +2/+1/-1 entropy ripples.",
                        2: "Step onto the glowing cyan Energy Shard ahead to charge your tactical battery.",
                        3: "Step onto or next to the unstable tile to push entropy >= 9.0 and create a solid WALL.",
                        4: "Press [1] to emit an ENTROPY PULSE, then take a step and press [2] for TEMPORAL REWIND.",
                        5: "You understand the living field! Press SPACEBAR or ESC to return to command.",
                    }
                    t_goals = {
                        1: f"Take {max(0, 3 - self.tutorial_moves_taken)} more steps",
                        2: "Collect the Energy Crystal ahead",
                        3: "Trigger a wall collapse",
                        4: f"Discharge Pulse [1]: {'DONE' if self.tutorial_pulse_used else 'NEEDED'} | Rewind [2]: {'DONE' if self.tutorial_rewind_used else 'NEEDED'}",
                        5: "Graduation Complete! [SPACEBAR] for Menu",
                    }
                    self.ui.draw_tutorial_banner(
                        surface=self.screen,
                        step_index=self.tutorial_step,
                        total_steps=5,
                        title=t_titles.get(self.tutorial_step, "TUTORIAL"),
                        instruction=t_insts.get(self.tutorial_step, ""),
                        goal_text=t_goals.get(self.tutorial_step, ""),
                        completed=self.tutorial_completed,
                    )

            # State Overlays
            if self.state == STATE_PAUSED:
                self.ui.render_menu(
                    self.screen,
                    "TRANSMISSION PAUSED",
                    "Awaiting operative directive",
                    self.pause_buttons,
                )
            elif self.state == STATE_GAMEOVER:
                self.ui.render_menu(
                    self.screen,
                    "TERMINAL ENTROPY",
                    f"Depth Reached: {self.player.max_depth}  |  Final Score: {self.score}",
                    self.gameover_buttons,
                )
            elif self.state == STATE_MUTATION_SELECT:
                self.ui.render_menu(
                    self.screen,
                    "EVOLUTION ANOMALY",
                    "Select sub-harmonic mutation upgrade",
                    self.mutation_buttons,
                )

        elif self.state == STATE_MENU:
            for card in self.mode_cards:
                card.update(1.0)
            self.ui.render_cinematic_main_menu(
                surface=self.screen,
                renderer=self.renderer,
                account_mgr=self.account_mgr,
                mode_cards=self.mode_cards,
                bottom_buttons=self.menu_buttons,
                account_btn=self.account_btn,
                anim_phase=self.renderer.anim_phase,
            )
            if self.account_modal.is_open:
                self.account_modal.draw(self.screen, self.ui.font, self.ui.font_title, self.ui.font_small)

        elif self.state == STATE_SETTINGS:
            self.ui.render_menu(self.screen, "SYSTEM CONFIGURATION", "Display & Accessibility", self.settings_buttons)

        elif self.state == STATE_KEYBINDINGS:
            self.keybinds_menu.draw(self.screen, self.ui.font, self.ui.font_title, self.ui.font_small)

        elif self.state == STATE_GUIDEBOOK:
            self.guidebook_viewer.draw(
                self.screen,
                self.ui.font,
                self.ui.font_title,
                self.ui.font_small,
                self.ui.font_large,
            )

        elif self.state == STATE_STATS:
            stats = load_stats(self.account_mgr.get_profile_stats_path())
            back_btn = UIButton(pygame.Rect(self.width // 2 - 100, self.height - 70, 200, 36), "BACK [ESC]", lambda: self.set_state(STATE_MENU))
            self.ui.render_stats(self.screen, stats, self.account_mgr.get_username(), back_btn)

        elif self.state == STATE_LEADERBOARD:
            date_str = get_daily_date_string()
            entries = self.leaderboard.get_top_scores(date_str, limit=10)
            back_btn = UIButton(pygame.Rect(self.width // 2 - 100, self.height - 70, 200, 36), "BACK [ESC]", lambda: self.set_state(STATE_MENU))
            self.ui.render_leaderboard(self.screen, date_str, entries, back_btn)

        # Capture frames if recording animated GIF
        if self.gif_recording:
            # Draw pulsing REC indicator in upper right
            rec_alpha = int((math.sin(time.time() * 8.0) + 1.0) * 127)
            rec_col = (255, 30, 80)
            pygame.draw.circle(self.screen, rec_col, (self.width - 30, 24), 6)
            if self.ui.font_small:
                txt_rec = self.ui.font_small.render(f"REC GIF ({len(self.gif_frames)}/40)", True, rec_col)
                self.screen.blit(txt_rec, (self.width - 160, 16))

            # Store scaled copy to prevent excessive memory usage
            frame_copy = pygame.transform.smoothscale(self.screen, (self.width // 2, self.height // 2))
            self.gif_frames.append(frame_copy)
            if len(self.gif_frames) >= 40:
                self._finalize_gif()

        pygame.display.flip()

    def run(self) -> None:
        """Main game loop executing at target frame rate."""
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(self.config.target_fps)

    def quit(self) -> None:
        self.running = False
        self.audio.stop_music()
        pygame.quit()
