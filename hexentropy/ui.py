"""
hexentropy.ui
~~~~~~~~~~~~~
Procedural Tron neon UI components, cinematic main menu, game mode cards,
interactive account authentication modal, in-game HUD telemetry, and settings.
Mouse-clickable and keyboard-navigable.
"""

from __future__ import annotations
import math
import time
from typing import List, Tuple, Dict, Optional, Callable, Any
import pygame

from hexentropy.entities import Player
from hexentropy.abilities import ABILITIES
from hexentropy.config import GameConfig, BIOMES
from hexentropy.weather import WeatherModifier
from hexentropy.daily_seed import LeaderboardEntry
from hexentropy.accounts import AccountManager


class UIButton:
    """Clickable procedural vector UI button with hover glow and hotkey."""

    def __init__(
        self,
        rect: pygame.Rect,
        text: str,
        callback: Callable[[], Any],
        hotkey_str: str = "",
        color: Tuple[int, int, int] = (0, 240, 255),
    ):
        self.rect = rect
        self.text = text
        self.callback = callback
        self.hotkey_str = hotkey_str
        self.color = color
        self.is_hovered = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.callback()
                return True
        return False

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        glow_width = 2 if self.is_hovered else 1
        edge_col = (255, 255, 255) if self.is_hovered else self.color
        bg_col = (24, 40, 64) if self.is_hovered else (10, 16, 26)

        pygame.draw.rect(surface, bg_col, self.rect, border_radius=4)
        pygame.draw.rect(surface, edge_col, self.rect, width=glow_width, border_radius=4)

        label = f"{self.text} [{self.hotkey_str}]" if self.hotkey_str else self.text
        txt_surf = font.render(label, True, edge_col)
        tx = self.rect.centerx - txt_surf.get_width() // 2
        ty = self.rect.centery - txt_surf.get_height() // 2
        surface.blit(txt_surf, (tx, ty))


class UIModeCard:
    """
    Cinematic game mode selection card with badges, procedural icons,
    descriptions, and animated hover glow.
    """

    def __init__(
        self,
        rect: pygame.Rect,
        mode_id: str,
        title: str,
        badge: str,
        badge_color: Tuple[int, int, int],
        description: str,
        hotkey_str: str,
        callback: Callable[[], Any],
    ):
        self.rect = rect
        self.mode_id = mode_id
        self.title = title
        self.badge = badge
        self.badge_color = badge_color
        self.description = description
        self.hotkey_str = hotkey_str
        self.callback = callback
        self.is_hovered = False
        self.hover_progress: float = 0.0

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.callback()
                return True
        return False

    def update(self, dt: float = 1.0) -> None:
        target = 1.0 if self.is_hovered else 0.0
        self.hover_progress += (target - self.hover_progress) * 0.25 * dt

    def draw(
        self,
        surface: pygame.Surface,
        font_title: pygame.font.Font,
        font_desc: pygame.font.Font,
        font_badge: pygame.font.Font,
        anim_phase: float = 0.0,
    ) -> None:
        hp = self.hover_progress
        r = self.rect

        # Slight vertical lift on hover
        offset_y = int(hp * -6.0)
        draw_rect = pygame.Rect(r.x, r.y + offset_y, r.width, r.height)

        # Background tint
        bg_r = int(10 + hp * 16)
        bg_g = int(16 + hp * 22)
        bg_b = int(28 + hp * 36)
        pygame.draw.rect(surface, (bg_r, bg_g, bg_b), draw_rect, border_radius=6)

        # Border glow
        border_r = int(self.badge_color[0] * 0.4 + hp * (self.badge_color[0] * 0.6))
        border_g = int(self.badge_color[1] * 0.4 + hp * (self.badge_color[1] * 0.6))
        border_b = int(self.badge_color[2] * 0.4 + hp * (self.badge_color[2] * 0.6))
        line_w = 3 if hp > 0.5 else 1
        pygame.draw.rect(surface, (border_r, border_g, border_b), draw_rect, width=line_w, border_radius=6)

        # Angled sci-fi corner notches
        notch_len = 10
        pygame.draw.line(surface, (255, 255, 255), (draw_rect.left, draw_rect.top + notch_len), (draw_rect.left + notch_len, draw_rect.top), 2)
        pygame.draw.line(surface, (255, 255, 255), (draw_rect.right - notch_len, draw_rect.bottom), (draw_rect.right, draw_rect.bottom - notch_len), 2)

        # Badge pill (Top Right)
        badge_surf = font_badge.render(self.badge, True, (255, 255, 255))
        badge_w = badge_surf.get_width() + 12
        badge_h = 18
        badge_rect = pygame.Rect(draw_rect.right - badge_w - 10, draw_rect.top + 10, badge_w, badge_h)
        pygame.draw.rect(surface, self.badge_color, badge_rect, border_radius=3)
        surface.blit(badge_surf, (badge_rect.x + 6, badge_rect.y + 2))

        # Title + Hotkey
        title_txt = f"{self.title} [{self.hotkey_str}]" if self.hotkey_str else self.title
        title_col = (255, 255, 255) if hp > 0.3 else (0, 240, 255)
        title_surf = font_title.render(title_txt, True, title_col)
        surface.blit(title_surf, (draw_rect.x + 16, draw_rect.top + 34))

        # Description (multi-line wrapped strictly to card boundary)
        max_w = draw_rect.width - 32
        words = self.description.split(" ")
        lines = []
        curr_line = []
        for w in words:
            test_line = " ".join(curr_line + [w])
            if font_desc.size(test_line)[0] <= max_w:
                curr_line.append(w)
            else:
                if curr_line:
                    lines.append(" ".join(curr_line))
                curr_line = [w]
        if curr_line:
            lines.append(" ".join(curr_line))

        desc_col = (180, 210, 230)
        y_text = draw_rect.top + 60
        for line in lines[:3]:  # Up to 3 clean lines, comfortably within card height
            t_surf = font_desc.render(line, True, desc_col)
            surface.blit(t_surf, (draw_rect.x + 16, y_text))
            y_text += 18

        # Procedural bottom decorative glow arc
        pulse = (math.sin(anim_phase * 3.0) + 1.0) * 0.5
        arc_col = (
            int(self.badge_color[0] * (0.3 + 0.4 * pulse)),
            int(self.badge_color[1] * (0.3 + 0.4 * pulse)),
            int(self.badge_color[2] * (0.3 + 0.4 * pulse)),
        )
        pygame.draw.line(surface, arc_col, (draw_rect.left + 20, draw_rect.bottom - 8), (draw_rect.right - 20, draw_rect.bottom - 8), 2)


