"""Enemy entity: loads from enemies.json data dict, handles battle logic."""
import random
import pygame


class Enemy:
    """
    Represents a single enemy combatant in battle.

    All stat names mirror Player where possible so BattleEngine can treat
    both sides uniformly.
    """

    def __init__(self, data: dict):
        self.id   = data["id"]
        self.name = data["name"]

        self.max_hp = data["max_hp"]
        self.hp     = data["hp"]

        self.str_  = data["str"]
        self.def_  = data["def"]
        self.mag   = data["mag"]
        self.mdf   = data["mdf"]
        self.spd   = data["spd"]
        self.lck   = data["lck"]

        self.xp   = data["xp"]
        self.gold = data["gold"]

        self.weaknesses  = list(data.get("weaknesses",  []))
        self.resistances = list(data.get("resistances", []))
        self.immunities  = list(data.get("immunities",  []))

        # status_chance maps status_name → probability per hit
        self.status_chance: dict[str, float] = dict(data.get("status_chance", {}))

        self.ai_type = data.get("ai_type", "aggressive")

        # Active status effects: name → turns remaining
        self.status_effects: dict[str, int] = {}

        # Whether this enemy has used its heal-once ability (for boss types)
        self._healed_once = False

        # Placeholder sprite: a coloured rectangle
        color = tuple(data.get("sprite_color", [200, 50, 50]))
        self.image = pygame.Surface((32, 32))
        self.image.fill(color)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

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

    @property
    def effective_spd(self) -> int:
        spd = self.spd
        if self.status_effects.get("haste", 0) > 0:
            spd = int(spd * 1.5)
        if self.status_effects.get("slow", 0) > 0:
            spd = max(1, spd // 2)
        return spd

    # ------------------------------------------------------------------
    # Damage / status
    # ------------------------------------------------------------------

    def take_damage(self, amount: int) -> int:
        """Apply damage, clamp to [0, hp].  Returns actual damage dealt."""
        actual = min(amount, self.hp)
        self.hp = max(0, self.hp - amount)
        return actual

    def apply_status(self, status: str, turns: int) -> bool:
        """
        Try to apply a status effect.
        Returns True if applied (immunities are respected).
        """
        if status in self.immunities:
            return False
        self.status_effects[status] = max(
            self.status_effects.get(status, 0), turns
        )
        return True

    def tick_statuses(self) -> list[str]:
        """
        Decrement all active status timers and apply per-turn effects.
        Returns a list of human-readable messages.
        """
        messages: list[str] = []
        expired: list[str]  = []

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
    # AI
    # ------------------------------------------------------------------

    def ai_action(self, battle_state) -> dict:
        """
        Decide an action based on ai_type.
        Returns a dict: {"type": str, "target_idx": int, "spell_id": str|None}
        """
        # Silenced enemies can't use skills
        silenced = self.status_effects.get("silence", 0) > 0

        if self.ai_type == "aggressive":
            return {"type": "attack", "target_idx": 0, "spell_id": None}

        if self.ai_type == "status":
            # 40 % chance to try inflicting a status, else attack
            if not silenced and random.random() < 0.4:
                return {"type": "skill", "target_idx": 0, "spell_id": "status_attack"}
            return {"type": "attack", "target_idx": 0, "spell_id": None}

        if self.ai_type == "magic":
            if not silenced and random.random() < 0.6:
                return {"type": "skill", "target_idx": 0, "spell_id": "magic_attack"}
            return {"type": "attack", "target_idx": 0, "spell_id": None}

        if self.ai_type == "healer":
            # Heal self if below 50 % HP
            if self.hp < self.max_hp // 2 and not silenced:
                return {"type": "skill", "target_idx": -1, "spell_id": "cure_self"}
            return {"type": "attack", "target_idx": 0, "spell_id": None}

        if self.ai_type == "haste_self":
            # Cast haste on self first turn, then attack
            if not self.status_effects.get("haste") and not silenced:
                return {"type": "skill", "target_idx": -1, "spell_id": "haste_self"}
            return {"type": "attack", "target_idx": 0, "spell_id": None}

        # Boss AI types fall back to attack
        return {"type": "attack", "target_idx": 0, "spell_id": None}
