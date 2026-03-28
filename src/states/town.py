"""Town exploration state – Phase 4 full implementation."""
from __future__ import annotations

import pygame
from src.states.base_state import BaseState
from src.utils.tilemap import TileMap
from src.entities.player import Player
from src.entities.npc import NPC
from src.systems.camera import Camera
from src.ui.hud import HUD
from settings import (
    BLACK, WHITE, YELLOW, NATIVE_W, NATIVE_H, TILE_SIZE,
)

# Per-town NPC character → npc_id mapping
_NPC_MAPS: dict[str, dict[str, str]] = {
    "ashenvale": {
        "1": "ashenvale_elder",
        "2": "ashenvale_merchant",
        "3": "ashenvale_innkeeper",
        "4": "tutorial_npc",
    },
    "ironhaven": {
        "1": "ironhaven_blacksmith",
        "2": "ironhaven_innkeeper",
    },
    "willowmere": {
        "1": "willowmere_healer",
        "2": "willowmere_merchant",
    },
}

_INN_COSTS: dict[str, int] = {
    "ashenvale": 50,
    "ironhaven": 100,
    "willowmere": 75,
}

_TOWN_NAMES: dict[str, str] = {
    "ashenvale": "Ashenvale",
    "ironhaven": "Ironhaven",
    "willowmere": "Willowmere",
}


