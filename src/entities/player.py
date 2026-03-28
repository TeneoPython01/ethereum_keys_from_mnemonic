"""Player entity: stats, movement, collision, inventory, battle methods."""
from __future__ import annotations

import json
import pygame
from settings import TILE_SIZE, PLAYER_SPEED, BLUE


class Player:
    """
    Represents the player character.

    Movement is done in world-pixel coordinates (floats).
    Collision is resolved axis-by-axis (x then y) against wall_tiles.
    """

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------
    def __init__(self, col: int, row: int):
        # World position (top-left of sprite, float precision)
        self.x = float(col * TILE_SIZE)
        self.y = float(row * TILE_SIZE)

        # Visual size (placeholder rectangle)
        self.width  = 12
        self.height = 12

        # Core stats
        self.hp     = 100
        self.max_hp = 100
        self.mp     = 30
        self.max_mp = 30
        self.level  = 1
        self.exp    = 0

        # Battle stats
        self.str_  = 10   # physical attack
        self.def_  = 8    # physical defence
        self.mag   = 8    # magic attack
        self.mdf   = 6    # magic defence
        self.spd   = 10   # speed / agility
        self.lck   = 5    # luck

        # Base stats (unmodified by equipment; updated on level-up)
        self._base_str = self.str_
        self._base_def = self.def_
        self._base_mag = self.mag
        self._base_mdf = self.mdf
        self._base_spd = self.spd
        self._base_lck = self.lck

        # Equipment bonus caches (set by InventorySystem.recalculate_stats)
        self._equip_atk = 0
        self._equip_def = 0

        # Equipment (item_id strings or None) — start with basic gear
        self.weapon    = "short_sword"
        self.shield    = None
        self.helmet    = None
        self.armor     = "leather_armor"
        self.accessory = None

        # Inventory: list of dicts {"item_id": str, "qty": int}
        self.inventory: list[dict] = [{"item_id": "potion", "qty": 3}]

        # Known spell IDs — start with cure and scan
        self.spells: list[str] = ["cure", "scan"]

        # Apply initial equipment bonuses
        self._equip_atk = 15  # short_sword atk
        self._equip_def = 8   # leather_armor def

        self.gold = 200

        # Facing direction for animation selection
        self.facing = "down"

        # Step counter for random encounters
        self.step_count: float = 0.0

        # Active status effects: name → turns remaining
        self.status_effects: dict[str, int] = {}

        # Display name (used by battle HUD)
        self.name = "Hero"

        # Placeholder surface (blue rectangle)
        self.image = pygame.Surface((self.width, self.height))
        self.image.fill(BLUE)

        self.rect = pygame.Rect(
            int(self.x), int(self.y), self.width, self.height
        )

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, dt: float, keys, wall_group: pygame.sprite.Group):
        """
        Move the player based on held keys, resolving tile collisions.
        Returns the distance moved this frame (for encounter step tracking).
        """
        dx = dy = 0.0

        if keys[pygame.K_LEFT]  or keys[pygame.K_a]:
            dx -= 1.0
            self.facing = "left"
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += 1.0
            self.facing = "right"
        if keys[pygame.K_UP]    or keys[pygame.K_w]:
            dy -= 1.0
            self.facing = "up"
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]:
            dy += 1.0
            self.facing = "down"

        # Normalise diagonal movement
        if dx != 0 and dy != 0:
            dx *= 0.7071
            dy *= 0.7071

        move_x = dx * PLAYER_SPEED * dt
        move_y = dy * PLAYER_SPEED * dt

        # Resolve X axis
        self.x += move_x
        self.rect.x = int(self.x)
        if pygame.sprite.spritecollideany(self, wall_group):
            self.x -= move_x
            self.rect.x = int(self.x)
            move_x = 0.0

        # Resolve Y axis
        self.y += move_y
        self.rect.y = int(self.y)
        if pygame.sprite.spritecollideany(self, wall_group):
            self.y -= move_y
            self.rect.y = int(self.y)
            move_y = 0.0

        # Track distance walked (in tile units, approx)
        distance = ((move_x ** 2 + move_y ** 2) ** 0.5) / TILE_SIZE
        self.step_count += distance
        return distance

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface, camera_offset: pygame.Vector2):
        dest_x = self.rect.x - int(camera_offset.x)
        dest_y = self.rect.y - int(camera_offset.y)
        surface.blit(self.image, (dest_x, dest_y))

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @property
    def center(self) -> pygame.Vector2:
        return pygame.Vector2(self.x + self.width / 2, self.y + self.height / 2)

    def tile_position(self, tile_size: int = TILE_SIZE) -> tuple[int, int]:
        """Return current (col, row) grid position."""
        return (int(self.x) // tile_size, int(self.y) // tile_size)

    # ------------------------------------------------------------------
    # Battle properties
    # ------------------------------------------------------------------

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

    @property
    def effective_spd(self) -> int:
        spd = self.spd
        if self.status_effects.get("haste", 0) > 0:
            spd = int(spd * 1.5)
        if self.status_effects.get("slow", 0) > 0:
            spd = max(1, spd // 2)
        return spd

    @property
    def effective_def(self) -> int:
        base = self.def_
        if self.status_effects.get("protect", 0) > 0:
            base = int(base * 1.5)
        return base

    @property
    def effective_mdf(self) -> int:
        base = self.mdf
        if self.status_effects.get("shell", 0) > 0:
            base = int(base * 1.5)
        return base

    # ------------------------------------------------------------------
    # Equipment bonuses
    # ------------------------------------------------------------------

    def get_attack_power(self) -> int:
        """Base str + weapon ATK bonus from equipped weapon."""
        return self.str_ + self._equip_atk

    def get_armor_defense(self) -> int:
        """Base def + total defense bonus from shield, armor, and helmet."""
        return self.def_ + self._equip_def

    # ------------------------------------------------------------------
    # Battle actions
    # ------------------------------------------------------------------

    def take_damage(self, amount: int) -> int:
        """Apply damage, clamp to 0.  Returns actual damage dealt."""
        actual = min(amount, self.hp)
        self.hp = max(0, self.hp - amount)
        return actual

    def apply_status(self, status: str, turns: int) -> bool:
        """Apply status effect; returns True if applied."""
        self.status_effects[status] = max(
            self.status_effects.get(status, 0), turns
        )
        return True

    def tick_statuses(self) -> list[str]:
        """
        Decrement all active status timers and apply per-turn effects.
        Returns list of human-readable messages.
        """
        messages: list[str] = []
        expired: list[str] = []

        for status, turns in list(self.status_effects.items()):
            if status == "poison" and turns > 0:
                dmg = max(1, self.max_hp // 16)
                self.hp = max(0, self.hp - dmg)
                messages.append(f"{self.name} is hurt by poison! ({dmg})")
            if turns <= 1:
                expired.append(status)
            else:
                self.status_effects[status] = turns - 1

        for s in expired:
            del self.status_effects[s]
            messages.append(f"{self.name}'s {s} wore off.")

        return messages

    # ------------------------------------------------------------------
    # Progression
    # ------------------------------------------------------------------

    def learn_spell(self, spell_id: str) -> bool:
        """Add spell_id to known spells if not already known. Returns True if newly learned."""
        if spell_id not in self.spells:
            self.spells.append(spell_id)
            return True
        return False

    def gain_experience(self, xp: int, levels_data: list | None = None) -> list[str]:
        """
        Add *xp* to the player's total and level up if thresholds are passed.
        Loads levels.json automatically if *levels_data* is None.
        Returns list of level-up messages.
        """
        self.exp += xp
        messages: list[str] = []

        if levels_data is None:
            try:
                with open("data/levels.json", "r", encoding="utf-8") as fh:
                    levels_data = json.load(fh)["levels"]
            except Exception:
                return messages

        while True:
            # When player is at level N, the next level's data lives at index N
            # (levels_data is 0-indexed so index 0 = level 1, index 1 = level 2, …)
            next_lvl_idx = self.level
            if next_lvl_idx >= len(levels_data):
                break
            next_entry = levels_data[next_lvl_idx]
            if self.exp >= next_entry["xp_required"]:
                self.level_up(next_entry)
                messages.append(f"Level up! Now level {self.level}!")
            else:
                break

        return messages

    def level_up(self, level_entry: dict) -> None:
        """Apply stat gains from a levels.json entry dict and auto-learn new spells."""
        self.level  = level_entry["level"]
        hp_gain  = level_entry.get("hp_gain",  0)
        mp_gain  = level_entry.get("mp_gain",  0)
        str_gain = level_entry.get("str_gain", 0)
        def_gain = level_entry.get("def_gain", 0)
        mag_gain = level_entry.get("mag_gain", 0)
        mdf_gain = level_entry.get("mdf_gain", 0)
        spd_gain = level_entry.get("spd_gain", 0)
        lck_gain = level_entry.get("lck_gain", 0)

        self.max_hp += hp_gain
        self.max_mp += mp_gain

        # Update base stats
        self._base_str = getattr(self, "_base_str", self.str_) + str_gain
        self._base_def = getattr(self, "_base_def", self.def_) + def_gain
        self._base_mag = getattr(self, "_base_mag", self.mag)  + mag_gain
        self._base_mdf = getattr(self, "_base_mdf", self.mdf)  + mdf_gain
        self._base_spd = getattr(self, "_base_spd", self.spd)  + spd_gain
        self._base_lck = getattr(self, "_base_lck", self.lck)  + lck_gain

        # Update effective stats
        self.str_ += str_gain
        self.def_ += def_gain
        self.mag  += mag_gain
        self.mdf  += mdf_gain
        self.spd  += spd_gain
        self.lck  += lck_gain

        # Restore HP/MP on level up
        self.hp = self.max_hp
        self.mp = self.max_mp

        # Auto-learn spells for new level
        try:
            from src.systems.magic import MagicSystem
            ms = MagicSystem()
            ms.load_spells("data/spells.json")
            for sid in ms.get_learnable_spells(self.level):
                self.learn_spell(sid)
        except Exception:
            pass

    def gain_gold(self, amount: int) -> None:
        self.gold += amount
