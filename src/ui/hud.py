"""Overworld HUD: HP/MP bars, area name, level and gold."""
from __future__ import annotations

import pygame
from settings import WHITE, GREEN, YELLOW, NATIVE_W, NATIVE_H


class HUD:
    """Minimal overworld HUD drawn on the native surface."""

    _BAR_BG   = (40,  40,  40)
    _HP_HIGH  = (60,  200, 60)
    _HP_MID   = (220, 200, 30)
    _HP_LOW   = (220, 50,  50)
    _MP_COLOR = (60,  100, 220)
    _BORDER   = (180, 180, 180)
    _OVERLAY  = (0, 0, 0, 140)

    def __init__(self):
        self._font_sm  = pygame.font.SysFont("monospace", 7)
        self._font_med = pygame.font.SysFont("monospace", 8, bold=True)
        self._area_name: str = ""

    def set_area_name(self, name: str) -> None:
        self._area_name = name

    def draw(self, surface: pygame.Surface, player) -> None:
        """Draw the minimal overworld HUD."""
        self._draw_hp_mp(surface, player)
        self._draw_area_name(surface)
        self._draw_level_gold(surface, player)

    def _draw_hp_mp(self, surface: pygame.Surface, player) -> None:
        x, y = 4, NATIVE_H - 22
        bar_w = 50

        # HP label + bar
        hp_r = max(0.0, player.hp / max(1, player.max_hp))
        hp_color = (self._HP_HIGH if hp_r > 0.5 else
                    self._HP_MID  if hp_r > 0.25 else self._HP_LOW)
        hp_lbl = self._font_sm.render(f"HP{player.hp:>3}", True, WHITE)
        surface.blit(hp_lbl, (x, y))
        pygame.draw.rect(surface, self._BAR_BG, (x + 28, y + 1, bar_w, 5))
        fw = int(bar_w * hp_r)
        if fw > 0:
            pygame.draw.rect(surface, hp_color, (x + 28, y + 1, fw, 5))
        pygame.draw.rect(surface, self._BORDER, (x + 28, y + 1, bar_w, 5), 1)

        # MP label + bar
        mp_r = max(0.0, player.mp / max(1, player.max_mp))
        mp_lbl = self._font_sm.render(f"MP{player.mp:>3}", True, self._MP_COLOR)
        surface.blit(mp_lbl, (x, y + 10))
        pygame.draw.rect(surface, self._BAR_BG, (x + 28, y + 11, bar_w, 5))
        fw2 = int(bar_w * mp_r)
        if fw2 > 0:
            pygame.draw.rect(surface, self._MP_COLOR, (x + 28, y + 11, fw2, 5))
        pygame.draw.rect(surface, self._BORDER, (x + 28, y + 11, bar_w, 5), 1)

    def _draw_area_name(self, surface: pygame.Surface) -> None:
        if not self._area_name:
            return
        s = self._font_med.render(self._area_name, True, WHITE)
        r = s.get_rect(centerx=NATIVE_W // 2, y=4)
        surface.blit(s, r)

    def _draw_level_gold(self, surface: pygame.Surface, player) -> None:
        txt = f"LV{player.level}  G{player.gold}"
        s = self._font_sm.render(txt, True, YELLOW)
        r = s.get_rect(right=NATIVE_W - 4, bottom=NATIVE_H - 4)
        surface.blit(s, r)
