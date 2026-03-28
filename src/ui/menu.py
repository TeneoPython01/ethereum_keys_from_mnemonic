"""Reusable scrollable menu widget."""
from __future__ import annotations

import pygame
from settings import WHITE, YELLOW, BLACK


class Menu:
    """
    A simple bordered menu box with a cursor.

    Parameters
    ----------
    options     : list of strings to display
    x, y        : top-left position on the native surface
    width       : pixel width of the menu box
    item_height : pixel height of each row
    font_size   : size for pygame.font.SysFont("monospace", ...)
    """

    _BG      = (20, 20, 40)
    _BORDER  = (180, 180, 200)
    _SEL_BG  = (60, 60, 120)
    _TEXT    = (240, 240, 240)
    _CURSOR  = (255, 230, 50)   # YELLOW

    def __init__(
        self,
        options: list[str],
        x: int,
        y: int,
        width: int,
        item_height: int = 10,
        font_size: int = 7,
    ):
        self.options     = options
        self.x           = x
        self.y           = y
        self.width       = width
        self.item_height = item_height
        self._idx        = 0
        self._font       = pygame.font.SysFont("monospace", font_size)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def selected_index(self) -> int:
        return self._idx

    @selected_index.setter
    def selected_index(self, value: int):
        if self.options:
            self._idx = value % len(self.options)

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_input(self, event: pygame.event.Event):
        """
        Process a KEYDOWN event.
        Returns the selected option string on RETURN/z, None otherwise.
        """
        if event.type != pygame.KEYDOWN or not self.options:
            return None
        if event.key in (pygame.K_UP, pygame.K_w):
            self._idx = (self._idx - 1) % len(self.options)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self._idx = (self._idx + 1) % len(self.options)
        elif event.key in (pygame.K_RETURN, pygame.K_z):
            return self.options[self._idx]
        return None

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the bordered menu box with all options and cursor."""
        total_h = len(self.options) * self.item_height + 4
        pygame.draw.rect(surface, self._BG,     (self.x - 2, self.y - 2, self.width, total_h))
        pygame.draw.rect(surface, self._BORDER, (self.x - 2, self.y - 2, self.width, total_h), 1)

        for i, option in enumerate(self.options):
            iy = self.y + i * self.item_height
            if i == self._idx:
                pygame.draw.rect(surface, self._SEL_BG, (self.x - 2, iy, self.width, self.item_height))
                prefix = ">"
                color  = self._CURSOR
            else:
                prefix = " "
                color  = self._TEXT
            label = self._font.render(f"{prefix}{option}", True, color)
            surface.blit(label, (self.x, iy))
