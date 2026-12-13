"""
hexentropy.render
~~~~~~~~~~~~~~~~~
Fully procedural Tron-like neon glow graphics engine.
Renders hex polygons, additive bloom layers, animated entropy pulses,
cracking telegraphs, particle systems, floating text, and screen shake.
Zero sprite/image asset files.
"""

from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import List, Tuple, Dict, Optional, Any
import pygame

from hexentropy.hexgrid import (
    hex_to_pixel,
    get_hex_corners,
    pixel_to_hex,
)
from hexentropy.world import Tile, STATE_OPEN, STATE_WALL, RESOURCE_ENERGY, RESOURCE_STABILIZER, RESOURCE_CATALYST
from hexentropy.entities import Player, Enemy
from hexentropy.config import GameConfig, BIOMES


# Palette definitions: Tron Neon vs Colorblind-Friendly
def get_entropy_color(entropy: float, colorblind: bool = False) -> Tuple[int, int, int]:
    """Return RGB color smoothly interpolated along entropy gradient [0.0, 9.0]."""
    t = max(0.0, min(9.0, entropy)) / 9.0

    if not colorblind:
        # Tron Neon: Teal (0) -> Cyan (0.3) -> Amber (0.6) -> Hot Orange (0.8) -> Neon Crimson (1.0)
        if t < 0.25:
            # Teal to Cyan
            p = t / 0.25
            return int(0 + p * 0), int(220 + p * 30), int(160 + p * 95)
        elif t < 0.55:
            # Cyan to Amber
            p = (t - 0.25) / 0.30
            return int(0 + p * 255), int(250 - p * 50), int(255 - p * 230)
        elif t < 0.85:
            # Amber to Orange
            p = (t - 0.55) / 0.30
            return 255, int(200 - p * 90), int(25 - p * 15)
        else:
            # Orange to Laser Crimson / Neon Pink
            p = (t - 0.85) / 0.15
            return 255, int(110 - p * 80), int(10 + p * 90)
    else:
        # Colorblind: Dark Blue -> Vibrant Sky Blue -> Amber Yellow -> Bright Silver/White
        if t < 0.4:
            p = t / 0.4
            return int(30 + p * 40), int(90 + p * 90), int(220 + p * 35)
        elif t < 0.75:
            p = (t - 0.4) / 0.35
            return int(70 + p * 185), int(180 + p * 50), int(255 - p * 215)
        else:
            p = (t - 0.75) / 0.25
            return 255, int(230 + p * 25), int(40 + p * 215)


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    color: Tuple[int, int, int]
    size: float
    life: float = 1.0
    decay: float = 0.03
    shape: str = "circle"  # "circle", "line", "spark"


class ParticleSystem:
    """Manages additive blend particle effects for weather, impacts, and collapses."""

    def __init__(self):
        self.particles: List[Particle] = []

    def spawn_burst(self, x: float, y: float, color: Tuple[int, int, int], count: int = 16, speed: float = 3.0):
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            spd = random.uniform(0.5, speed)
            self.particles.append(Particle(
                x=x,
                y=y,
                vx=math.cos(angle) * spd,
                vy=math.sin(angle) * spd,
                color=color,
                size=random.uniform(2.0, 4.5),
                decay=random.uniform(0.02, 0.05),
                shape="spark",
            ))

    def spawn_cracking(self, x: float, y: float, color: Tuple[int, int, int] = (255, 120, 40)):
        for _ in range(3):
            self.particles.append(Particle(
                x=x + random.uniform(-10, 10),
                y=y + random.uniform(-10, 10),
                vx=random.uniform(-0.5, 0.5),
                vy=random.uniform(-1.0, -0.2),
                color=color,
                size=random.uniform(1.5, 3.0),
                decay=0.04,
                shape="spark",
            ))

    def spawn_rain_drop(self, width: int, height: int, color: Tuple[int, int, int] = (160, 40, 255)):
        self.particles.append(Particle(
            x=random.uniform(0, width),
            y=-10,
            vx=random.uniform(-1.0, 1.0),
            vy=random.uniform(6.0, 10.0),
            color=color,
            size=random.uniform(1.5, 3.0),
            decay=0.015,
            shape="line",
        ))

    def update(self, dt: float = 1.0) -> None:
        surviving = []
        for p in self.particles:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.life -= p.decay * dt
            if p.life > 0:
                surviving.append(p)
        self.particles = surviving

    def draw(self, surface: pygame.Surface) -> None:
        for p in self.particles:
            alpha = max(0, min(255, int(p.life * 255)))
            r, g, b = p.color
            c = (min(255, int(r * p.life)), min(255, int(g * p.life)), min(255, int(b * p.life)))

            if p.shape == "spark":
                s = max(1, int(p.size * p.life))
                pygame.draw.circle(surface, c, (int(p.x), int(p.y)), s)
            elif p.shape == "line":
                tail_len = max(3.0, p.vy * 1.5)
                pygame.draw.line(surface, c, (int(p.x), int(p.y)), (int(p.x - p.vx), int(p.y - tail_len)), 2)
            else:
                s = max(1, int(p.size * p.life))
                pygame.draw.circle(surface, c, (int(p.x), int(p.y)), s)


