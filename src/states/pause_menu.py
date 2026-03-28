"""Pause menu state – Phase 3 full implementation."""
from __future__ import annotations

import pygame
from src.states.base_state import BaseState
from src.systems.magic import MagicSystem
from src.systems.inventory import InventorySystem
from settings import BLACK, WHITE, YELLOW, GREEN, GREY, NATIVE_W, NATIVE_H

_TABS = ["Items", "Equip", "Magic", "Stats", "Save", "Exit"]
_SLOTS = ["weapon", "shield", "helmet", "armor", "accessory"]
_SLOT_LABELS = ["Weapon", "Shield", "Helmet", "Armor", "Acc."]


class PauseMenuState(BaseState):
    """Full pause menu with Items, Equipment, Magic, Stats, Save, Exit tabs."""

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def enter(self, **kwargs):
        self._player = kwargs.get("player")
        self._font_lg = pygame.font.SysFont("monospace", 10, bold=True)
        self._font_md = pygame.font.SysFont("monospace", 8,  bold=True)
        self._font_sm = pygame.font.SysFont("monospace", 7)

        # Semi-transparent background
        self._overlay = pygame.Surface((NATIVE_W, NATIVE_H), pygame.SRCALPHA)
        self._overlay.fill((0, 0, 0, 200))

        # Systems
        self._magic = MagicSystem()
        self._inv   = InventorySystem()
        try:
            self._magic.load_spells("data/spells.json")
            self._inv.load_items("data/items.json")
        except Exception:
            pass

        # Navigation
        self._tab_idx    = 0   # which tab is active
        self._cursor     = 0   # cursor within tab content

        # Equipment sub-mode: "slots" or "pick_item"
        self._equip_mode = "slots"
        self._equip_pick_cursor = 0
        self._equip_pick_slot   = ""
        self._equip_candidates: list[str] = []  # item_ids that fit the slot

        # Save feedback
        self._save_msg = ""

    def exit(self):
        pass

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_input(self, event):
        if event.type != pygame.KEYDOWN:
            return
        key = event.key

        # ESC always closes pause menu
        if key == pygame.K_ESCAPE:
            self.game.pop_state()
            return

        # Left/Right switch tabs (only when not in sub-mode)
        if self._equip_mode == "slots" or _TABS[self._tab_idx] != "Equip":
            if key in (pygame.K_LEFT,):
                self._tab_idx = (self._tab_idx - 1) % len(_TABS)
                self._cursor  = 0
                return
            if key in (pygame.K_RIGHT,):
                self._tab_idx = (self._tab_idx + 1) % len(_TABS)
                self._cursor  = 0
                return

        tab = _TABS[self._tab_idx]

        if tab == "Items":
            self._handle_items_input(key)
        elif tab == "Equip":
            self._handle_equip_input(key)
        elif tab == "Magic":
            self._handle_magic_input(key)
        elif tab == "Stats":
            pass  # view only
        elif tab == "Save":
            self._handle_save_input(key)
        elif tab == "Exit":
            if key in (pygame.K_RETURN, pygame.K_z):
                self.game.pop_state()

    def _handle_items_input(self, key: int):
        if self._player is None:
            return
        usable = self._inv.get_usable_items(self._player.inventory, in_battle=False)
        if not usable:
            return
        if key in (pygame.K_UP, pygame.K_w):
            self._cursor = (self._cursor - 1) % len(usable)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self._cursor = (self._cursor + 1) % len(usable)
        elif key in (pygame.K_RETURN, pygame.K_z):
            entry   = usable[self._cursor]
            item_id = entry["item_id"]
            item    = self._inv.items.get(item_id, {})
            itype   = item.get("type", "consumable")
            if itype == "consumable":
                msg = self._inv.use_item(
                    item_id, self._player, self._player,
                    self._player.inventory, None,
                )
                # Show feedback in save msg area
                self._save_msg = msg

    def _handle_equip_input(self, key: int):
        if self._player is None:
            return
        if self._equip_mode == "slots":
            if key in (pygame.K_UP, pygame.K_w):
                self._cursor = (self._cursor - 1) % len(_SLOTS)
            elif key in (pygame.K_DOWN, pygame.K_s):
                self._cursor = (self._cursor + 1) % len(_SLOTS)
            elif key in (pygame.K_RETURN, pygame.K_z):
                slot = _SLOTS[self._cursor]
                # Build list of inventory items for this slot
                candidates = [
                    e["item_id"] for e in self._player.inventory
                    if self._inv.items.get(e["item_id"], {}).get("slot") == slot
                ]
                self._equip_candidates    = candidates
                self._equip_pick_slot     = slot
                self._equip_pick_cursor   = 0
                self._equip_mode          = "pick_item"
            elif key in (pygame.K_x,):
                # Unequip current slot
                slot = _SLOTS[self._cursor]
                msg = self._inv.unequip_item(self._player, slot)
                self._save_msg = msg
        elif self._equip_mode == "pick_item":
            items_for_slot = self._equip_candidates
            if not items_for_slot:
                self._equip_mode = "slots"
                return
            if key in (pygame.K_UP, pygame.K_w):
                self._equip_pick_cursor = (self._equip_pick_cursor - 1) % len(items_for_slot)
            elif key in (pygame.K_DOWN, pygame.K_s):
                self._equip_pick_cursor = (self._equip_pick_cursor + 1) % len(items_for_slot)
            elif key in (pygame.K_RETURN, pygame.K_z):
                item_id = items_for_slot[self._equip_pick_cursor]
                msg = self._inv.equip_item(self._player, item_id)
                self._save_msg  = msg
                self._equip_mode = "slots"
            elif key in (pygame.K_ESCAPE, pygame.K_x):
                self._equip_mode = "slots"

    def _handle_magic_input(self, key: int):
        if self._player is None:
            return
        spells = getattr(self._player, "spells", [])
        if not spells:
            return
        if key in (pygame.K_UP, pygame.K_w):
            self._cursor = (self._cursor - 1) % len(spells)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self._cursor = (self._cursor + 1) % len(spells)

    def _handle_save_input(self, key: int):
        if key in (pygame.K_RETURN, pygame.K_z):
            # Stub: simulate save
            self._save_msg = "Game saved! (stub)"

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt: float):
        pass

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------

    def draw(self, surface: pygame.Surface):
        surface.blit(self._overlay, (0, 0))
        self._draw_tabs(surface)
        self._draw_content(surface)
        if self._save_msg:
            self._draw_feedback(surface)

    def _draw_tabs(self, surface: pygame.Surface):
        x = 4
        tab_w = (NATIVE_W - 8) // len(_TABS)
        for i, tab in enumerate(_TABS):
            tx = x + i * tab_w
            if i == self._tab_idx:
                pygame.draw.rect(surface, (60, 60, 120), (tx, 4, tab_w - 1, 12))
                color = YELLOW
            else:
                pygame.draw.rect(surface, (30, 30, 60), (tx, 4, tab_w - 1, 12))
                color = WHITE
            pygame.draw.rect(surface, (180, 180, 200), (tx, 4, tab_w - 1, 12), 1)
            lbl = self._font_sm.render(tab, True, color)
            surface.blit(lbl, lbl.get_rect(centerx=tx + tab_w // 2, y=7))

    def _draw_content(self, surface: pygame.Surface):
        # Content area
        cx, cy = 4, 20
        cw, ch = NATIVE_W - 8, NATIVE_H - 30
        pygame.draw.rect(surface, (15, 15, 35), (cx, cy, cw, ch))
        pygame.draw.rect(surface, (100, 100, 160), (cx, cy, cw, ch), 1)

        tab = _TABS[self._tab_idx]
        if tab == "Items":
            self._draw_items_tab(surface, cx + 3, cy + 3, cw - 6, ch - 6)
        elif tab == "Equip":
            self._draw_equip_tab(surface, cx + 3, cy + 3, cw - 6, ch - 6)
        elif tab == "Magic":
            self._draw_magic_tab(surface, cx + 3, cy + 3, cw - 6, ch - 6)
        elif tab == "Stats":
            self._draw_stats_tab(surface, cx + 3, cy + 3, cw - 6, ch - 6)
        elif tab == "Save":
            self._draw_save_tab(surface, cx + 3, cy + 3, cw - 6, ch - 6)
        elif tab == "Exit":
            self._draw_exit_tab(surface, cx + 3, cy + 3, cw - 6, ch - 6)

    def _draw_items_tab(self, surface, x, y, w, h):
        if self._player is None:
            return
        lbl = self._font_md.render("Items", True, YELLOW)
        surface.blit(lbl, (x, y))
        usable = self._inv.get_usable_items(self._player.inventory, in_battle=False)
        if not usable:
            s = self._font_sm.render("Inventory empty.", True, GREY)
            surface.blit(s, (x, y + 14))
            return
        for i, entry in enumerate(usable[:16]):
            iy = y + 14 + i * 9
            item = self._inv.items.get(entry["item_id"], {})
            label = f"{item.get('name', entry['item_id']):<16} x{entry['qty']}"
            color = YELLOW if i == self._cursor else WHITE
            if i == self._cursor:
                pygame.draw.rect(surface, (40, 40, 80), (x, iy, w, 9))
            s = self._font_sm.render(label[:30], True, color)
            surface.blit(s, (x + 2, iy + 1))

    def _draw_equip_tab(self, surface, x, y, w, h):
        if self._player is None:
            return
        lbl = self._font_md.render("Equipment", True, YELLOW)
        surface.blit(lbl, (x, y))

        if self._equip_mode == "slots":
            for i, (slot, slabel) in enumerate(zip(_SLOTS, _SLOT_LABELS)):
                iy = y + 14 + i * 10
                equipped_id = getattr(self._player, slot, None)
                equip_name  = (self._inv.items.get(equipped_id, {}).get("name", equipped_id)
                               if equipped_id else "---")
                label = f"{slabel:<6}: {equip_name}"
                color = YELLOW if i == self._cursor else WHITE
                if i == self._cursor:
                    pygame.draw.rect(surface, (40, 40, 80), (x, iy, w, 10))
                s = self._font_sm.render(label[:30], True, color)
                surface.blit(s, (x + 2, iy + 1))
            hint = self._font_sm.render("ENTER:equip  X:unequip", True, GREY)
            surface.blit(hint, (x, y + 14 + len(_SLOTS) * 10 + 4))

        elif self._equip_mode == "pick_item":
            slot_lbl = _SLOT_LABELS[_SLOTS.index(self._equip_pick_slot)]
            hdr = self._font_sm.render(f"Select {slot_lbl} (ESC:cancel)", True, YELLOW)
            surface.blit(hdr, (x, y + 14))
            if not self._equip_candidates:
                s = self._font_sm.render("No compatible items.", True, GREY)
                surface.blit(s, (x, y + 26))
                return
            for i, item_id in enumerate(self._equip_candidates[:14]):
                iy = y + 26 + i * 9
                item = self._inv.items.get(item_id, {})
                stats = item.get("stats", {}) or {}
                stat_str = ", ".join(f"{k.upper()}+{v}" for k, v in stats.items())
                label = f"{item.get('name', item_id):<14} {stat_str}"
                color = YELLOW if i == self._equip_pick_cursor else WHITE
                if i == self._equip_pick_cursor:
                    pygame.draw.rect(surface, (40, 40, 80), (x, iy, w, 9))
                s = self._font_sm.render(label[:30], True, color)
                surface.blit(s, (x + 2, iy + 1))

    def _draw_magic_tab(self, surface, x, y, w, h):
        if self._player is None:
            return
        lbl = self._font_md.render("Magic", True, YELLOW)
        surface.blit(lbl, (x, y))
        spells = getattr(self._player, "spells", [])
        if not spells:
            s = self._font_sm.render("No spells known.", True, GREY)
            surface.blit(s, (x, y + 14))
            return
        for i, spell_id in enumerate(spells[:18]):
            iy = y + 14 + i * 9
            spell = self._magic.spells.get(spell_id)
            if spell:
                label = f"{spell['name']:<12} MP{spell['mp_cost']:2d}"
            else:
                label = spell_id
            color = YELLOW if i == self._cursor else WHITE
            if i == self._cursor:
                pygame.draw.rect(surface, (40, 40, 80), (x, iy, w, 9))
                # Show description if available
                if spell:
                    desc = (spell.get("description") or "")[:32]
                    ds = self._font_sm.render(desc, True, GREY)
                    surface.blit(ds, (x, y + 14 + len(spells[:18]) * 9 + 6))
            s = self._font_sm.render(label[:30], True, color)
            surface.blit(s, (x + 2, iy + 1))

    def _draw_stats_tab(self, surface, x, y, w, h):
        if self._player is None:
            return
        p = self._player
        lbl = self._font_md.render("Status", True, YELLOW)
        surface.blit(lbl, (x, y))
        lines = [
            f"Name : {p.name}",
            f"Level: {p.level}    EXP: {p.exp}",
            f"HP   : {p.hp}/{p.max_hp}",
            f"MP   : {p.mp}/{p.max_mp}",
            f"STR  : {p.str_}   DEF: {p.def_}",
            f"MAG  : {p.mag}   MDF: {p.mdf}",
            f"SPD  : {p.spd}   LCK: {p.lck}",
            f"Gold : {p.gold}",
            f"ATK  : {p.get_attack_power()}  ARMOR: {p.get_armor_defense()}",
        ]
        for i, line in enumerate(lines):
            s = self._font_sm.render(line, True, WHITE)
            surface.blit(s, (x, y + 14 + i * 10))

    def _draw_save_tab(self, surface, x, y, w, h):
        lbl = self._font_md.render("Save Game", True, YELLOW)
        surface.blit(lbl, (x, y))
        hint = self._font_sm.render("Press ENTER to save game", True, WHITE)
        surface.blit(hint, (x, y + 30))

    def _draw_exit_tab(self, surface, x, y, w, h):
        lbl = self._font_md.render("Exit", True, YELLOW)
        surface.blit(lbl, (x, y))
        hint = self._font_sm.render("Press ENTER to return", True, WHITE)
        surface.blit(hint, (x, y + 30))

    def _draw_feedback(self, surface: pygame.Surface):
        s = self._font_sm.render(self._save_msg[:38], True, GREEN)
        surface.blit(s, s.get_rect(centerx=NATIVE_W // 2, bottom=NATIVE_H - 4))
