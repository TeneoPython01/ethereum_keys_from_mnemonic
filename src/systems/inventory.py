"""Inventory system: item loading, management, usage, and equipment."""
from __future__ import annotations

import json
import random

from src.systems.battle_engine import BattleResult

_MAX_STACK = 99


class InventorySystem:
    def __init__(self):
        self.items: dict = {}  # item_id -> item_data

    def load_items(self, path: str) -> None:
        """Load items from a JSON file into self.items dict."""
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self.items = {item["id"]: item for item in data["items"]}

    def add_item(self, inventory_list: list, item_id: str, qty: int = 1) -> None:
        """Add qty of item_id to inventory_list (max _MAX_STACK per stack)."""
        for entry in inventory_list:
            if entry["item_id"] == item_id:
                entry["qty"] = min(_MAX_STACK, entry["qty"] + qty)
                return
        inventory_list.append({"item_id": item_id, "qty": min(_MAX_STACK, qty)})

    def remove_item(self, inventory_list: list, item_id: str, qty: int = 1) -> bool:
        """Remove qty of item_id from inventory_list. Returns False if insufficient."""
        for entry in inventory_list:
            if entry["item_id"] == item_id:
                if entry["qty"] < qty:
                    return False
                entry["qty"] -= qty
                if entry["qty"] == 0:
                    inventory_list.remove(entry)
                return True
        return False

    def use_item(self, item_id: str, user, target, inventory_list: list, battle_state=None) -> str:
        """
        Use an item from inventory_list.
        - consumable: apply HP/MP heal, cure status, revive, etc.
        - battle_item: deal damage to target(s), or special effects
        Returns a human-readable message string.
        """
        if item_id not in self.items:
            return f"Unknown item: {item_id}"

        item = self.items[item_id]

        if not self.remove_item(inventory_list, item_id, 1):
            return f"You don't have {item['name']}!"

        itype = item.get("type", "consumable")
        effect = item.get("effect") or ""

        if itype == "consumable":
            if effect == "heal_hp":
                power = item.get("power") or 100
                healed = min(power, target.max_hp - target.hp)
                target.hp = min(target.max_hp, target.hp + power)
                return f"Used {item['name']}! {target.name} recovers {healed} HP."

            elif effect == "heal_mp":
                power = item.get("power") or 30
                restored = min(power, target.max_mp - target.mp)
                target.mp = min(target.max_mp, target.mp + power)
                return f"Used {item['name']}! {target.name} recovers {restored} MP."

            elif effect == "heal_full":
                target.hp = target.max_hp
                target.mp = target.max_mp
                return f"Used {item['name']}! {target.name} fully restored!"

            elif effect == "revive":
                if target.hp <= 0:
                    power = item.get("power") or 25
                    restore = max(1, target.max_hp * power // 100)
                    target.hp = restore
                    return f"Used {item['name']}! {target.name} revived with {restore} HP!"
                return f"{target.name} is already alive!"

            elif effect == "heal_hp_mp_half":
                target.hp = min(target.max_hp, target.hp + target.max_hp // 2)
                target.mp = min(target.max_mp, target.mp + target.max_mp // 2)
                return f"Used {item['name']}! Restored 50% HP and MP."

            elif effect.startswith("cure_"):
                status = effect[5:]
                if status in getattr(target, "status_effects", {}):
                    del target.status_effects[status]
                    return f"Used {item['name']}! {target.name} cured of {status}."
                return f"{target.name} is not affected by {status}."

        elif itype == "battle_item":
            if effect == "flee":
                if battle_state is not None:
                    battle_state.phase = "fled"
                return f"Used {item['name']}! Escaped safely!"

            elif effect == "sleep_all":
                t_list = ([t for t in battle_state.enemies if t.is_alive]
                          if battle_state else ([target] if target else []))
                msgs = []
                for t in t_list:
                    if random.random() < 0.8:
                        t.apply_status("sleep", 3)
                        msgs.append(f"{t.name} fell asleep!")
                    else:
                        msgs.append(f"{t.name} resisted!")
                return f"Used {item['name']}! " + " ".join(msgs)

            elif effect == "damage":
                power = item.get("power") or 200
                item_target = item.get("target", "single_enemy")
                element = item.get("element")

                if item_target == "all_enemies" and battle_state:
                    all_targets = [t for t in battle_state.enemies if t.is_alive]
                else:
                    all_targets = [target] if target else []

                msgs = []
                for t in all_targets:
                    dmg = int(power * random.uniform(0.9, 1.1))
                    if element:
                        if element in getattr(t, "immunities", []):
                            msgs.append(f"{t.name} is immune!")
                            continue
                        if element in getattr(t, "weaknesses", []):
                            dmg = int(dmg * 2.0)
                        elif element in getattr(t, "resistances", []):
                            dmg = int(dmg * 0.5)
                    actual = t.take_damage(dmg)
                    msgs.append(f"{t.name} takes {actual} dmg!")
                return f"Used {item['name']}! " + " ".join(msgs)

        return f"Used {item['name']}."

    def equip_item(self, player, item_id: str) -> str:
        """Equip an item to its slot, unequipping any previous item."""
        if item_id not in self.items:
            return f"Unknown item: {item_id}"

        item = self.items[item_id]
        if item.get("type") != "equipment":
            return f"{item['name']} is not equipment!"

        slot = item.get("slot")
        if not slot:
            return "This item has no equipment slot."

        # Unequip existing item → return to inventory
        old_id = getattr(player, slot, None)
        if old_id:
            self.add_item(player.inventory, old_id, 1)

        # Remove new item from inventory
        if not self.remove_item(player.inventory, item_id, 1):
            return f"You don't have {item['name']} in your inventory!"

        setattr(player, slot, item_id)
        self.recalculate_stats(player)
        return f"Equipped {item['name']}."

    def unequip_item(self, player, slot: str) -> str:
        """Unequip item from the given slot, returning it to inventory."""
        item_id = getattr(player, slot, None)
        if not item_id:
            return f"Nothing equipped in {slot}."

        self.add_item(player.inventory, item_id, 1)
        setattr(player, slot, None)
        self.recalculate_stats(player)
        item = self.items.get(item_id, {})
        return f"Unequipped {item.get('name', item_id)}."

    def recalculate_stats(self, player) -> None:
        """
        Reset player's effective stats to base values, then apply all equipment bonuses.
        Base stats stored as _base_str, _base_def, etc.
        Weapon bonus → player._equip_atk (used by get_attack_power)
        Shield/helmet/armor def bonus → player._equip_def (used by get_armor_defense)
        Armor mdf bonus and accessory bonuses → directly added to effective stats.
        """
        # Reset to base stats (fall back to current values if base not stored yet)
        player.str_ = getattr(player, "_base_str", player.str_)
        player.def_ = getattr(player, "_base_def", player.def_)
        player.mag  = getattr(player, "_base_mag",  player.mag)
        player.mdf  = getattr(player, "_base_mdf",  player.mdf)
        player.spd  = getattr(player, "_base_spd",  player.spd)
        player.lck  = getattr(player, "_base_lck",  player.lck)

        player._equip_atk = 0
        player._equip_def = 0

        for slot in ("weapon", "shield", "helmet", "armor", "accessory"):
            item_id = getattr(player, slot, None)
            if not item_id or item_id not in self.items:
                continue
            stats = self.items[item_id].get("stats", {}) or {}
            if slot == "weapon":
                player._equip_atk += stats.get("atk", 0)
            elif slot in ("shield", "helmet", "armor"):
                player._equip_def += stats.get("def", 0)
                player.mdf        += stats.get("mdf", 0)
            elif slot == "accessory":
                player.str_ += stats.get("str", 0)
                player.def_ += stats.get("def", 0)
                player.mag  += stats.get("mag", 0)
                player.mdf  += stats.get("mdf", 0)
                player.spd  += stats.get("spd", 0)
                player.lck  += stats.get("lck", 0)

    def get_usable_items(self, inventory_list: list, in_battle: bool) -> list[dict]:
        """Return list of inventory entries usable in the current context."""
        result = []
        for entry in inventory_list:
            item_id = entry["item_id"]
            if item_id not in self.items:
                continue
            item = self.items[item_id]
            itype = item.get("type", "consumable")
            if itype not in ("consumable", "battle_item"):
                continue
            if in_battle:
                if item.get("usable_in_battle", False):
                    result.append(entry)
            else:
                result.append(entry)
        return result