@dataclass
class FloatingText:
    text: str
    x: float
    y: float
    color: Tuple[int, int, int]
    life: float = 1.0
    decay: float = 0.02
    vy: float = -0.7


class Camera:
    """Smooth tracking camera with coordinate transformations and screen shake."""

    def __init__(self, screen_w: int, screen_h: int):
        self.x: float = 0.0
        self.y: float = 0.0
        self.target_x: float = 0.0
        self.target_y: float = 0.0
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.trauma: float = 0.0

    def add_trauma(self, amount: float) -> None:
        self.trauma = min(1.0, self.trauma + amount)

    def update(self, dt: float = 1.0, enabled_shake: bool = True) -> None:
        # Smooth lerp toward target
        lerp_speed = 0.15
        self.x += (self.target_x - self.x) * lerp_speed
        self.y += (self.target_y - self.y) * lerp_speed

        if self.trauma > 0:
            self.trauma = max(0.0, self.trauma - 0.03 * dt)

    def get_shake_offset(self, enabled_shake: bool = True) -> Tuple[float, float]:
        if not enabled_shake or self.trauma <= 0:
            return 0.0, 0.0
        shake_power = self.trauma ** 2
        max_offset = 12.0
        dx = (random.random() * 2.0 - 1.0) * max_offset * shake_power
        dy = (random.random() * 2.0 - 1.0) * max_offset * shake_power
        return dx, dy

    def world_to_screen(self, wx: float, wy: float, enabled_shake: bool = True) -> Tuple[float, float]:
        sx, sy = self.get_shake_offset(enabled_shake)
        screen_x = wx - self.x + (self.screen_w / 2.0) + sx
        screen_y = wy - self.y + (self.screen_h / 2.0) + sy
        return screen_x, screen_y


