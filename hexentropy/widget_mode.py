"""
hexentropy.widget_mode
~~~~~~~~~~~~~~~~~~~~~~
Frameless, always-on-top desktop widget mode for Hex Entropy.
Enables running the game as a persistent desktop gadget/dashboard companion.
Features borderless Pygame window, OS-level topmost pinning, and mouse dragging.
"""

from __future__ import annotations
import sys
from typing import Tuple, Optional
import pygame

WIDGET_WIDTH = 480
WIDGET_HEIGHT = 520


def apply_always_on_top(screen: pygame.Surface) -> bool:
    """
    Set the Pygame window to HWND_TOPMOST on Windows or equivalent platform flags.
    Fails safely on non-supported platforms without crashing.
    """
    if sys.platform.startswith("win"):
        try:
            import ctypes
            hwnd = pygame.display.get_wm_info().get("window")
            if hwnd:
                HWND_TOPMOST = -1
                SWP_NOMOVE = 0x0002
                SWP_NOSIZE = 0x0001
                SWP_SHOWWINDOW = 0x0040
                ctypes.windll.user32.SetWindowPos(
                    hwnd,
                    HWND_TOPMOST,
                    0, 0, 0, 0,
                    SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW
                )
                return True
        except Exception:
            return False
    return False


class WidgetController:
    """
    Handles mouse drag events for borderless window positioning and widget controls.
    """

    def __init__(self):
        self.is_dragging = False
        self.drag_start_pos: Tuple[int, int] = (0, 0)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Allow clicking and dragging the top 28px title area to move the borderless window."""
        if sys.platform.startswith("win"):
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Top 28px header bar is draggable
                if event.pos[1] <= 28:
                    self.is_dragging = True
                    try:
                        import ctypes
                        # Native Windows window drag: WM_NCLBUTTONDOWN with HTCAPTION
                        hwnd = pygame.display.get_wm_info().get("window")
                        if hwnd:
                            WM_NCLBUTTONDOWN = 0x00A1
                            HTCAPTION = 0x0002
                            ctypes.windll.user32.ReleaseCapture()
                            ctypes.windll.user32.SendMessageW(hwnd, WM_NCLBUTTONDOWN, HTCAPTION, 0)
                            self.is_dragging = False
                            return True
                    except Exception:
                        pass
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                self.is_dragging = False

        return False


def setup_widget_window() -> Tuple[pygame.Surface, pygame.time.Clock]:
    """Initialize Pygame display in frameless NOFRAME widget mode."""
    pygame.init()
    flags = pygame.NOFRAME
    screen = pygame.display.set_mode((WIDGET_WIDTH, WIDGET_HEIGHT), flags)
    pygame.display.set_caption("Hex Entropy - Desktop Widget")
    apply_always_on_top(screen)
    clock = pygame.time.Clock()
    return screen, clock
