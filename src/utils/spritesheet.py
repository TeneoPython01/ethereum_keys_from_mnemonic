"""Utility: loads frames from a spritesheet image."""
import os
import pygame
from settings import TILE_SIZE


class SpritesheetLoader:
    """
    Slices a spritesheet PNG into individual frame surfaces.

    Usage::

        loader = SpritesheetLoader()
        frames = loader.load("assets/sprites/hero.png", 16, 16)
    """

    def load(
        self,
        path: str,
        frame_width: int = TILE_SIZE,
        frame_height: int = TILE_SIZE,
        colorkey=None,
    ) -> list:
        """
        Return a list of pygame.Surface frames sliced from the spritesheet.
        If the file is missing or unreadable, returns a single placeholder
        coloured surface so the caller never crashes.
        """
        if not os.path.exists(path):
            return [self._placeholder(frame_width, frame_height)]

        try:
            sheet = pygame.image.load(path).convert_alpha()
        except pygame.error:
            return [self._placeholder(frame_width, frame_height)]

        sheet_w, sheet_h = sheet.get_size()
        frames: list[pygame.Surface] = []

        for row in range(sheet_h // frame_height):
            for col in range(sheet_w // frame_width):
                rect = pygame.Rect(
                    col * frame_width,
                    row * frame_height,
                    frame_width,
                    frame_height,
                )
                frame = pygame.Surface((frame_width, frame_height), pygame.SRCALPHA)
                frame.blit(sheet, (0, 0), rect)
                if colorkey is not None:
                    frame.set_colorkey(colorkey)
                frames.append(frame)

        return frames if frames else [self._placeholder(frame_width, frame_height)]

    # ------------------------------------------------------------------
    @staticmethod
    def _placeholder(w: int, h: int) -> pygame.Surface:
        surf = pygame.Surface((w, h))
        surf.fill((180, 0, 180))   # magenta = obviously missing
        return surf
