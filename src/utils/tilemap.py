"""Utility: loads a plain-text tile map and builds sprite groups from it."""
import os
import pygame
from settings import TILE_SIZE, TILE_WALL_COLOR, TILE_FLOOR_COLOR, TILE_GRASS_COLOR, TILE_TOWN_COLOR, TILE_NPC_COLOR


# Tile legend
TILE_CHARS = {
    "W": "wall",
    ".": "floor",
    "P": "floor",    # player spawn (treated as floor)
    "G": "grass",    # encounter zone
    "T": "town",     # town entrance
    "N": "floor",    # NPC position (floor underneath)
}

TILE_COLORS = {
    "wall":  TILE_WALL_COLOR,
    "floor": TILE_FLOOR_COLOR,
    "grass": TILE_GRASS_COLOR,
    "town":  TILE_TOWN_COLOR,
    "npc":   TILE_NPC_COLOR,
}


class Tile(pygame.sprite.Sprite):
    """A single map tile sprite."""

    def __init__(self, tile_type: str, col: int, row: int):
        super().__init__()
        self.tile_type = tile_type
        self.col = col
        self.row = row
        self.image = pygame.Surface((TILE_SIZE, TILE_SIZE))
        self.image.fill(TILE_COLORS.get(tile_type, (0, 0, 0)))
        # Draw a subtle 1-px border so tiles are distinguishable
        pygame.draw.rect(self.image, (0, 0, 0), self.image.get_rect(), 1)
        self.rect = self.image.get_rect(
            topleft=(col * TILE_SIZE, row * TILE_SIZE)
        )


class TileMap:
    """
    Parses a plain-text map file and exposes sprite groups plus metadata.

    Tile characters:
      W – wall (solid)
      . – floor (walkable)
      P – player spawn (walkable)
      G – grass / encounter zone (walkable)
      T – town entrance (walkable, triggers state change)
      N – NPC spawn marker (walkable, NPC placed on top)
    """

    def __init__(self, map_path: str):
        self.tiles: list[list[Tile]] = []
        self.cols = 0
        self.rows = 0
        self.player_spawn: tuple[int, int] = (1, 1)  # (col, row) fallback

        # Sprite groups
        self.all_tiles      = pygame.sprite.Group()
        self.wall_tiles     = pygame.sprite.Group()
        self.floor_tiles    = pygame.sprite.Group()
        self.encounter_tiles = pygame.sprite.Group()
        self.town_entrances = pygame.sprite.Group()
        self.npc_spawns     = pygame.sprite.Group()

        self._load(map_path)

    # ------------------------------------------------------------------
    def _load(self, path: str):
        if not os.path.exists(path):
            # Generate a tiny fallback map so the game still boots
            self._build_fallback()
            return

        with open(path, "r") as fh:
            lines = [line.rstrip("\n") for line in fh.readlines()]

        self.rows = len(lines)
        self.cols = max(len(line) for line in lines) if lines else 1

        for row, line in enumerate(lines):
            row_tiles: list[Tile] = []
            for col, ch in enumerate(line):
                tile_type = TILE_CHARS.get(ch, "floor")
                tile = Tile(tile_type, col, row)
                row_tiles.append(tile)
                self.all_tiles.add(tile)

                if tile_type == "wall":
                    self.wall_tiles.add(tile)
                elif tile_type in ("floor",):
                    self.floor_tiles.add(tile)
                elif tile_type == "grass":
                    self.encounter_tiles.add(tile)
                    self.floor_tiles.add(tile)
                elif tile_type == "town":
                    self.town_entrances.add(tile)
                    self.floor_tiles.add(tile)

                if ch == "P":
                    self.player_spawn = (col, row)
                elif ch == "N":
                    self.npc_spawns.add(tile)

            self.tiles.append(row_tiles)

    def _build_fallback(self):
        """3×3 minimal map so the game never crashes on missing file."""
        self.cols = 3
        self.rows = 3
        for row in range(3):
            row_tiles = []
            for col in range(3):
                ch = "W" if (row == 0 or col == 0 or row == 2 or col == 2) else "."
                tile = Tile(TILE_CHARS.get(ch, "floor"), col, row)
                row_tiles.append(tile)
                self.all_tiles.add(tile)
                if ch == "W":
                    self.wall_tiles.add(tile)
                else:
                    self.floor_tiles.add(tile)
            self.tiles.append(row_tiles)
        self.player_spawn = (1, 1)

    # ------------------------------------------------------------------
    @property
    def pixel_width(self) -> int:
        return self.cols * TILE_SIZE

    @property
    def pixel_height(self) -> int:
        return self.rows * TILE_SIZE

    def get_tile_at(self, col: int, row: int):
        """Return the Tile at grid position, or None if out of bounds."""
        if 0 <= row < len(self.tiles) and 0 <= col < len(self.tiles[row]):
            return self.tiles[row][col]
        return None

    def draw(self, surface: pygame.Surface, camera_offset: pygame.Vector2):
        """Draw all tiles shifted by camera_offset."""
        ox, oy = int(camera_offset.x), int(camera_offset.y)
        for tile in self.all_tiles:
            dest = (tile.rect.x - ox, tile.rect.y - oy)
            surface.blit(tile.image, dest)
