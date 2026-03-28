"""Camera system: follows a target and clamps to map bounds."""
import pygame
from settings import NATIVE_W, NATIVE_H


class Camera:
    """
    Computes the world→screen offset so the player stays centred.
    The offset is clamped so the camera never reveals area outside the map.
    """

    def __init__(self):
        self.offset = pygame.Vector2(0.0, 0.0)

    def update(
        self,
        target_center: pygame.Vector2,
        map_width_px: int,
        map_height_px: int,
    ):
        """
        Recalculate offset to centre on *target_center*.

        Args:
            target_center: world-space centre of the object to follow.
            map_width_px:  total map width in pixels.
            map_height_px: total map height in pixels.
        """
        # Desired camera top-left so target is centred in the viewport
        x = target_center.x - NATIVE_W / 2
        y = target_center.y - NATIVE_H / 2

        # Clamp so the camera never goes outside the map
        x = max(0.0, min(x, float(map_width_px  - NATIVE_W)))
        y = max(0.0, min(y, float(map_height_px - NATIVE_H)))

        self.offset.x = x
        self.offset.y = y