class UIInputBox:
    """Single-line text input field for username and passwords."""

    def __init__(self, rect: pygame.Rect, placeholder: str = "", is_password: bool = False):
        self.rect = rect
        self.placeholder = placeholder
        self.is_password = is_password
        self.text = ""
        self.is_active = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.is_active = self.rect.collidepoint(event.pos)
            return self.is_active
        elif event.type == pygame.KEYDOWN and self.is_active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key == pygame.K_RETURN:
                return True
            elif len(event.unicode) > 0 and event.unicode.isprintable():
                if len(self.text) < 18:
                    self.text += event.unicode
            return True
        return False

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        border_col = (0, 240, 255) if self.is_active else (80, 100, 130)
        bg_col = (16, 24, 38) if self.is_active else (10, 15, 24)

        pygame.draw.rect(surface, bg_col, self.rect, border_radius=4)
        pygame.draw.rect(surface, border_col, self.rect, width=2 if self.is_active else 1, border_radius=4)

        disp_text = ("*" * len(self.text)) if self.is_password else self.text
        if not disp_text and not self.is_active:
            txt_surf = font.render(self.placeholder, True, (90, 110, 140))
        else:
            # Cursor blink
            cursor = "|" if (self.is_active and int(time.time() * 2) % 2 == 0) else ""
            txt_surf = font.render(disp_text + cursor, True, (240, 255, 255))

        surface.blit(txt_surf, (self.rect.x + 10, self.rect.y + 8))