class TownState(BaseState):
    """Full town state: tilemap, NPCs, shops, inn, camera, HUD."""

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def enter(self, **kwargs):
        self._town_id  = kwargs.get("town_id", "ashenvale")
        self._map_path = kwargs.get("map_path", f"assets/maps/{self._town_id}.txt")
        self._player: Player = kwargs.get("player")  # type: ignore[assignment]

        self._tilemap = TileMap(self._map_path)

        # Position or create player at spawn
        col, row = self._tilemap.player_spawn
        if self._player is None:
            self._player = Player(col, row)
        else:
            self._player.x = float(col * TILE_SIZE)
            self._player.y = float(row * TILE_SIZE)
            self._player.rect.topleft = (int(self._player.x), int(self._player.y))

        # Parse NPCs and special tiles from raw map
        self._npcs:       list[NPC]         = []
        self._shop_rects: list[pygame.Rect] = []
        self._inn_rects:  list[pygame.Rect] = []
        self._parse_town_map()

        # Blocking group: walls + NPC sprites (player can't walk through)
        self._blocking = pygame.sprite.Group()
        for sprite in self._tilemap.wall_tiles:
            self._blocking.add(sprite)
        for npc in self._npcs:
            self._blocking.add(npc)

        self._camera = Camera()
        self._font    = pygame.font.SysFont("monospace", 8)
        self._font_sm = pygame.font.SysFont("monospace", 7)

        # Inn prompt state
        self._inn_active  = False
        self._inn_cursor  = 0       # 0 = Yes, 1 = No
        self._inn_msg     = ""
        self._inn_msg_timer = 0.0

        # Cooldown prevents immediate re-trigger when returning from shop/dialog
        self._trigger_cooldown = 0.5

        # HUD
        self._hud = HUD()
        self._hud.set_area_name(_TOWN_NAMES.get(self._town_id, self._town_id.title()))

    def exit(self):
        pass

    # ------------------------------------------------------------------
    # Map parsing
    # ------------------------------------------------------------------

    def _parse_town_map(self) -> None:
        try:
            with open(self._map_path, "r") as fh:
                lines = fh.readlines()
        except Exception as exc:
            print(f"[Town] Cannot parse map: {exc}")
            return

        npc_map = _NPC_MAPS.get(self._town_id, {})
        for row, line in enumerate(lines):
            line = line.rstrip("\n")
            for col, ch in enumerate(line):
                if ch.isdigit() and ch != "0":
                    npc_id = npc_map.get(ch)
                    if npc_id:
                        self._npcs.append(NPC(npc_id, col, row, TILE_SIZE))
                elif ch == "S":
                    self._shop_rects.append(
                        pygame.Rect(col * TILE_SIZE, row * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    )
                elif ch == "I":
                    self._inn_rects.append(
                        pygame.Rect(col * TILE_SIZE, row * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    )

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_input(self, event):
        if event.type != pygame.KEYDOWN:
            return
        key = event.key

        # Inn yes/no prompt captures all input
        if self._inn_active:
            if key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d):
                self._inn_cursor = 1 - self._inn_cursor
            elif key in (pygame.K_RETURN, pygame.K_z):
                self._resolve_inn()
            elif key == pygame.K_ESCAPE:
                self._inn_active = False
            return

        if key == pygame.K_ESCAPE:
            self.game.push_state("pause_menu", player=self._player)
        elif key in (pygame.K_RETURN, pygame.K_z):
            self._try_interact()

    def _try_interact(self) -> None:
        for npc in self._npcs:
            if npc.get_interaction_rect().colliderect(self._player.rect):
                self.game.push_state(
                    "dialog",
                    npc_id=npc.npc_id,
                    player=self._player,
                )
                self._trigger_cooldown = 0.3
                return

    def _resolve_inn(self) -> None:
        self._inn_active = False
        if self._inn_cursor == 0:   # Yes
            cost = _INN_COSTS.get(self._town_id, 50)
            if self._player.gold >= cost:
                self._player.gold -= cost
                self._player.hp = self._player.max_hp
                self._player.mp = self._player.max_mp
                self._inn_msg = f"You rested well! (-{cost}G)"
            else:
                self._inn_msg = "Not enough gold!"
            self._inn_msg_timer = 2.5
        self._trigger_cooldown = 0.5

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt: float):
        if self._inn_active:
            return

        if self._inn_msg_timer > 0:
            self._inn_msg_timer -= dt

        if self._trigger_cooldown > 0:
            self._trigger_cooldown -= dt

        keys = pygame.key.get_pressed()
        self._player.update(dt, keys, self._blocking)

        self._camera.update(
            self._player.center,
            self._tilemap.pixel_width,
            self._tilemap.pixel_height,
        )

        if self._trigger_cooldown <= 0:
            # Shop trigger
            for r in self._shop_rects:
                if self._player.rect.colliderect(r):
                    self._trigger_cooldown = 0.5
                    self.game.push_state(
                        "shop",
                        shop_id=f"{self._town_id}_shop",
                        player=self._player,
                    )
                    return

            # Inn trigger
            for r in self._inn_rects:
                if self._player.rect.colliderect(r):
                    self._inn_active = True
                    self._inn_cursor = 0
                    return

        # Exit: player walks into bottom-row floor gap
        p_row = int(self._player.y) // TILE_SIZE
        if p_row >= self._tilemap.rows - 1:
            p_col = int(self._player.x) // TILE_SIZE
            tile = self._tilemap.get_tile_at(p_col, p_row)
            if tile and tile.tile_type == "floor":
                self.game.change_state("overworld", player=self._player)
                return

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------

    def draw(self, surface: pygame.Surface):
        surface.fill(BLACK)
        self._tilemap.draw(surface, self._camera.offset)

        for npc in self._npcs:
            npc.draw(surface, self._camera.offset)

        self._player.draw(surface, self._camera.offset)

        self._hud.draw(surface, self._player)

        if self._inn_active:
            self._draw_inn_prompt(surface)

        if self._inn_msg_timer > 0:
            ms = self._font_sm.render(self._inn_msg, True, YELLOW)
            surface.blit(ms, ms.get_rect(centerx=NATIVE_W // 2, bottom=NATIVE_H - 4))

    def _draw_inn_prompt(self, surface: pygame.Surface) -> None:
        cost = _INN_COSTS.get(self._town_id, 50)
        box = pygame.Rect(20, 148, 216, 52)
        pygame.draw.rect(surface, (10, 10, 30), box)
        pygame.draw.rect(surface, (180, 180, 200), box, 1)

        txt = self._font.render(f"Rest here for {cost} gold?", True, WHITE)
        surface.blit(txt, (box.x + 6, box.y + 8))

        options = ["Yes", "No"]
        for i, opt in enumerate(options):
            ox = box.x + 50 + i * 70
            oy = box.y + 30
            color = YELLOW if i == self._inn_cursor else WHITE
            if i == self._inn_cursor:
                pygame.draw.rect(surface, (60, 60, 120), (ox - 3, oy - 2, 32, 14))
            surface.blit(self._font.render(opt, True, color), (ox, oy))
