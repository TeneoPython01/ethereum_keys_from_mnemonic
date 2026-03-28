"""Battle HUD: draws HP/MP bars, command menu, enemy info, message log."""
from __future__ import annotations

import pygame


class BattleHUD:
    """
    Pure drawing helper; holds no game state.
    All methods accept a pygame.Surface and draw on it directly.
    """

    # Colour constants
    _BAR_BG       = (40,  40,  40)
    _HP_HIGH      = (60,  200, 60)
    _HP_MID       = (220, 200, 30)
    _HP_LOW       = (220, 50,  50)
    _MP_COLOR     = (60,  100, 220)
    _BORDER       = (180, 180, 180)
    _MENU_BG      = (20,  20,  40)
    _MENU_SEL_BG  = (60,  60, 120)
    _TEXT_COLOR   = (240, 240, 240)
    _LOG_BG       = (10,  10,  20)

    def __init__(self):
        self._font_sm  = pygame.font.SysFont("monospace", 7)
        self._font_med = pygame.font.SysFont("monospace", 8)

    # ------------------------------------------------------------------
    # HP bar
    # ------------------------------------------------------------------

    def draw_hp_bar(
        self,
        surface: pygame.Surface,
        current: int,
        maximum: int,
        x: int,
        y: int,
        width: int = 60,
        height: int = 5,
    ) -> None:
        ratio = max(0.0, current / max(1, maximum))
        if ratio > 0.5:
            color = self._HP_HIGH
        elif ratio > 0.25:
            color = self._HP_MID
        else:
            color = self._HP_LOW

        pygame.draw.rect(surface, self._BAR_BG, (x, y, width, height))
        fill_w = int(width * ratio)
        if fill_w > 0:
            pygame.draw.rect(surface, color, (x, y, fill_w, height))
        pygame.draw.rect(surface, self._BORDER, (x, y, width, height), 1)

    # ------------------------------------------------------------------
    # Player info
    # ------------------------------------------------------------------

    def draw_player_info(
        self,
        surface: pygame.Surface,
        player,
        x: int,
        y: int,
    ) -> None:
        # Name + level
        name_surf = self._font_med.render(
            f"LV{player.level} {getattr(player, 'name', 'Hero')}", True, self._TEXT_COLOR
        )
        surface.blit(name_surf, (x, y))

        # HP row
        hp_label = self._font_sm.render(
            f"HP {player.hp:>3}/{player.max_hp:<3}", True, self._TEXT_COLOR
        )
        surface.blit(hp_label, (x, y + 10))
        self.draw_hp_bar(surface, player.hp, player.max_hp, x + 60, y + 11, 60, 5)

        # MP row
        mp_label = self._font_sm.render(
            f"MP {player.mp:>3}/{player.max_mp:<3}", True, self._MP_COLOR
        )
        surface.blit(mp_label, (x, y + 18))
        pygame.draw.rect(surface, self._BAR_BG,   (x + 60, y + 19, 60, 5))
        mp_fill = int(60 * player.mp / max(1, player.max_mp))
        if mp_fill > 0:
            pygame.draw.rect(surface, self._MP_COLOR, (x + 60, y + 19, mp_fill, 5))
        pygame.draw.rect(surface, self._BORDER,   (x + 60, y + 19, 60, 5), 1)

    # ------------------------------------------------------------------
    # Enemy info
    # ------------------------------------------------------------------

    def draw_enemy_info(
        self,
        surface: pygame.Surface,
        enemy,
        x: int,
        y: int,
    ) -> None:
        name_surf = self._font_sm.render(enemy.name, True, self._TEXT_COLOR)
        surface.blit(name_surf, (x, y))
        self.draw_hp_bar(surface, enemy.hp, enemy.max_hp, x, y + 9, 48, 4)

    # ------------------------------------------------------------------
    # Command menu
    # ------------------------------------------------------------------

    def draw_command_menu(
        self,
        surface: pygame.Surface,
        commands: list[str],
        selected_idx: int,
        x: int,
        y: int,
    ) -> None:
        item_h = 10
        width  = 56
        total_h = len(commands) * item_h + 4

        pygame.draw.rect(surface, self._MENU_BG, (x - 2, y - 2, width, total_h))
        pygame.draw.rect(surface, self._BORDER,  (x - 2, y - 2, width, total_h), 1)

        for i, cmd in enumerate(commands):
            iy = y + i * item_h
            if i == selected_idx:
                pygame.draw.rect(surface, self._MENU_SEL_BG, (x - 2, iy, width, item_h))
                prefix = ">"
            else:
                prefix = " "
            label = self._font_sm.render(f"{prefix}{cmd}", True, self._TEXT_COLOR)
            surface.blit(label, (x, iy))

    # ------------------------------------------------------------------
    # Message log
    # ------------------------------------------------------------------

    def draw_message_log(
        self,
        surface: pygame.Surface,
        messages: list[str],
        x: int,
        y: int,
        width: int = 200,
    ) -> None:
        visible = messages[-2:] if len(messages) >= 2 else messages
        h = len(visible) * 10 + 4
        pygame.draw.rect(surface, self._LOG_BG, (x - 2, y - 2, width, h))

        for i, msg in enumerate(visible):
            surf = self._font_sm.render(msg[:36], True, self._TEXT_COLOR)
            surface.blit(surf, (x, y + i * 10))
