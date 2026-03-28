"""TextBox widget with typewriter reveal effect."""
from __future__ import annotations

import pygame
from settings import WHITE


class TextBox:
    """
    A bordered text box that reveals text character by character.

    Parameters
    ----------
    text             : full string to display
    x, y             : top-left position
    width, height    : dimensions of the box
    font_size        : monospace font size
    typewriter_speed : characters per second to reveal
    """

    _BG     = (10, 10, 30)
    _BORDER = (180, 180, 200)
    _TEXT   = (240, 240, 240)

    def __init__(
        self,
        text: str,
        x: int,
        y: int,
        width: int,
        height: int,
        font_size: int = 7,
        typewriter_speed: float = 30.0,
    ):
        self.x      = x
        self.y      = y
        self.width  = width
        self.height = height
        self._speed = typewriter_speed
        self._font  = pygame.font.SysFont("monospace", font_size)

        self._full_text  = text
        self._visible    = 0.0   # fractional number of chars revealed
        self._done       = False  # True when advance() signals completion

        self._lines: list[str] = self._wrap(text, width - 8)

    # ------------------------------------------------------------------
    # Word wrap
    # ------------------------------------------------------------------

    def _wrap(self, text: str, max_px: int) -> list[str]:
        """Break text into lines that fit within max_px pixels."""
        lines: list[str] = []
        for paragraph in text.split("\n"):
            words = paragraph.split(" ")
            current = ""
            for word in words:
                test = (current + " " + word).strip()
                if self._font.size(test)[0] <= max_px:
                    current = test
                else:
                    if current:
                        lines.append(current)
                    current = word
            if current:
                lines.append(current)
        return lines if lines else [""]

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def is_complete(self) -> bool:
        """True when all text has been revealed."""
        return int(self._visible) >= len(self._full_text)

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt: float) -> None:
        """Advance the typewriter by dt seconds."""
        if not self.is_complete:
            self._visible = min(len(self._full_text), self._visible + self._speed * dt)

    # ------------------------------------------------------------------
    # Advance
    # ------------------------------------------------------------------

    def advance(self) -> bool:
        """
        If not complete: skip to full text.
        If complete: return True (signals caller to close/continue).
        Returns True when the box should be dismissed.
        """
        if self.is_complete:
            self._done = True
            return True
        self._visible = float(len(self._full_text))
        return False

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the bordered box with the partially-revealed text."""
        pygame.draw.rect(surface, self._BG,     (self.x, self.y, self.width, self.height))
        pygame.draw.rect(surface, self._BORDER, (self.x, self.y, self.width, self.height), 1)

        # Build the visible substring
        visible_str = self._full_text[: int(self._visible)]
        # Re-wrap visible portion
        vis_lines = self._wrap(visible_str, self.width - 8)

        line_h = self._font.get_linesize()
        for i, line in enumerate(vis_lines):
            ty = self.y + 4 + i * line_h
            if ty + line_h > self.y + self.height:
                break
            surf = self._font.render(line, True, self._TEXT)
            surface.blit(surf, (self.x + 4, ty))