class UIAccountModal:
    """Interactive login / signup modal dialog."""

    def __init__(self, rect: pygame.Rect, account_mgr: AccountManager):
        self.rect = rect
        self.account_mgr = account_mgr
        self.mode = "login"  # "login" or "register"
        self.status_message = ""
        self.status_color = (0, 240, 255)

        cx = rect.centerx
        self.user_input = UIInputBox(pygame.Rect(cx - 140, rect.y + 90, 280, 36), "Operative Identifier...")
        self.pass_input = UIInputBox(pygame.Rect(cx - 140, rect.y + 145, 280, 36), "Security Passkey...", is_password=True)

        self.btn_login_tab = UIButton(pygame.Rect(cx - 140, rect.y + 40, 135, 32), "LOG IN", lambda: self.set_mode("login"))
        self.btn_reg_tab = UIButton(pygame.Rect(cx + 5, rect.y + 40, 135, 32), "REGISTER", lambda: self.set_mode("register"))

        self.btn_submit = UIButton(pygame.Rect(cx - 140, rect.y + 205, 280, 38), "AUTHENTICATE", lambda: self.submit())
        self.btn_guest = UIButton(pygame.Rect(cx - 140, rect.y + 252, 135, 34), "PLAY AS GUEST", lambda: self.guest_play())
        self.btn_close = UIButton(pygame.Rect(cx + 5, rect.y + 252, 135, 34), "CANCEL", lambda: self.close())
        self.is_open = False

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.status_message = ""
        self.btn_submit.text = "AUTHENTICATE" if mode == "login" else "CREATE OPERATIVE"

    def open(self) -> None:
        self.is_open = True
        self.status_message = ""
        self.user_input.text = ""
        self.pass_input.text = ""
        self.user_input.is_active = True
        self.pass_input.is_active = False

    def close(self) -> None:
        self.is_open = False

    def guest_play(self) -> None:
        self.account_mgr.logout_to_guest()
        self.status_message = "Active session set to Guest Operative."
        self.status_color = (0, 255, 180)
        self.is_open = False

    def submit(self) -> bool:
        username = self.user_input.text
        password = self.pass_input.text
        if self.mode == "login":
            success, msg = self.account_mgr.login(username, password)
        else:
            success, msg = self.account_mgr.register(username, password)

        self.status_message = msg
        self.status_color = (0, 255, 180) if success else (255, 60, 90)
        if success:
            self.is_open = False
            return True
        return False

    def handle_event(self, event: pygame.event.Event) -> bool:
        if not self.is_open:
            return False

        self.btn_login_tab.handle_event(event)
        self.btn_reg_tab.handle_event(event)
        self.btn_submit.handle_event(event)
        self.btn_guest.handle_event(event)
        self.btn_close.handle_event(event)

        if self.user_input.handle_event(event):
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                self.pass_input.is_active = True
                self.user_input.is_active = False
            return True

        if self.pass_input.handle_event(event):
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                self.submit()
            return True

        return True  # Modal absorbs clicks outside inputs

    def draw(self, surface: pygame.Surface, font: pygame.font.Font, font_title: pygame.font.Font, font_small: pygame.font.Font) -> None:
        if not self.is_open:
            return

        w, h = surface.get_size()
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((4, 7, 12, 190))
        surface.blit(dim, (0, 0))

        # Modal Window
        pygame.draw.rect(surface, (12, 18, 28), self.rect, border_radius=8)
        pygame.draw.rect(surface, (0, 240, 255), self.rect, width=2, border_radius=8)

        # Tabs
        self.btn_login_tab.color = (0, 255, 180) if self.mode == "login" else (80, 100, 120)
        self.btn_reg_tab.color = (0, 255, 180) if self.mode == "register" else (80, 100, 120)
        self.btn_login_tab.draw(surface, font)
        self.btn_reg_tab.draw(surface, font)

        # Inputs
        self.user_input.draw(surface, font)
        self.pass_input.draw(surface, font)

        # Buttons
        self.btn_submit.draw(surface, font)
        self.btn_guest.draw(surface, font_small)
        self.btn_close.draw(surface, font_small)

        # Status text
        if self.status_message:
            s_surf = font_small.render(self.status_message, True, self.status_color)
            surface.blit(s_surf, (self.rect.centerx - s_surf.get_width() // 2, self.rect.bottom - 24))


class UIManager:
    """Renders HUD telemetry, ability bar, mode selection, and full menu system."""

    def __init__(self, config: GameConfig):
        self.config = config
        self.font: Optional[pygame.font.Font] = None
        self.font_small: Optional[pygame.font.Font] = None
        self.font_title: Optional[pygame.font.Font] = None
        self.font_large: Optional[pygame.font.Font] = None
        self.font_card_title: Optional[pygame.font.Font] = None

        self._init_fonts()

    def _init_fonts(self) -> None:
        pygame.font.init()
        try:
            self.font = pygame.font.SysFont("Consolas", 15, bold=True)
            self.font_small = pygame.font.SysFont("Consolas", 12)
            self.font_title = pygame.font.SysFont("Consolas", 38, bold=True)
            self.font_large = pygame.font.SysFont("Consolas", 22, bold=True)
            self.font_card_title = pygame.font.SysFont("Consolas", 17, bold=True)
        except Exception:
            self.font = pygame.font.Font(None, 18)
            self.font_small = pygame.font.Font(None, 14)
            self.font_title = pygame.font.Font(None, 42)
            self.font_large = pygame.font.Font(None, 26)
            self.font_card_title = pygame.font.Font(None, 20)

    def draw_hud(
        self,
        surface: pygame.Surface,
        player: Player,
        current_biome_name: str,
        weather: WeatherModifier,
        score: int,
        turn: int,
        messages: List[str],
        widget_mode: bool = False,
    ) -> None:
        """Render in-game HUD overlay: health, energy, depth, abilities, and event log."""
        w, h = surface.get_size()

        if widget_mode:
            self._draw_widget_hud(surface, player, score, turn)
            return

        # Top Bar Background
        top_bar_h = 44
        pygame.draw.rect(surface, (10, 14, 22), (0, 0, w, top_bar_h))
        pygame.draw.line(surface, (0, 200, 255), (0, top_bar_h), (w, top_bar_h), 2)

        # 1. Health Bar (Pips)
        hx = 20
        hy = 14
        if self.font:
            hp_txt = self.font.render("INTEGRITY:", True, (0, 220, 255))
            surface.blit(hp_txt, (hx, hy))
            hx += hp_txt.get_width() + 10

        for i in range(player.max_health):
            col = (0, 255, 180) if i < player.health else (40, 50, 70)
            pygame.draw.rect(surface, col, (hx + i * 22, hy - 1, 16, 16), border_radius=2)
            pygame.draw.rect(surface, (255, 255, 255), (hx + i * 22, hy - 1, 16, 16), width=1, border_radius=2)

        hx += player.max_health * 22 + 25

        # 2. Energy Bar
        if self.font:
            en_txt = self.font.render("ENERGY:", True, (0, 220, 255))
            surface.blit(en_txt, (hx, hy))
            hx += en_txt.get_width() + 10

        bar_w = 120
        pygame.draw.rect(surface, (20, 30, 45), (hx, hy + 2, bar_w, 12), border_radius=2)
        fill_w = int((player.energy / float(player.max_energy)) * bar_w)
        pygame.draw.rect(surface, (0, 240, 255), (hx, hy + 2, fill_w, 12), border_radius=2)
        pygame.draw.rect(surface, (100, 200, 255), (hx, hy + 2, bar_w, 12), width=1, border_radius=2)

        # 3. Telemetry (Center/Right)
        biome_cfg = BIOMES.get(current_biome_name, BIOMES["crystal_fields"])
        stats_str = f"DEPTH: {player.depth}  |  TURN: {turn}  |  SCORE: {score}  |  BIOME: {biome_cfg.display_name.upper()}"
        if self.font:
            txt_stats = self.font.render(stats_str, True, (240, 240, 240))
            surface.blit(txt_stats, (w - txt_stats.get_width() - 20, hy))

        # 4. Weather Banner
        if weather and weather.name != "clear":
            w_box = pygame.Rect(w // 2 - 180, top_bar_h + 8, 360, 26)
            pygame.draw.rect(surface, (25, 12, 35), w_box, border_radius=4)
            pygame.draw.rect(surface, (255, 60, 180), w_box, width=1, border_radius=4)
            w_text = f"EVENT: {weather.display_name.upper()} ({weather.turns_remaining}T)"
            if self.font_small:
                txt_w = self.font_small.render(w_text, True, (255, 140, 220))
                surface.blit(txt_w, (w_box.centerx - txt_w.get_width() // 2, w_box.centery - txt_w.get_height() // 2))

        # 5. Bottom Ability Hotbar
        self._draw_ability_hotbar(surface, player, w, h)

        # 6. Message Console
        if messages and self.font_small:
            my = h - 110
            for msg in reversed(messages[-4:]):
                col = (0, 240, 255) if "!" in msg else (180, 200, 220)
                txt_m = self.font_small.render(f"> {msg}", True, col)
                surface.blit(txt_m, (20, my))
                my -= 18

    def _draw_widget_hud(self, surface: pygame.Surface, player: Player, score: int, turn: int) -> None:
        """Compact HUD layout tailored for desktop widget mode."""
        w, h = surface.get_size()
        pygame.draw.rect(surface, (10, 14, 22), (0, 0, w, 28))
        pygame.draw.line(surface, (0, 200, 255), (0, 28), (w, 28), 1)

        summary = f"D:{player.depth} T:{turn} HP:{player.health}/{player.max_health} EN:{player.energy} SC:{score}"
        if self.font_small:
            txt = self.font_small.render(summary, True, (0, 240, 255))
            surface.blit(txt, (8, 6))

    def _draw_ability_hotbar(self, surface: pygame.Surface, player: Player, screen_w: int, screen_h: int) -> None:
        slot_w = 120
        slot_h = 44
        total_w = slot_w * 6 + 50
        start_x = (screen_w - total_w) // 2
        start_y = screen_h - 58

        for idx, ab_id in enumerate(["entropy_pulse", "rewind", "anchor", "collapse", "phase_shift", "entropy_siphon"]):
            defn = ABILITIES[ab_id]
            x = start_x + idx * (slot_w + 10)
            rect = pygame.Rect(x, start_y, slot_w, slot_h)

            cd = player.ability_cooldowns.get(ab_id, 0)
            can_afford = player.energy >= defn.energy_cost
            usable = cd == 0 and can_afford

            bg_col = (15, 28, 44) if usable else (10, 12, 18)
            border_col = (0, 240, 255) if usable else ((80, 80, 100) if cd == 0 else (200, 50, 80))

            pygame.draw.rect(surface, bg_col, rect, border_radius=4)
            pygame.draw.rect(surface, border_col, rect, width=2 if usable else 1, border_radius=4)

            if self.font_small:
                title_col = (255, 255, 255) if usable else (140, 140, 140)
                hotkey_txt = self.font_small.render(f"[{defn.hotkey}] {defn.name[:9]}", True, title_col)
                surface.blit(hotkey_txt, (x + 6, start_y + 4))

                cost_str = f"EN:{defn.energy_cost}" if cd == 0 else f"CD:{cd}T"
                cost_col = (0, 220, 200) if cd == 0 else (255, 80, 100)
                cost_txt = self.font_small.render(cost_str, True, cost_col)
                surface.blit(cost_txt, (x + 6, start_y + 22))

    def render_cinematic_main_menu(
        self,
        surface: pygame.Surface,
        renderer: Any,
        account_mgr: AccountManager,
        mode_cards: List[UIModeCard],
        bottom_buttons: List[UIButton],
        account_btn: UIButton,
        anim_phase: float,
    ) -> None:
        """Render modern holographic command center main menu."""
        w, h = surface.get_size()

        # 1. Living cellular simulation backdrop
        renderer.render_menu_background(surface)

        # 2. Top Header Bar with Account Information
        header_h = 44
        pygame.draw.line(surface, (0, 180, 255), (0, header_h), (w, header_h), 1)

        # Operative Profile Badge (Top Right)
        op_name = account_mgr.get_username()
        is_guest = account_mgr.is_guest()
        badge_text = "GUEST ACCESS" if is_guest else "AUTHORIZED OPERATIVE"
        badge_color = (140, 160, 180) if is_guest else (0, 255, 180)

        if self.font_small:
            b_surf = self.font_small.render(badge_text, True, badge_color)
            surface.blit(b_surf, (account_btn.rect.x - b_surf.get_width() - 14, 15))

        account_btn.draw(surface, self.font_small if self.font_small else self.font)

        # 3. Animated Logo & Title
        title_y = 65
        renderer.draw_hex_logo(surface, w // 2 - 190, title_y + 28, radius=32.0)

        if self.font_title:
            t_surf = self.font_title.render("HEX ENTROPY", True, (0, 240, 255))
            surface.blit(t_surf, (w // 2 - 140, title_y))

        if self.font_small:
            sub = self.font_small.render("THE LIVING CELLULAR ROGUELIKE  //  TACTICAL MATRIX COMMAND", True, (255, 60, 180))
            surface.blit(sub, (w // 2 - 140, title_y + 44))

        # 4. Mode Selection Cards
        for card in mode_cards:
            card.draw(surface, self.font_card_title, self.font_small, self.font_small, anim_phase)

        # 5. Bottom Navigation Bar
        nav_y = h - 62
        pygame.draw.line(surface, (0, 180, 255), (0, nav_y - 12), (w, nav_y - 12), 1)
        for btn in bottom_buttons:
            btn.draw(surface, self.font)

    def render_menu(
        self,
        surface: pygame.Surface,
        title: str,
        subtitle: str,
        buttons: List[UIButton],
    ) -> None:
        """Generic modal overlay menu for Pause, Game Over, and Mutation Choice."""
        w, h = surface.get_size()
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((8, 12, 20, 240))
        surface.blit(overlay, (0, 0))

        if self.font_title:
            t_surf = self.font_title.render(title, True, (0, 240, 255))
            surface.blit(t_surf, (w // 2 - t_surf.get_width() // 2, h // 6))

        if subtitle and self.font_large:
            sub_surf = self.font_large.render(subtitle, True, (255, 60, 160))
            surface.blit(sub_surf, (w // 2 - sub_surf.get_width() // 2, h // 6 + 50))

        for btn in buttons:
            btn.draw(surface, self.font)

    def render_leaderboard(
        self,
        surface: pygame.Surface,
        date_str: str,
        entries: List[LeaderboardEntry],
        back_btn: UIButton,
    ) -> None:
        w, h = surface.get_size()
        surface.fill((8, 12, 20))

        if self.font_title:
            t = self.font_title.render(f"DAILY LEADERBOARD: {date_str}", True, (0, 240, 255))
            surface.blit(t, (w // 2 - t.get_width() // 2, 40))

        header = f"{'RANK':<6}{'PLAYER':<18}{'SCORE':<10}{'DEPTH':<10}{'TURNS':<10}{'ENTROPY':<10}"
        if self.font:
            h_surf = self.font.render(header, True, (255, 60, 160))
            surface.blit(h_surf, (w // 2 - 320, 110))
            pygame.draw.line(surface, (255, 60, 160), (w // 2 - 320, 132), (w // 2 + 320, 132), 1)

            y = 145
            if not entries:
                empty = self.font.render("No recorded runs for this daily seed yet. Be the first!", True, (160, 180, 200))
                surface.blit(empty, (w // 2 - empty.get_width() // 2, y + 40))
            else:
                for idx, entry in enumerate(entries[:10], 1):
                    row_str = f"#{idx:<5}{entry.player_name:<18}{entry.score:<10}{entry.depth:<10}{entry.turns:<10}{entry.entropy_used:<10.1f}"
                    row_col = (255, 255, 255) if idx == 1 else (180, 210, 230)
                    r_surf = self.font.render(row_str, True, row_col)
                    surface.blit(r_surf, (w // 2 - 320, y))
                    y += 28

        back_btn.draw(surface, self.font)

    def render_stats(
        self,
        surface: pygame.Surface,
        stats: Dict[str, Any],
        active_username: str,
        back_btn: UIButton,
    ) -> None:
        w, h = surface.get_size()
        surface.fill((8, 12, 20))

        if self.font_title:
            t = self.font_title.render(f"SYSTEM TELEMETRY - {active_username.upper()}", True, (0, 240, 255))
            surface.blit(t, (w // 2 - t.get_width() // 2, 50))

        stat_lines = [
            ("TOTAL RUNS INITIATED", str(stats.get("games_played", 0))),
            ("DEEPEST DEPTH ATTAINED", str(stats.get("deepest_depth_all_time", 0))),
            ("TOTAL TURNS SURVIVED", str(stats.get("total_turns_survived", 0))),
            ("ENERGY RESOURCES SECURED", str(stats.get("total_resources_collected", 0))),
            ("TOTAL ENTROPY GENERATED", f"{stats.get('total_entropy_generated', 0.0):.1f}"),
            ("WALLS FORMED VIA COLLAPSE", str(stats.get("total_walls_collapsed", 0))),
            ("MUTATION ABILITIES DISCHARGED", str(stats.get("total_abilities_used", 0))),
            ("DAILY CHALLENGES COMPLETED", str(stats.get("daily_runs_completed", 0))),
        ]

        if self.font:
            y = 140
            for label, val in stat_lines:
                lbl_surf = self.font.render(f"{label}:", True, (0, 200, 255))
                val_surf = self.font.render(val, True, (255, 255, 255))
                surface.blit(lbl_surf, (w // 2 - 250, y))
                surface.blit(val_surf, (w // 2 + 100, y))
                y += 34

        back_btn.draw(surface, self.font)

    def draw_tutorial_banner(
        self,
        surface: pygame.Surface,
        step_index: int,
        total_steps: int,
        title: str,
        instruction: str,
        goal_text: str,
        completed: bool = False,
    ) -> None:
        """Render floating tutorial mission guidance HUD banner at top of viewport."""
        w, _ = surface.get_size()
        box_w = min(720, w - 40)
        box_h = 70
        box_x = (w - box_w) // 2
        box_y = 52

        # Glowing container
        border_col = (0, 255, 180) if completed else (0, 220, 255)
        pygame.draw.rect(surface, (12, 18, 30), (box_x, box_y, box_w, box_h), border_radius=6)
        pygame.draw.rect(surface, border_col, (box_x, box_y, box_w, box_h), width=2, border_radius=6)

        # Step Pill
        pill_txt = f"TUTORIAL STEP {step_index}/{total_steps}"
        if self.font_small:
            p_surf = self.font_small.render(pill_txt, True, (0, 0, 0))
            pw = p_surf.get_width() + 14
            pygame.draw.rect(surface, border_col, (box_x + 12, box_y + 10, pw, 18), border_radius=3)
            surface.blit(p_surf, (box_x + 19, box_y + 12))

            # Title
            t_surf = self.font.render(title, True, (255, 255, 255))
            surface.blit(t_surf, (box_x + pw + 22, box_y + 10))

            # Instruction
            i_surf = self.font_small.render(instruction, True, (200, 225, 245))
            surface.blit(i_surf, (box_x + 14, box_y + 36))

            # Objective Goal
            g_col = (0, 255, 180) if completed else (255, 200, 40)
            g_surf = self.font_small.render(f"OBJECTIVE: {goal_text}", True, g_col)
            surface.blit(g_surf, (box_x + 14, box_y + 52))


class UIKeybindsMenu:
    """Interactive keybinding rebinding interface."""

    def __init__(self, config: GameConfig, on_back: Callable[[], Any]):
        self.config = config
        self.on_back = on_back
        self.listening_action: Optional[str] = None
        self.status_message = "Click any action key button to rebind. Press ESC to cancel."

        # Rebinding action rows
        self.actions = [
            ("move_e", "Move East"),
            ("move_ne", "Move North-East"),
            ("move_nw", "Move North-West"),
            ("move_w", "Move West"),
            ("move_sw", "Move South-West"),
            ("move_se", "Move South-East"),
            ("wait", "Wait / Hold Turn"),
            ("ability_1", "Entropy Pulse [1]"),
            ("ability_2", "Temporal Rewind [2]"),
            ("ability_3", "Entropy Anchor [3]"),
            ("ability_4", "Induced Collapse [4]"),
            ("ability_5", "Phase Shift [5]"),
            ("ability_6", "Entropy Siphon [6]"),
        ]

    def handle_event(self, event: pygame.event.Event, width: int, height: int) -> bool:
        # If listening for a keypress
        if self.listening_action:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.listening_action = None
                    self.status_message = "Rebinding cancelled."
                    return True
                key_name = pygame.key.name(event.key).lower()
                self.config.set_key_binding(self.listening_action, key_name)
                self.config.save("config.json")
                self.status_message = f"Bound '{self.listening_action}' to key [{key_name.upper()}]."
                self.listening_action = None
                return True
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self.listening_action = None
                self.status_message = "Rebinding cancelled."
                return True
            return True

        # Mouse clicks on action rows or utility buttons
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            cx = width // 2
            start_y = 100
            row_h = 32

            # Check action rows (2 columns)
            for idx, (action_key, _) in enumerate(self.actions):
                col = 0 if idx < 7 else 1
                row = idx if col == 0 else (idx - 7)
                bx = cx - 290 if col == 0 else cx + 110
                by = start_y + row * (row_h + 8)
                btn_rect = pygame.Rect(bx, by, 160, row_h)
                if btn_rect.collidepoint(event.pos):
                    self.listening_action = action_key
                    self.status_message = f"Press any key to assign to '{action_key}'..."
                    return True

            # Restore Defaults button
            rect_restore = pygame.Rect(cx - 200, height - 64, 180, 36)
            if rect_restore.collidepoint(event.pos):
                self.config.reset_key_bindings()
                self.config.save("config.json")
                self.status_message = "Keybindings restored to default mapping."
                return True

            # Back button
            rect_back = pygame.Rect(cx + 20, height - 64, 180, 36)
            if rect_back.collidepoint(event.pos):
                self.on_back()
                return True

        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.on_back()
            return True

        return False

    def draw(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        font_title: pygame.font.Font,
        font_small: pygame.font.Font,
    ) -> None:
        w, h = surface.get_size()
        surface.fill((8, 12, 20))

        # Title
        t_surf = font_title.render("INPUT CONFIGURATION - KEYBINDINGS", True, (0, 240, 255))
        surface.blit(t_surf, (w // 2 - t_surf.get_width() // 2, 35))

        # Status text
        s_col = (255, 200, 40) if self.listening_action else (160, 190, 220)
        s_surf = font_small.render(self.status_message, True, s_col)
        surface.blit(s_surf, (w // 2 - s_surf.get_width() // 2, 72))

        # Draw 2 columns of keybinding rows
        cx = w // 2
        start_y = 100
        row_h = 32
        mouse_pos = pygame.mouse.get_pos()

        for idx, (action_key, label) in enumerate(self.actions):
            col = 0 if idx < 7 else 1
            row = idx if col == 0 else (idx - 7)

            lbl_x = cx - 480 if col == 0 else cx - 80
            btn_x = cx - 290 if col == 0 else cx + 110
            y = start_y + row * (row_h + 8)

            # Label
            lbl_surf = font.render(label, True, (220, 235, 245))
            surface.blit(lbl_surf, (lbl_x, y + 6))

            # Button
            btn_rect = pygame.Rect(btn_x, y, 160, row_h)
            is_hovered = btn_rect.collidepoint(mouse_pos)
            is_listening = (self.listening_action == action_key)

            if is_listening:
                bg_col = (50, 20, 30)
                border_col = (255, 60, 120)
                txt = "PRESS KEY..."
            else:
                bg_col = (20, 35, 55) if is_hovered else (12, 18, 28)
                border_col = (255, 255, 255) if is_hovered else (0, 200, 255)
                key_str = self.config.get_key_name(action_key).upper()
                txt = f"[ {key_str} ]"

            pygame.draw.rect(surface, bg_col, btn_rect, border_radius=4)
            pygame.draw.rect(surface, border_col, btn_rect, width=2 if is_hovered or is_listening else 1, border_radius=4)

            btn_txt = font.render(txt, True, border_col)
            surface.blit(btn_txt, (btn_rect.centerx - btn_txt.get_width() // 2, btn_rect.centery - btn_txt.get_height() // 2))

        # Arrow keys hint note
        hint = "Note: Arrow keys (Left, Right, Up, Down, and Diagonals) and Mouse Clicks are also active by default."
        h_surf = font_small.render(hint, True, (0, 255, 180))
        surface.blit(h_surf, (w // 2 - h_surf.get_width() // 2, h - 100))

        # Restore Defaults & Back Buttons
        rect_restore = pygame.Rect(cx - 200, h - 64, 180, 36)
        hov_res = rect_restore.collidepoint(mouse_pos)
        pygame.draw.rect(surface, (25, 30, 45) if hov_res else (14, 18, 26), rect_restore, border_radius=4)
        pygame.draw.rect(surface, (255, 200, 40) if hov_res else (180, 140, 30), rect_restore, width=2 if hov_res else 1, border_radius=4)
        r_txt = font.render("RESTORE DEFAULTS", True, (255, 255, 255))
        surface.blit(r_txt, (rect_restore.centerx - r_txt.get_width() // 2, rect_restore.centery - r_txt.get_height() // 2))

        rect_back = pygame.Rect(cx + 20, h - 64, 180, 36)
        hov_back = rect_back.collidepoint(mouse_pos)
        pygame.draw.rect(surface, (25, 30, 45) if hov_back else (14, 18, 26), rect_back, border_radius=4)
        pygame.draw.rect(surface, (0, 240, 255) if hov_back else (0, 180, 200), rect_back, width=2 if hov_back else 1, border_radius=4)
        b_txt = font.render("BACK [ESC]", True, (255, 255, 255))
        surface.blit(b_txt, (rect_back.centerx - b_txt.get_width() // 2, rect_back.centery - b_txt.get_height() // 2))
