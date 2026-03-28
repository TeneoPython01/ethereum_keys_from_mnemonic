"""Game-Over state."""
import pygame
from src.states.base_state import BaseState
from settings import WHITE, RED, NATIVE_W, NATIVE_H


class GameOverState(BaseState):
    def enter(self, **kwargs):
        self._font = pygame.font.SysFont("monospace", 14, bold=True)
        self._sub  = pygame.font.SysFont("monospace", 8)

    def exit(self):
        pass

    def handle_input(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                self.game.change_state("title")

    def update(self, dt: float):
        pass

    def draw(self, surface: pygame.Surface):
        surface.fill((140, 0, 0))
        lbl = self._font.render("GAME  OVER", True, WHITE)
        surface.blit(lbl, lbl.get_rect(center=(NATIVE_W // 2, NATIVE_H // 2 - 10)))
        hint = self._sub.render("Press ENTER to return to title", True, WHITE)
        surface.blit(hint, hint.get_rect(center=(NATIVE_W // 2, NATIVE_H // 2 + 16)))
