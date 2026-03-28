"""Title / main-menu screen."""
import pygame
from src.states.base_state import BaseState
from settings import NATIVE_W, NATIVE_H, WHITE, DARK_GREEN, YELLOW, GREY


class TitleState(BaseState):
    def enter(self, **kwargs):
        self._alpha = 0          # used for a simple blink on the subtitle
        self._blink_timer = 0.0

    def exit(self):
        pass

    def handle_input(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            self.game.change_state("overworld")

    def update(self, dt: float):
        self._blink_timer += dt
        if self._blink_timer >= 0.6:
            self._blink_timer = 0.0
            self._alpha = 255 if self._alpha == 0 else 0

    def draw(self, surface):
        surface.fill(DARK_GREEN)

        # Draw a slightly lighter horizontal band for depth
        band = pygame.Surface((NATIVE_W, 60))
        band.fill((30, 100, 30))
        surface.blit(band, (0, NATIVE_H // 2 - 30))

        # Title text
        font_big = pygame.font.SysFont("monospace", 14, bold=True)
        font_sm  = pygame.font.SysFont("monospace", 8)

        title_surf = font_big.render("POST-PANDEMIC FANTASY", True, YELLOW)
        title_rect = title_surf.get_rect(center=(NATIVE_W // 2, NATIVE_H // 2 - 10))
        surface.blit(title_surf, title_rect)

        # Blinking subtitle
        if self._alpha > 0:
            sub_surf = font_sm.render("Press ENTER to Start", True, WHITE)
            sub_rect = sub_surf.get_rect(center=(NATIVE_W // 2, NATIVE_H // 2 + 20))
            surface.blit(sub_surf, sub_rect)

        # Footer
        footer = font_sm.render("(c) 2024  arrow keys / WASD to move", True, GREY)
        footer_rect = footer.get_rect(center=(NATIVE_W // 2, NATIVE_H - 12))
        surface.blit(footer, footer_rect)