class ProceduralRenderer:
    """
    Main procedural rendering engine.
    Constructs the glow effects, grid geometry, HUD surfaces, and visual telemetry.
    """

    def __init__(self, config: Optional[GameConfig] = None):
        self.config = config or GameConfig()
        self.particles = ParticleSystem()
        self.floating_texts: List[FloatingText] = []
        self.anim_phase: float = 0.0
        self.font: Optional[pygame.font.Font] = None
        self.font_small: Optional[pygame.font.Font] = None
        self.font_large: Optional[pygame.font.Font] = None

        self._init_fonts()

    def _init_fonts(self) -> None:
        pygame.font.init()
        try:
            self.font = pygame.font.SysFont("Consolas", 16, bold=True)
            self.font_small = pygame.font.SysFont("Consolas", 12)
            self.font_large = pygame.font.SysFont("Consolas", 24, bold=True)
        except Exception:
            self.font = pygame.font.Font(None, 18)
            self.font_small = pygame.font.Font(None, 14)
            self.font_large = pygame.font.Font(None, 28)

    def add_floating_text(self, text: str, x: float, y: float, color: Tuple[int, int, int]):
        self.floating_texts.append(FloatingText(text=text, x=x, y=y, color=color))

    def update(self, dt: float = 1.0) -> None:
        self.anim_phase = (self.anim_phase + 0.05 * dt) % (2 * math.pi)
        self.particles.update(dt)

        surviving_texts = []
        for ft in self.floating_texts:
            ft.y += ft.vy * dt
            ft.life -= ft.decay * dt
            if ft.life > 0:
                surviving_texts.append(ft)
        self.floating_texts = surviving_texts

    def render_world(
        self,
        surface: pygame.Surface,
        world_tiles: Dict[Tuple[int, int], Tile],
        camera: Camera,
        player: Player,
        enemies: List[Enemy],
        ghost_trail: Optional[List[Tuple[int, int]]] = None,
        hovered_hex: Optional[Tuple[int, int]] = None,
    ) -> None:
        """Render complete procedurally styled game world."""
        hex_size = self.config.hex_size
        cb_mode = self.config.colorblind_mode
        shake = self.config.screen_shake_enabled

        # 1. Background gradient / dark grid void
        surface.fill((8, 10, 16))

        # 2. Render all visible hexagon tiles
        for (q, r), tile in world_tiles.items():
            wx, wy = hex_to_pixel(q, r, hex_size)
            sx, sy = camera.world_to_screen(wx, wy, shake)

            # Culling test
            if not (-hex_size * 2 <= sx <= camera.screen_w + hex_size * 2 and
                    -hex_size * 2 <= sy <= camera.screen_h + hex_size * 2):
                continue

            self._draw_hex_tile(surface, tile, sx, sy, hex_size, cb_mode)

        # 3. Draw hover target indicator if adjacent or valid
        if hovered_hex and hovered_hex in world_tiles:
            hx, hy = hex_to_pixel(hovered_hex[0], hovered_hex[1], hex_size)
            hsx, hsy = camera.world_to_screen(hx, hy, shake)
            corners = get_hex_corners(hsx, hsy, hex_size * 1.08)
            pulse = (math.sin(self.anim_phase * 3.0) + 1.0) * 0.5
            hover_col = (int(255 * pulse), 255, 255)
            pygame.draw.polygon(surface, hover_col, corners, width=2)

        # 4. Render Ghost Replay Trail (translucent glowing wireframe)
        if ghost_trail and len(ghost_trail) > 1:
            self._draw_ghost_trail(surface, ghost_trail, camera, hex_size, shake)

        # 5. Render Resources
        for (q, r), tile in world_tiles.items():
            if tile.resource != "none" and tile.is_open:
                wx, wy = hex_to_pixel(q, r, hex_size)
                sx, sy = camera.world_to_screen(wx, wy, shake)
                self._draw_resource(surface, tile.resource, sx, sy)

        # 6. Render Enemies
        for enemy in enemies:
            wx, wy = hex_to_pixel(enemy.q, enemy.r, hex_size)
            sx, sy = camera.world_to_screen(wx, wy, shake)
            self._draw_enemy(surface, enemy, sx, sy)

        # 7. Render Player
        pw_x, pw_y = hex_to_pixel(player.q, player.r, hex_size)
        ps_x, ps_y = camera.world_to_screen(pw_x, pw_y, shake)
        self._draw_player(surface, player, ps_x, ps_y)

        # 8. Render Particles (weather rain, collapse sparks)
        self.particles.draw(surface)

        # 9. Render Floating Text labels
        for ft in self.floating_texts:
            fs_x, fs_y = camera.world_to_screen(ft.x, ft.y, shake)
            alpha_col = (
                min(255, int(ft.color[0] * ft.life)),
                min(255, int(ft.color[1] * ft.life)),
                min(255, int(ft.color[2] * ft.life)),
            )
            if self.font:
                rendered = self.font.render(ft.text, True, alpha_col)
                surface.blit(rendered, (int(fs_x - rendered.get_width() / 2), int(fs_y)))

    def _draw_hex_tile(
        self,
        surface: pygame.Surface,
        tile: Tile,
        sx: float,
        sy: float,
        size: float,
        colorblind: bool,
    ) -> None:
        """Render an individual glowing hex tile."""
        corners = get_hex_corners(sx, sy, size)
        entropy_col = get_entropy_color(tile.entropy, colorblind)

        # Tile Body Fill
        if tile.is_wall:
            # Dark collapsed barrier with neon hazard perimeter
            wall_fill = (22, 14, 26)
            pygame.draw.polygon(surface, wall_fill, corners)

            # Solid neon hazard perimeter
            edge_color = (255, 30, 80) if not colorblind else (255, 80, 80)
            pygame.draw.polygon(surface, edge_color, corners, width=3)

            # Inner hazard core
            inner_corners = get_hex_corners(sx, sy, size * 0.55)
            pygame.draw.polygon(surface, (45, 18, 35), inner_corners)
            return

        # Open ground fill
        fill_alpha = max(12, min(40, int(tile.entropy * 4.0) + 12))
        fill_col = (
            int(entropy_col[0] * (fill_alpha / 255.0)),
            int(entropy_col[1] * (fill_alpha / 255.0)),
            int(entropy_col[2] * (fill_alpha / 255.0)),
        )
        pygame.draw.polygon(surface, fill_col, corners)

        # Pulsing neon perimeter
        # Pulse speed and intensity scale dynamically with tile entropy!
        pulse_speed = 1.0 + (tile.entropy / 9.0) * 4.0
        pulse = 0.7 + 0.3 * math.sin(self.anim_phase * pulse_speed + (tile.q * 0.3 + tile.r * 0.5))
        glow_r = int(entropy_col[0] * pulse)
        glow_g = int(entropy_col[1] * pulse)
        glow_b = int(entropy_col[2] * pulse)
        line_w = 2 if tile.entropy < 7.0 else 3

        pygame.draw.polygon(surface, (glow_r, glow_g, glow_b), corners, width=line_w)

        # Imminent collapse / cracking telegraph (entropy >= 8.0)
        if tile.entropy >= 8.0:
            self._draw_cracking_lines(surface, sx, sy, size, tile.entropy)

        # Anchored aura
        if tile.anchored:
            anchor_corners = get_hex_corners(sx, sy, size * 0.7)
            pygame.draw.polygon(surface, (0, 255, 255), anchor_corners, width=2)
            pygame.draw.circle(surface, (0, 255, 255), (int(sx), int(sy)), 3)

        # Small entropy numerical indicator for high-entropy warning
        if tile.entropy >= 6.0 and self.font_small:
            val_str = f"{tile.entropy:.0f}"
            txt = self.font_small.render(val_str, True, (glow_r, glow_g, glow_b))
            surface.blit(txt, (int(sx - txt.get_width() / 2), int(sy - size * 0.6)))

    def _draw_cracking_lines(self, surface: pygame.Surface, sx: float, sy: float, size: float, entropy: float) -> None:
        """Draw jagged crack lines across tiles about to collapse."""
        p = (entropy - 8.0) / 1.0  # [0, 1]
        spark_color = (255, int(150 - p * 100), 40)
        # 3 procedural crack branches from center
        for i in range(3):
            angle = (i * (2 * math.pi / 3)) + math.sin(self.anim_phase * 2.0 + i) * 0.2
            mid_x = sx + math.cos(angle) * (size * 0.45) + math.sin(self.anim_phase * 5.0) * 2.0
            mid_y = sy + math.sin(angle) * (size * 0.45)
            end_x = sx + math.cos(angle + 0.3) * (size * 0.85)
            end_y = sy + math.sin(angle + 0.3) * (size * 0.85)
            pygame.draw.line(surface, spark_color, (int(sx), int(sy)), (int(mid_x), int(mid_y)), 2)
            pygame.draw.line(surface, spark_color, (int(mid_x), int(mid_y)), (int(end_x), int(end_y)), 1)

    def _draw_player(self, surface: pygame.Surface, player: Player, sx: float, sy: float) -> None:
        """Render Tron player avatar with kinetic orbital energy ring."""
        # Orbital energy ring
        pulse = (math.sin(self.anim_phase * 4.0) + 1.0) * 0.5
        ring_r = int(14 + pulse * 4)
        ring_col = (0, int(200 + pulse * 55), 255)
        pygame.draw.circle(surface, ring_col, (int(sx), int(sy)), ring_r, width=2)

        # Core player diamond
        d_size = 8
        diamond = [
            (sx, sy - d_size),
            (sx + d_size, sy),
            (sx, sy + d_size),
            (sx - d_size, sy),
        ]
        core_col = (240, 255, 255) if not player.phase_active else (255, 80, 255)
        pygame.draw.polygon(surface, core_col, diamond)

        # Health indicators (3 pips)
        for i in range(player.max_health):
            px = sx - 12 + i * 12
            py = sy + 18
            pip_col = (0, 255, 180) if i < player.health else (60, 60, 80)
            pygame.draw.rect(surface, pip_col, (int(px - 3), int(py - 2), 6, 4))

    def _draw_enemy(self, surface: pygame.Surface, enemy: Enemy, sx: float, sy: float) -> None:
        """Render procedural vector enemies."""
        if enemy.enemy_type == "chaos_wraith":
            # Jagged red/magenta spike star
            points = []
            for i in range(6):
                r = 14 if i % 2 == 0 else 6
                angle = self.anim_phase * 2.0 + i * (math.pi / 3.0)
                points.append((sx + math.cos(angle) * r, sy + math.sin(angle) * r))
            pygame.draw.polygon(surface, (255, 20, 80), points)
            pygame.draw.circle(surface, (255, 220, 240), (int(sx), int(sy)), 3)

        elif enemy.enemy_type == "guardian_drone":
            # Blue geometric triangle shield
            points = []
            for i in range(3):
                angle = -self.anim_phase * 1.5 + i * (2 * math.pi / 3.0) - math.pi / 2
                points.append((sx + math.cos(angle) * 12, sy + math.sin(angle) * 12))
            pygame.draw.polygon(surface, (30, 160, 255), points, width=2)
            pygame.draw.circle(surface, (0, 240, 255), (int(sx), int(sy)), 4)

        elif enemy.enemy_type == "entropy_spider":
            # Arachnid kinetic lines
            pygame.draw.circle(surface, (255, 180, 0), (int(sx), int(sy)), 6)
            for i in range(6):
                leg_angle = i * (math.pi / 3.0) + math.sin(self.anim_phase * 5.0 + i) * 0.3
                knee_x = sx + math.cos(leg_angle) * 9
                knee_y = sy + math.sin(leg_angle) * 9
                foot_x = sx + math.cos(leg_angle) * 15
                foot_y = sy + math.sin(leg_angle) * 15 + 4
                pygame.draw.line(surface, (255, 210, 80), (int(sx), int(sy)), (int(knee_x), int(knee_y)), 2)
                pygame.draw.line(surface, (255, 140, 0), (int(knee_x), int(knee_y)), (int(foot_x), int(foot_y)), 1)

    def _draw_resource(self, surface: pygame.Surface, res_type: str, sx: float, sy: float) -> None:
        """Render procedural spinning energy resource nodes."""
        rot = self.anim_phase * 2.0
        if res_type == RESOURCE_ENERGY:
            col = (0, 255, 220)
            pts = [
                (sx + math.cos(rot) * 6, sy + math.sin(rot) * 6),
                (sx + math.cos(rot + math.pi/2) * 6, sy + math.sin(rot + math.pi/2) * 6),
                (sx + math.cos(rot + math.pi) * 6, sy + math.sin(rot + math.pi) * 6),
                (sx + math.cos(rot + 3*math.pi/2) * 6, sy + math.sin(rot + 3*math.pi/2) * 6),
            ]
            pygame.draw.polygon(surface, col, pts)
        elif res_type == RESOURCE_STABILIZER:
            col = (100, 180, 255)
            pygame.draw.circle(surface, col, (int(sx), int(sy)), 6, width=2)
            pygame.draw.circle(surface, (255, 255, 255), (int(sx), int(sy)), 2)
        elif res_type == RESOURCE_CATALYST:
            col = (255, 215, 0)
            pygame.draw.circle(surface, col, (int(sx), int(sy)), 7)
            pygame.draw.circle(surface, (255, 60, 180), (int(sx), int(sy)), 3)

    def _draw_ghost_trail(
        self,
        surface: pygame.Surface,
        trail: List[Tuple[int, int]],
        camera: Camera,
        hex_size: float,
        shake: bool,
    ) -> None:
        """Render translucent glowing ghost path from replay data."""
        pts = []
        for gq, gr in trail:
            wx, wy = hex_to_pixel(gq, gr, hex_size)
            sx, sy = camera.world_to_screen(wx, wy, shake)
            pts.append((int(sx), int(sy)))

        if len(pts) >= 2:
            pygame.draw.lines(surface, (80, 180, 255), False, pts, width=2)

        # Render ghost avatar on latest position
        if pts:
            gx, gy = pts[-1]
            pygame.draw.circle(surface, (120, 220, 255), (gx, gy), 9, width=1)
            pygame.draw.circle(surface, (200, 240, 255), (gx, gy), 3)

    def draw_hex_logo(self, surface: pygame.Surface, cx: float, cy: float, radius: float = 38.0) -> None:
        """Render animated vector cyber emblem with counter-rotating hex rings."""
        # 1. Outer hex boundary with pulsing glow
        outer_pts = get_hex_corners(cx, cy, radius)
        pulse = (math.sin(self.anim_phase * 2.5) + 1.0) * 0.5
        outer_col = (0, int(200 + pulse * 55), 255)
        pygame.draw.polygon(surface, outer_col, outer_pts, width=2)

        # Corner ticks
        for px, py in outer_pts:
            dx = px - cx
            dy = py - cy
            dist = math.hypot(dx, dy)
            if dist > 0:
                tx = cx + (dx / dist) * (radius + 6.0)
                ty = cy + (dy / dist) * (radius + 6.0)
                pygame.draw.line(surface, (255, 60, 180), (int(px), int(py)), (int(tx), int(ty)), 2)

        # 2. Middle counter-rotating hex with 6 dashed vertices
        mid_radius = radius * 0.72
        mid_corners = []
        for i in range(6):
            angle = -self.anim_phase * 1.2 + i * (math.pi / 3.0)
            mid_corners.append((cx + math.cos(angle) * mid_radius, cy + math.sin(angle) * mid_radius))
        pygame.draw.polygon(surface, (255, 40, 140), mid_corners, width=1)

        # 3. Inner pulsing core diamond
        core_s = radius * 0.35 * (0.85 + pulse * 0.3)
        core_pts = [
            (cx, cy - core_s),
            (cx + core_s, cy),
            (cx, cy + core_s),
            (cx - core_s, cy),
        ]
        pygame.draw.polygon(surface, (255, 255, 255), core_pts)
        pygame.draw.circle(surface, (0, 240, 255), (int(cx), int(cy)), int(core_s * 0.6), width=1)

    def render_menu_background(self, surface: pygame.Surface) -> None:
        """Render a living animated cellular automaton hex grid as the main menu background."""
        w, h = surface.get_size()
        surface.fill((6, 9, 15))

        # Floating ambient dust motes
        if random.random() < 0.15:
            self.particles.spawn_burst(
                random.uniform(0, w),
                random.uniform(0, h),
                (0, 180, 255) if random.random() < 0.7 else (255, 60, 160),
                count=1,
                speed=0.5,
            )

        # Draw a field of slow-drifting glowing hexagonal tiles
        hex_size = 48.0
        cam_offset_x = math.sin(self.anim_phase * 0.25) * 40.0
        cam_offset_y = math.cos(self.anim_phase * 0.20) * 30.0

        for q in range(-12, 16):
            for r in range(-8, 12):
                wx, wy = hex_to_pixel(q, r, hex_size)
                sx = wx + w / 2.0 + cam_offset_x
                sy = wy + h / 2.0 + cam_offset_y
                if -hex_size <= sx <= w + hex_size and -hex_size <= sy <= h + hex_size:
                    corners = get_hex_corners(sx, sy, hex_size * 0.93)
                    # Gentle undulating entropy simulation wave
                    wave = math.sin((q * 0.35) + (r * 0.25) + self.anim_phase * 0.7)
                    wave_norm = (wave + 1.0) * 0.5
                    color = get_entropy_color(wave_norm * 5.0, self.config.colorblind_mode)
                    # Subtle glowing perimeter
                    alpha_r = int(color[0] * 0.25)
                    alpha_g = int(color[1] * 0.25)
                    alpha_b = int(color[2] * 0.25)
                    pygame.draw.polygon(surface, (alpha_r, alpha_g, alpha_b), corners, width=1)

        # Draw particle motes
        self.particles.draw(surface)

        # Subtle dark overlay to ensure high text contrast
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((6, 9, 15, 140))
        surface.blit(overlay, (0, 0))
