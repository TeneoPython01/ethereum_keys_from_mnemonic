"""NPC entity for town maps."""
from __future__ import annotations

import pygame
from settings import TILE_SIZE, GREEN


class NPC(pygame.sprite.Sprite):
    """A non-player character placed on a town map tile."""

    _COLOR = (80, 200, 80)   # green-ish

    def __init__(self, npc_id: str, col: int, row: int, tile_size: int = TILE_SIZE):
        super().__init__()
        self.npc_id = npc_id
        self.col    = col
        self.row    = row
        self.facing = "down"

        size = tile_size - 4
        self.image = pygame.Surface((size, size))
        self.image.fill(self._COLOR)
        pygame.draw.rect(self.image, (40, 120, 40), self.image.get_rect(), 1)

        self.rect = self.image.get_rect(
            topleft=(col * tile_size + 2, row * tile_size + 2)
        )

    # ------------------------------------------------------------------

    def get_interaction_rect(self) -> pygame.Rect:
        """Expanded rect used to detect player proximity for interaction."""
        return self.rect.inflate(TILE_SIZE * 2, TILE_SIZE * 2)

    def draw(self, surface: pygame.Surface, camera_offset: pygame.Vector2) -> None:
        dest = (self.rect.x - int(camera_offset.x), self.rect.y - int(camera_offset.y))
        surface.blit(self.image, dest)
