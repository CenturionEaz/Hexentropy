"""
hexentropy.guidebook
~~~~~~~~~~~~~~~~~~~~
Interactive in-game holographic Guidebook and Codex.
Provides detailed explanations of all mechanics, simulation math,
biomes, enemies, abilities, controls, and weather systems.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple, Optional
import pygame

from hexentropy.ui import UIButton


@dataclass
class GuidebookChapter:
    title: str
    subtitle: str
    paragraphs: List[str]
    callouts: List[Tuple[str, str]]  # (Heading, Text)
    accent_color: Tuple[int, int, int]


CHAPTERS: List[GuidebookChapter] = [
    GuidebookChapter(
        title="1. THE ENTROPY SIMULATION",
        subtitle="The Living Cellular Automaton Engine",
        paragraphs=[
            "Hex Entropy is not a static maze. The terrain is an active cellular automaton field that lives and breathes with every decision you make.",
            "Every hex tile holds an entropy value between 0.0 (absolute calm) and 9.0 (critical disorder). The state of the terrain is directly governed by its entropy value:",
            "When entropy reaches 9.0, the tile undergoes a catastrophic phase transition and solidifies into an impassable solid WALL. When entropy drops to 1.0 or below, existing walls dissolve back into walkable open terrain.",
        ],
        callouts=[
            ("MOVEMENT PERTURBATION", "Moved-to tile: +2.0  |  Ring 1 (6 neighbors): +1.0  |  Ring 2 (12 neighbors): -1.0"),
            ("WALL COLLAPSE", "Entropy >= 9.0 forces solid wall creation. If a tile collapses under you, you take 1 damage!"),
            ("WALL DISSOLUTION", "Entropy <= 1.0 dissolves solid walls back into open ground, clearing escape routes."),
        ],
        accent_color=(0, 240, 255),
    ),
    GuidebookChapter(
        title="2. CONTROLS & NAVIGATION",
        subtitle="Pointy-Topped Hex Grid Movement",
        paragraphs=[
            "The world uses pointy-topped hexagonal coordinates with 6 cardinal movement vectors. You can navigate using Letter Keys, Arrow Keys, the Numeric Keypad, or Mouse Clicks.",
            "Arrow Keys natively map to the hexagonal grid: Left and Right move directly West and East. Up moves North-East, and Down moves South-West. Combining Up/Down with Left/Right triggers diagonal moves!",
            "You can also click any adjacent hex tile with the Left Mouse Button to step onto it.",
        ],
        callouts=[
            ("LETTER KEYS", "E: North-East  |  W: North-West  |  D: East  |  A: West  |  X/C: South-East  |  Z: South-West"),
            ("ARROW KEYS", "RIGHT: East  |  LEFT: West  |  UP: North-East  |  DOWN: South-West  |  UP+LEFT: North-West  |  DOWN+RIGHT: South-East"),
            ("WAIT TURN", "Press S or Spacebar to wait in place. Advances world tick and passive energy regen (+2 EN)."),
        ],
        accent_color=(0, 255, 180),
    ),
    GuidebookChapter(
        title="3. THE FOUR BIOMES",
        subtitle="Dynamic Environmental Physics",
        paragraphs=[
            "As you venture deeper into the matrix, you will cross distinct biome boundaries, each governed by unique cellular simulation parameters:",
            "Crystal Fields: The calm baseline zone. Sluggish entropy diffusion allows stable path-building.",
            "Ash Region: Volatile thermal crust. Wall collapses occur aggressively at a lower threshold of 8.0 entropy!",
            "Flux Ocean: Non-Euclidean topological anomaly. Neighbor adjacencies dynamically rotate every 8 turns, churning the landscape.",
            "Golden Hive: Dense bio-mechanical node sector with 2.5x energy resource node density.",
        ],
        callouts=[
            ("CRYSTAL FIELDS", "Spread: 0.10 | Decay: 0.04 | Collapse Threshold: 9.0 | Calm navigation"),
            ("ASH REGION", "Spread: 0.18 | Decay: 0.02 | Collapse Threshold: 8.0 | Extreme wall volatility"),
            ("FLUX OCEAN", "Dynamic 60-degree neighbor shift every 8 turns | Evolving labyrinth"),
            ("GOLDEN HIVE", "Abundant Energy nodes | High-value tactical harvesting sector"),
        ],
        accent_color=(255, 200, 40),
    ),
    GuidebookChapter(
        title="4. ENTROPY-SEEKING AI",
        subtitle="Heuristic Entity Behavior",
        paragraphs=[
            "Hostile entities never chase you blindly. They are cybernetic automata drawn to gradients of order and chaos:",
            "Chaos Wraith: Senses and climbs entropy gradients. It moves toward neighboring hexes with the highest entropy, naturally tracking the wake of disturbance you leave behind.",
            "Guardian Drone: Seeks the calmest, lowest-entropy tiles. It peacefully patrols quiet sanctuaries, but attacks if you intrude into its calm territory.",
            "Entropy Spider: Lays wall traps. As it moves, it injects +3.0 entropy into departed tiles, attempting to entomb you in collapsing rock.",
        ],
        callouts=[
            ("CHAOS WRAITH", "Climbs highest entropy gradient. Turn cold by waiting to break its tracking!"),
            ("GUARDIAN DRONE", "Patrols calm areas (< 3.0 entropy). High health, defends sanctuaries."),
            ("ENTROPY SPIDER", "Leaves +3.0 entropy web trail on movement. Do not trail closely!"),
        ],
        accent_color=(255, 60, 90),
    ),
    GuidebookChapter(
        title="5. TACTICAL ABILITIES",
        subtitle="Energy Harvesting & Mutations",
        paragraphs=[
            "Collect Energy Crystals (+25 EN) and Void Catalysts (+40 EN, +1 HP) to power 6 tactical mutations on keys [1] through [6]:",
            "Entropy Pulse [1] (20 EN): Emits a shockwave resetting all hexes in radius 2 back to 5.0 entropy. Saves you from imminent collapse!",
            "Temporal Rewind [2] (35 EN): Reverses time by 1 turn, undoing your previous move and completely reversing the exact entropy changes made.",
            "Entropy Anchor [3] (30 EN): Renders targeted tile permanently immune to all entropy changes and wall collapses.",
            "Induced Collapse [4] (25 EN): Instantly overloads targeted hex to 9.0 entropy, forcing immediate solid wall formation to block pursuers.",
            "Phase Shift [5] (40 EN): Step directly through an existing solid wall, dissolving it into open passable ground.",
            "Entropy Siphon [6] (15 EN): Drains targeted hex to 0.0 entropy, absorbing the heat into +30 player energy.",
        ],
        callouts=[
            ("PULSE [1] & REWIND [2]", "Emergency defensive stabilization and temporal escape tools."),
            ("ANCHOR [3] & COLLAPSE [4]", "Permanent safe bridges and tactical wall barricades."),
            ("PHASE [5] & SIPHON [6]", "Pass through solid obstacles and convert ambient chaos into energy."),
        ],
        accent_color=(180, 80, 255),
    ),
    GuidebookChapter(
        title="6. WEATHER & ANOMALIES",
        subtitle="Deep Stratum Environmental Hazards",
        paragraphs=[
            "At deeper depths, the environment itself becomes unstable, triggering global weather alerts for 5-8 turns:",
            "Zero Frost: Completely freezes the simulation. Diffusion, decay, and wall collapses stop entirely.",
            "Entropy Rain: Showers of high-energy particles add +1 entropy to random tiles across the map.",
            "Resonance: Alternating tiles synchronize and mirror the entropy of opposing neighbors.",
            "Glitch Storm: Inverts cellular automaton physics: decay increases entropy while spread spikes violently.",
            "Time Anomalies (Depth 36+): Temporal jitters cause double cellular updates every 7 turns, requiring swift tactical execution.",
        ],
        callouts=[
            ("ZERO FROST", "Freeze effect: Safe window to navigate high-entropy zones without collapse."),
            ("ENTROPY RAIN", "Global warming: Walls will form across the map spontaneously."),
            ("GLITCH STORM", "Inverted physics: Calm areas suddenly spike; move carefully!"),
        ],
        accent_color=(0, 255, 220),
    ),
]


class UIGuidebookViewer:
    """Holographic paginated guidebook and codex viewer."""

    def __init__(self, rect: pygame.Rect):
        self.rect = rect
        self.current_page: int = 0
        self.total_pages: int = len(CHAPTERS)

        bx = rect.x + 24
        by = rect.bottom - 48
        self.btn_prev = UIButton(pygame.Rect(bx, by, 140, 36), "PREV PAGE", lambda: self.prev_page(), hotkey_str="A / LEFT")
        self.btn_next = UIButton(pygame.Rect(bx + 160, by, 140, 36), "NEXT PAGE", lambda: self.next_page(), hotkey_str="D / RIGHT")
        self.btn_close = UIButton(pygame.Rect(rect.right - 140, by, 116, 36), "CLOSE", lambda: None, hotkey_str="ESC", color=(255, 60, 90))

    def next_page(self) -> None:
        self.current_page = (self.current_page + 1) % self.total_pages

    def prev_page(self) -> None:
        self.current_page = (self.current_page - 1) % self.total_pages

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """Handle navigation clicks and hotkeys. Returns 'close' if closing."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_q):
                return "close"
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.next_page()
                return "page"
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self.prev_page()
                return "page"

        if self.btn_prev.handle_event(event):
            return "page"
        if self.btn_next.handle_event(event):
            return "page"
        if self.btn_close.handle_event(event):
            return "close"

        return None

    def draw(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        font_title: pygame.font.Font,
        font_small: pygame.font.Font,
        font_large: pygame.font.Font,
    ) -> None:
        # Dim backdrop
        w, h = surface.get_size()
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((4, 8, 14, 230))
        surface.blit(dim, (0, 0))

        # Main Codex Window
        r = self.rect
        pygame.draw.rect(surface, (10, 16, 26), r, border_radius=8)
        ch = CHAPTERS[self.current_page]
        pygame.draw.rect(surface, ch.accent_color, r, width=2, border_radius=8)

        # Header bar
        pygame.draw.rect(surface, (16, 26, 42), (r.x, r.y, r.width, 68), border_top_left_radius=8, border_top_right_radius=8)
        pygame.draw.line(surface, ch.accent_color, (r.x, r.y + 68), (r.right, r.y + 68), 1)

        # Title + Subtitle
        t_surf = font_large.render(ch.title, True, ch.accent_color)
        surface.blit(t_surf, (r.x + 24, r.y + 12))
        sub_surf = font_small.render(ch.subtitle, True, (180, 200, 220))
        surface.blit(sub_surf, (r.x + 24, r.y + 40))

        # Pagination counter (Top Right)
        page_str = f"CHAPTER {self.current_page + 1} OF {self.total_pages}"
        p_surf = font.render(page_str, True, (255, 255, 255))
        surface.blit(p_surf, (r.right - p_surf.get_width() - 24, r.y + 24))

        # Paragraphs
        y = r.y + 88
        for p in ch.paragraphs:
            # Word wrap paragraph to ~76 characters
            words = p.split(" ")
            curr_line = []
            for word in words:
                if len(" ".join(curr_line + [word])) > 78:
                    line_surf = font.render(" ".join(curr_line), True, (220, 235, 245))
                    surface.blit(line_surf, (r.x + 24, y))
                    y += 24
                    curr_line = []
                curr_line.append(word)
            if curr_line:
                line_surf = font.render(" ".join(curr_line), True, (220, 235, 245))
                surface.blit(line_surf, (r.x + 24, y))
                y += 24
            y += 8

        # Callout Boxes
        y += 10
        for head, text in ch.callouts:
            box_r = pygame.Rect(r.x + 24, y, r.width - 48, 48)
            pygame.draw.rect(surface, (18, 28, 44), box_r, border_radius=4)
            pygame.draw.rect(surface, ch.accent_color, box_r, width=1, border_radius=4)

            # Left accent tag
            pygame.draw.rect(surface, ch.accent_color, (box_r.x, box_r.y, 5, box_r.height), border_top_left_radius=4, border_bottom_left_radius=4)

            h_surf = font_small.render(head, True, ch.accent_color)
            surface.blit(h_surf, (box_r.x + 14, box_r.y + 6))
            txt_surf = font_small.render(text, True, (255, 255, 255))
            surface.blit(txt_surf, (box_r.x + 14, box_r.y + 26))

            y += 56

        # Navigation Buttons
        self.btn_prev.draw(surface, font)
        self.btn_next.draw(surface, font)
        self.btn_close.draw(surface, font)
