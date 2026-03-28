"""Magic system: spell loading, casting, and effect resolution."""
from __future__ import annotations

import json
from src.systems.battle_engine import BattleResult


class MagicSystem:
    def __init__(self):
        self.spells: dict = {}  # spell_id -> spell_data

    def load_spells(self, path: str) -> None:
        """Load spells from a JSON file into self.spells dict."""
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self.spells = {s["id"]: s for s in data["spells"]}

    def cast_spell(self, caster, spell_id: str, targets: list, battle_state, battle_engine) -> list:
        """
        Cast a spell. Returns list of BattleResult objects.
        Checks: spell known, MP cost, silence status.
        Deducts MP and applies effect based on type.
        """
        if spell_id not in self.spells:
            return [BattleResult(message=f"Unknown spell: {spell_id}")]

        spell = self.spells[spell_id]

        # Check caster knows the spell
        if spell_id not in getattr(caster, "spells", []):
            return [BattleResult(message=f"{caster.name} doesn't know {spell['name']}!")]

        # Silence check (before MP deduction)
        if getattr(caster, "status_effects", {}).get("silence", 0) > 0:
            return [BattleResult(message=f"{caster.name} is silenced and cannot cast!")]

        # MP check
        mp_cost = spell["mp_cost"]
        if caster.mp < mp_cost:
            return [BattleResult(message=f"Not enough MP! Need {mp_cost}, have {caster.mp}.")]

        # Deduct MP
        caster.mp -= mp_cost

        spell_type = spell["type"]
        spell_name = spell["name"]
        results = []

        if spell_type == "magic_damage":
            for target in targets:
                result = battle_engine.magic_damage(
                    caster, target,
                    spell_name,
                    spell.get("element"),
                    spell.get("power", 12),
                    battle_state,
                )
                results.append(result)

        elif spell_type == "heal":
            for target in targets:
                power = spell.get("power", 100)
                healed = min(power, target.max_hp - target.hp)
                target.hp = min(target.max_hp, target.hp + power)
                results.append(BattleResult(
                    damage=-healed,
                    message=f"{caster.name} casts {spell_name}! {target.name} recovers {healed} HP.",
                ))

        elif spell_type == "buff":
            buff_name = spell.get("buff", spell.get("effect", ""))
            duration = spell.get("duration", 3)
            for target in targets:
                target.apply_status(buff_name, duration)
                results.append(BattleResult(
                    message=f"{caster.name} casts {spell_name}! {target.name} gains {buff_name}.",
                ))

        elif spell_type == "debuff":
            debuff_name = spell.get("debuff", spell.get("effect", ""))
            duration = spell.get("duration", 3)
            for target in targets:
                applied = target.apply_status(debuff_name, duration)
                if applied:
                    results.append(BattleResult(
                        status_applied=debuff_name,
                        message=f"{caster.name} casts {spell_name}! {target.name} is afflicted with {debuff_name}.",
                    ))
                else:
                    results.append(BattleResult(
                        message=f"{target.name} resisted {spell_name}!",
                    ))

        elif spell_type == "scan":
            for target in targets:
                msg = (
                    f"[Scan] {target.name}: HP {target.hp}/{target.max_hp} "
                    f"STR {target.str_} DEF {target.def_} "
                    f"MAG {target.mag} MDF {target.mdf} SPD {target.spd}"
                )
                weaknesses = getattr(target, "weaknesses", [])
                if weaknesses:
                    msg += f" Weak: {','.join(weaknesses)}"
                results.append(BattleResult(message=msg))

        elif spell_type == "revive":
            for target in targets:
                if target.hp <= 0:
                    power = spell.get("power", 25)
                    restore = max(1, int(target.max_hp * power // 100))
                    target.hp = restore
                    results.append(BattleResult(
                        message=f"{caster.name} casts {spell_name}! {target.name} revived with {restore} HP!",
                    ))
                else:
                    results.append(BattleResult(
                        message=f"{target.name} is already alive!",
                    ))

        elif spell_type == "dispel":
            for target in targets:
                target.status_effects.clear()
                results.append(BattleResult(
                    message=f"{caster.name} casts {spell_name}! All status effects cleared from {target.name}.",
                ))

        else:
            results.append(BattleResult(message=f"{caster.name} casts {spell_name}!"))

        return results

    def get_learnable_spells(self, level: int) -> list[str]:
        """Return list of spell IDs learnable at or below the given level."""
        return [
            s["id"] for s in self.spells.values()
            if s.get("learn_level", 99) <= level
        ]
