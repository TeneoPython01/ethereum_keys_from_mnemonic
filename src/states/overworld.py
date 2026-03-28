"""Overworld exploration state."""
import json
import random
import pygame
from src.states.base_state import BaseState
from src.utils.tilemap import TileMap
from src.entities.player import Player
from src.entities.enemy import Enemy
from src.systems.camera import Camera
from src.systems.encounter import EncounterSystem
from settings import (
    NATIVE_W, NATIVE_H, TILE_SIZE, WHITE, BLACK,
    ENCOUNTER_STEP_MIN, ENCOUNTER_STEP_MAX,
)

MAP_PATH       = "assets/maps/overworld.txt"
ENEMIES_PATH   = "data/enemies.json"
ENCOUNTERS_PATH = "data/encounters.json"


class OverworldState(BaseState):
    def enter(self, **kwargs):
        self.tilemap = TileMap(MAP_PATH)
        col, row = self.tilemap.player_spawn
        self.player = Player(col, row)
        self.camera = Camera()

        # ------------------------------------------------------------------
        # Encounter system
        # ------------------------------------------------------------------
        self._encounter = EncounterSystem(ENCOUNTER_STEP_MIN, ENCOUNTER_STEP_MAX)
        try:
            self._encounter.load_encounters(ENCOUNTERS_PATH)
        except Exception as exc:
            print(f"[Overworld] Could not load encounters: {exc}")

        # Pre-load enemy data for quick lookup
        self._enemy_data: dict[str, dict] = {}
        try:
            with open(ENEMIES_PATH, "r", encoding="utf-8") as fh:
                for entry in json.load(fh)["enemies"]:
                    self._enemy_data[entry["id"]] = entry
        except Exception as exc:
            print(f"[Overworld] Could not load enemy data: {exc}")

        self._font = pygame.font.SysFont("monospace", 8)

    def exit(self):
        pass

    def handle_input(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.game.change_state("pause_menu")

    def update(self, dt: float):
        keys = pygame.key.get_pressed()
        distance = self.player.update(dt, keys, self.tilemap.wall_tiles)

        # Camera follows player
        self.camera.update(
            self.player.center,
            self.tilemap.pixel_width,
            self.tilemap.pixel_height,
        )

        # Check for town-entrance collision
        player_rect = self.player.rect
        for tile in self.tilemap.town_entrances:
            if player_rect.colliderect(tile.rect):
                self.game.change_state("town")
                return

        # Accumulate steps only while on encounter tiles
        on_encounter = any(
            player_rect.colliderect(t.rect)
            for t in self.tilemap.encounter_tiles
        )
        if on_encounter and distance > 0:
            enemy_ids = self._encounter.on_step("grasslands", distance)
            if enemy_ids:
                enemies = self._build_enemies(enemy_ids)
                if enemies:
                    self.game.change_state(
                        "battle", player=self.player, enemies=enemies
                    )
                    return

    def _build_enemies(self, enemy_ids: list[str]) -> list:
        """Instantiate Enemy objects from a list of IDs."""
        result = []
        for eid in enemy_ids:
            data = self._enemy_data.get(eid)
            if data:
                import copy
                entry = copy.deepcopy(data)
                entry["hp"] = entry["max_hp"]
                result.append(Enemy(entry))
            else:
                print(f"[Overworld] Unknown enemy ID: {eid}")
        return result

    def draw(self, surface: pygame.Surface):
        surface.fill(BLACK)
        self.tilemap.draw(surface, self.camera.offset)
        self.player.draw(surface, self.camera.offset)

        # HUD label
        label = self._font.render("OVERWORLD", True, WHITE)
        surface.blit(label, (4, 4))
