"""
Battle engine: turn-order, damage formulas, action resolution.
Operates purely on data; no pygame rendering.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

# Damage tuning constants
_CRIT_DIVISOR   = 256    # critical chance = lck / CRIT_DIVISOR (max lck ~30 → ~12 % crit)
_VARIANCE_MIN   = 0.9    # damage variance lower bound (±10 %)
_VARIANCE_MAX   = 1.1    # damage variance upper bound


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class BattleState:
    """Snapshot of the current battle's mutable state."""
    player: object                          # Player instance
    enemies: list                           # list[Enemy]
    turn_order: list = field(default_factory=list)
    current_turn: int = 0
    phase: str = "player_input"            # see module docstring
    log: list = field(default_factory=list)
    turn_number: int = 0


@dataclass
class BattleResult:
    """Result returned from execute_action."""
    damage: int = 0
    is_critical: bool = False
    status_applied: str | None = None
    message: str = ""
    target_fainted: bool = False


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class BattleEngine:
    """
    Stateless helper that operates on BattleState objects.

    Damage formulas
    ---------------
    Physical : max(1, (attacker.str_ * attack_power // 2) - (target.effective_def * armor_defense // 4))
    Magical  : max(1, (caster.mag * spell_power) - (target.effective_mdf * resist // 4))
    Critical : 2× damage, chance = lck / 256
    Variance : ±10 %
    Elemental: weakness → ×2, resistance → ×0.5, immunity → 0 (magic only)
    """

    # Default weapon/armour ratings used when no equipment is equipped
    DEFAULT_ATTACK_POWER  = 10
    DEFAULT_ARMOR_DEFENSE = 10
    DEFAULT_SPELL_POWER   = 12
    DEFAULT_RESIST        = 10

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def start_battle(self, player, enemies: list) -> BattleState:
        state = BattleState(player=player, enemies=list(enemies))
        state.turn_order = self.get_turn_order(state)
        state.phase = "player_input"
        state.log = [f"A wild {enemies[0].name} appeared!" if len(enemies) == 1
                     else f"{len(enemies)} enemies appeared!"]
        return state

    # ------------------------------------------------------------------
    # Turn order
    # ------------------------------------------------------------------

    def get_turn_order(self, state: BattleState) -> list:
        """
        Returns combatants sorted by effective_spd descending.
        Ties: player side goes first.
        """
        combatants: list[tuple[int, int, object]] = []

        # Player is alive check
        if state.player.is_alive:
            spd = getattr(state.player, "effective_spd", state.player.spd)
            # side=0 → player (sorts first on tie)
            combatants.append((spd, 0, state.player))

        for enemy in state.enemies:
            if enemy.is_alive:
                combatants.append((enemy.effective_spd, 1, enemy))

        # Sort: higher spd first; on tie side=0 (player) wins
        combatants.sort(key=lambda t: (-t[0], t[1]))
        return [c[2] for c in combatants]

    # ------------------------------------------------------------------
    # Action resolution
    # ------------------------------------------------------------------

    def execute_action(self, actor, action: dict, state: BattleState) -> BattleResult:
        """
        Process one action.
        action = {"type": "attack"|"skill"|"flee"|"defend",
                  "target_idx": int,        # index into enemies list (-1 = self)
                  "spell_id": str|None,
                  "element": str|None}
        """
        atype = action.get("type", "attack")

        if atype == "attack":
            return self._resolve_physical(actor, action, state)

        if atype == "skill":
            return self._resolve_skill(actor, action, state)

        if atype == "defend":
            return self._resolve_defend(actor, state)

        if atype == "flee":
            return self._resolve_flee(actor, state)

        return BattleResult(message="Nothing happened.")

    # ------------------------------------------------------------------
    # Physical attack
    # ------------------------------------------------------------------

    def _resolve_physical(self, actor, action: dict, state: BattleState) -> BattleResult:
        target = self._get_target(actor, action, state)
        if target is None:
            return BattleResult(message="No target!")

        # Skip turn if actor is asleep
        if getattr(actor, "status_effects", {}).get("sleep", 0) > 0:
            return BattleResult(message=f"{actor.name} is asleep!")

        attack_power  = getattr(actor, "get_attack_power",  lambda: self.DEFAULT_ATTACK_POWER)()
        armor_defense = getattr(target, "get_armor_defense", lambda: self.DEFAULT_ARMOR_DEFENSE)()

        # raw = max(1, (actor.str_ * attack_power // 2) - (target.effective_def * armor_defense // 4))
        raw = max(1,
                  (actor.str_ * attack_power // 2)
                  - (target.effective_def * armor_defense // 4))

        # Variance ±10 %
        raw = int(raw * random.uniform(_VARIANCE_MIN, _VARIANCE_MAX))

        # Critical hit chance = lck / CRIT_DIVISOR
        is_crit = random.random() < (actor.lck / _CRIT_DIVISOR)
        if is_crit:
            raw *= 2

        actual = target.take_damage(raw)

        crit_txt = " Critical hit!" if is_crit else ""
        msg = f"{actor.name} attacks {target.name} for {actual} damage!{crit_txt}"

        # Try status infliction based on enemy's status_chance
        status_applied = None
        for status, chance in getattr(actor, "status_chance", {}).items():
            if random.random() < chance:
                if target.apply_status(status, 3):
                    status_applied = status
                    msg += f" {target.name} is {status}ed!"
                    break

        return BattleResult(
            damage=actual,
            is_critical=is_crit,
            status_applied=status_applied,
            message=msg,
            target_fainted=not target.is_alive,
        )

    # ------------------------------------------------------------------
    # Magical / skill attack
    # ------------------------------------------------------------------

    def _resolve_skill(self, actor, action: dict, state: BattleState) -> BattleResult:
        spell_id = action.get("spell_id", "")
        element  = action.get("element", None)

        # Self-buff skills
        if spell_id == "cure_self":
            heal = max(1, actor.mag * 2)
            actor.hp = min(actor.max_hp, actor.hp + heal)
            return BattleResult(message=f"{actor.name} heals itself for {heal}!")

        if spell_id == "haste_self":
            actor.apply_status("haste", 4)
            return BattleResult(message=f"{actor.name} casts Haste on itself!")

        # Status-infliction skill (enemies that have status_chance)
        if spell_id == "status_attack":
            target = self._get_target(actor, action, state)
            if target is None:
                return BattleResult(message="No target!")
            status_applied = None
            for status, chance in getattr(actor, "status_chance", {}).items():
                if target.apply_status(status, 3):
                    status_applied = status
                    break
            if status_applied:
                return BattleResult(
                    status_applied=status_applied,
                    message=f"{actor.name} inflicts {status_applied} on {target.name}!",
                )
            return BattleResult(message=f"{actor.name}'s attack had no effect.")

        # Magic attack
        target = self._get_target(actor, action, state)
        if target is None:
            return BattleResult(message="No target!")

        # Silence check
        if getattr(actor, "status_effects", {}).get("silence", 0) > 0:
            return BattleResult(message=f"{actor.name} is silenced!")

        spell_power = action.get("spell_power", self.DEFAULT_SPELL_POWER)
        resist      = self.DEFAULT_RESIST

        raw = max(1, (actor.mag * spell_power) - (target.effective_mdf * resist // 4))
        raw = int(raw * random.uniform(_VARIANCE_MIN, _VARIANCE_MAX))

        # Elemental modifier
        elem_mult = 1.0
        if element:
            if element in getattr(target, "immunities", []):
                return BattleResult(message=f"{target.name} is immune to {element}!")
            if element in getattr(target, "weaknesses", []):
                elem_mult = 2.0
            elif element in getattr(target, "resistances", []):
                elem_mult = 0.5
        raw = max(1, int(raw * elem_mult))

        is_crit = random.random() < (actor.lck / _CRIT_DIVISOR)
        if is_crit:
            raw *= 2

        actual = target.take_damage(raw)
        weak_txt = " It's super effective!" if elem_mult == 2.0 else (
                   " Not very effective." if elem_mult == 0.5 else "")
        crit_txt = " Critical!" if is_crit else ""
        msg = f"{actor.name} casts {spell_id} on {target.name} for {actual}!{weak_txt}{crit_txt}"

        return BattleResult(
            damage=actual,
            is_critical=is_crit,
            message=msg,
            target_fainted=not target.is_alive,
        )

    # ------------------------------------------------------------------
    # Defend / Flee
    # ------------------------------------------------------------------

    def _resolve_defend(self, actor, state: BattleState) -> BattleResult:
        actor.apply_status("protect", 1)
        return BattleResult(message=f"{actor.name} defends!")

    def _resolve_flee(self, actor, state: BattleState) -> BattleResult:
        chance = self.calculate_flee_chance(state.player, state.enemies)
        if random.random() < chance:
            state.phase = "fled"
            return BattleResult(message="Got away safely!")
        return BattleResult(message="Couldn't escape!")

    # ------------------------------------------------------------------
    # Victory / defeat
    # ------------------------------------------------------------------

    def check_victory(self, state: BattleState) -> str | None:
        """Returns 'player_win', 'enemy_win', or None (battle ongoing)."""
        if not state.player.is_alive:
            return "enemy_win"
        if all(not e.is_alive for e in state.enemies):
            return "player_win"
        return None

    # ------------------------------------------------------------------
    # Flee chance
    # ------------------------------------------------------------------

    def calculate_flee_chance(self, player, enemies: list) -> float:
        avg_enemy_spd = sum(e.effective_spd for e in enemies) / max(1, len(enemies))
        player_spd    = getattr(player, "effective_spd", player.spd)
        ratio = player_spd / max(1, avg_enemy_spd)
        return min(0.95, max(0.1, ratio * 0.5))

    # ------------------------------------------------------------------
    # Magic damage (public, used by MagicSystem)
    # ------------------------------------------------------------------

    def magic_damage(
        self,
        caster,
        target,
        spell_name: str,
        element,
        spell_power: int,
        state: BattleState,
    ) -> BattleResult:
        """
        Calculate and apply magic damage from a spell.
        Handles elemental modifiers, variance, and critical hits.
        Returns a BattleResult.
        """
        resist = self.DEFAULT_RESIST
        raw = max(1, (caster.mag * spell_power) - (target.effective_mdf * resist // 4))
        raw = int(raw * random.uniform(_VARIANCE_MIN, _VARIANCE_MAX))

        elem_mult = 1.0
        if element:
            if element in getattr(target, "immunities", []):
                return BattleResult(message=f"{target.name} is immune to {element}!")
            if element in getattr(target, "weaknesses", []):
                elem_mult = 2.0
            elif element in getattr(target, "resistances", []):
                elem_mult = 0.5
        raw = max(1, int(raw * elem_mult))

        is_crit = random.random() < (caster.lck / _CRIT_DIVISOR)
        if is_crit:
            raw *= 2

        actual = target.take_damage(raw)
        weak_txt = (" Super effective!" if elem_mult == 2.0 else
                    " Not very effective." if elem_mult == 0.5 else "")
        crit_txt = " Critical!" if is_crit else ""
        msg = f"{caster.name} casts {spell_name} for {actual}!{weak_txt}{crit_txt}"

        return BattleResult(
            damage=actual,
            is_critical=is_crit,
            message=msg,
            target_fainted=not target.is_alive,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_target(self, actor, action: dict, state: BattleState):
        """Resolve action target_idx to an actual combatant object."""
        idx = action.get("target_idx", 0)
        if idx == -1:
            return actor  # self-target

        # Determine actor side
        is_player_actor = actor is state.player
        if is_player_actor:
            # Player targets enemies
            alive_enemies = [e for e in state.enemies if e.is_alive]
            if not alive_enemies:
                return None
            return alive_enemies[min(idx, len(alive_enemies) - 1)]
        else:
            # Enemy targets player
            return state.player if state.player.is_alive else None
