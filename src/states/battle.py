"""
Battle state – full Phase 2 implementation.

Layout on 256×224 native surface
---------------------------------
y   0 – 135 : enemy sprites + HP bars (top half)
y 136 – 139 : thin separator
y 140 – 159 : player HUD (HP/MP) + command menu
y 160 – 180 : message log (last 2 lines)
y 181 – 223 : level-up / victory / defeat overlay

Inner sub-phases
----------------
"player_input"  – command menu shown; waiting for player choice
"player_target" – target selection after Attack is chosen
"player_magic"  – spell submenu (future; falls back to attack for now)
"enemy_turn"    – engine processes one enemy action per step
"animating"     – short pause between actions
"victory"       – show rewards; wait for ENTER
"defeat"        – brief pause then go to game_over
"fled"          – got away; return to overworld
"""
from __future__ import annotations

import pygame

from src.states.base_state import BaseState
from src.systems.battle_engine import BattleEngine
from src.systems.battle_engine import BattleState as EngBattleState
from src.systems.magic import MagicSystem
from src.systems.inventory import InventorySystem
from src.ui.battle_hud import BattleHUD
from settings import BLACK, WHITE, RED, YELLOW, GREEN, NATIVE_W, NATIVE_H


_COMMANDS = ["Attack", "Magic", "Item", "Defend", "Flee"]

_BG_TOP    = (20,  10,  30)
_BG_BOTTOM = (10,  10,  20)
_SEP_COLOR = (80,  60, 100)


class BattleState(BaseState):
    """Full battle state with command menu, enemy AI, and rewards."""

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def enter(self, **kwargs):
        self._font_lg = pygame.font.SysFont("monospace", 12, bold=True)
        self._font_md = pygame.font.SysFont("monospace", 8,  bold=True)
        self._font_sm = pygame.font.SysFont("monospace", 7)

        self._hud    = BattleHUD()
        self._engine = BattleEngine()

        # Magic and inventory systems
        self._magic = MagicSystem()
        self._inv   = InventorySystem()
        try:
            self._magic.load_spells("data/spells.json")
            self._inv.load_items("data/items.json")
        except Exception:
            pass

        # Receive player and enemy list from caller (overworld)
        player  = kwargs.get("player")
        enemies = kwargs.get("enemies", [])

        if player is None or not enemies:
            # Safety: if called without proper args just return to overworld
            self.game.change_state("overworld")
            return

        self._player  = player
        self._enemies = enemies

        self._bs: EngBattleState = self._engine.start_battle(player, enemies)

        # Inner sub-phase
        self._sub_phase  = "player_input"
        self._cmd_idx    = 0           # currently highlighted command
        self._target_idx = 0           # highlighted enemy target

        # Enemy-turn queue: list of (enemy, action) to process sequentially
        self._enemy_queue: list[tuple] = []
        self._anim_timer  = 0.0        # seconds remaining in "animating" pause

        # Magic submenu state
        self._magic_cursor    = 0
        self._spell_list: list[str] = []   # spell IDs available to cast
        self._selected_spell_id: str = ""

        # Item submenu state
        self._item_cursor  = 0
        self._usable_items: list[dict] = []  # entries from inventory
        self._selected_item_id: str = ""

        # Victory rewards
        self._total_xp   = 0
        self._total_gold = 0
        self._levelup_msgs: list[str] = []
        self._victory_timer = 0.0
        self._defeat_timer  = 0.0

    def exit(self):
        pass

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_input(self, event):
        if event.type != pygame.KEYDOWN:
            return

        key = event.key

        if self._sub_phase == "player_input":
            self._handle_command_input(key)

        elif self._sub_phase == "player_target":
            self._handle_target_input(key)

        elif self._sub_phase == "player_magic":
            self._handle_magic_input(key)

        elif self._sub_phase == "player_magic_target":
            self._handle_magic_target_input(key)

        elif self._sub_phase == "player_item":
            self._handle_item_input(key)

        elif self._sub_phase == "victory":
            if key in (pygame.K_RETURN, pygame.K_z):
                self.game.change_state("overworld")

    # ------------------------------------------------------------------

    def _handle_command_input(self, key: int):
        if key in (pygame.K_UP, pygame.K_w):
            self._cmd_idx = (self._cmd_idx - 1) % len(_COMMANDS)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self._cmd_idx = (self._cmd_idx + 1) % len(_COMMANDS)
        elif key in (pygame.K_RETURN, pygame.K_z):
            self._select_command()

    def _select_command(self):
        cmd = _COMMANDS[self._cmd_idx]

        if cmd == "Attack":
            self._target_idx = 0
            self._sub_phase  = "player_target"

        elif cmd == "Magic":
            spells = getattr(self._player, "spells", [])
            if not spells:
                self._bs.log.append("No spells known!")
                self._start_enemy_turn()
                return
            self._spell_list   = spells[:]
            self._magic_cursor = 0
            self._sub_phase    = "player_magic"

        elif cmd == "Item":
            usable = self._inv.get_usable_items(self._player.inventory, in_battle=True)
            if not usable:
                self._bs.log.append("No usable items!")
                self._start_enemy_turn()
                return
            self._usable_items = usable
            self._item_cursor  = 0
            self._sub_phase    = "player_item"

        elif cmd == "Defend":
            result = self._engine.execute_action(
                self._player,
                {"type": "defend", "target_idx": -1, "spell_id": None},
                self._bs,
            )
            self._bs.log.append(result.message)
            self._start_enemy_turn()

        elif cmd == "Flee":
            result = self._engine.execute_action(
                self._player,
                {"type": "flee", "target_idx": 0, "spell_id": None},
                self._bs,
            )
            self._bs.log.append(result.message)
            if self._bs.phase == "fled":
                self._sub_phase = "fled"
            else:
                self._start_enemy_turn()

    def _handle_target_input(self, key: int):
        alive = [e for e in self._enemies if e.is_alive]
        if not alive:
            return
        if key in (pygame.K_LEFT, pygame.K_a, pygame.K_UP, pygame.K_w):
            self._target_idx = (self._target_idx - 1) % len(alive)
        elif key in (pygame.K_RIGHT, pygame.K_d, pygame.K_DOWN, pygame.K_s):
            self._target_idx = (self._target_idx + 1) % len(alive)
        elif key in (pygame.K_RETURN, pygame.K_z):
            self._execute_player_action(
                {"type": "attack", "target_idx": self._target_idx, "spell_id": None}
            )
        elif key in (pygame.K_ESCAPE, pygame.K_x):
            self._sub_phase = "player_input"

    def _handle_magic_input(self, key: int):
        if not self._spell_list:
            self._sub_phase = "player_input"
            return
        if key in (pygame.K_UP, pygame.K_w):
            self._magic_cursor = (self._magic_cursor - 1) % len(self._spell_list)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self._magic_cursor = (self._magic_cursor + 1) % len(self._spell_list)
        elif key in (pygame.K_RETURN, pygame.K_z):
            spell_id = self._spell_list[self._magic_cursor]
            if spell_id not in self._magic.spells:
                self._bs.log.append(f"Spell data not found for {spell_id}.")
                return
            spell = self._magic.spells[spell_id]
            target_type = spell.get("target", "single_enemy")
            self._selected_spell_id = spell_id
            if target_type == "single_enemy":
                self._target_idx = 0
                self._sub_phase  = "player_magic_target"
            else:
                # Self/ally target → cast on player immediately
                results = self._magic.cast_spell(
                    self._player, spell_id,
                    [self._player], self._bs, self._engine,
                )
                for r in results:
                    self._bs.log.append(r.message)
                victory = self._engine.check_victory(self._bs)
                if victory == "player_win":
                    self._begin_victory()
                    return
                self._start_enemy_turn()
        elif key in (pygame.K_ESCAPE, pygame.K_x):
            self._sub_phase = "player_input"

    def _handle_magic_target_input(self, key: int):
        alive = [e for e in self._enemies if e.is_alive]
        if not alive:
            self._sub_phase = "player_input"
            return
        if key in (pygame.K_LEFT, pygame.K_a, pygame.K_UP, pygame.K_w):
            self._target_idx = (self._target_idx - 1) % len(alive)
        elif key in (pygame.K_RIGHT, pygame.K_d, pygame.K_DOWN, pygame.K_s):
            self._target_idx = (self._target_idx + 1) % len(alive)
        elif key in (pygame.K_RETURN, pygame.K_z):
            target = alive[min(self._target_idx, len(alive) - 1)]
            results = self._magic.cast_spell(
                self._player, self._selected_spell_id,
                [target], self._bs, self._engine,
            )
            for r in results:
                self._bs.log.append(r.message)
            victory = self._engine.check_victory(self._bs)
            if victory == "player_win":
                self._begin_victory()
                return
            self._start_enemy_turn()
        elif key in (pygame.K_ESCAPE, pygame.K_x):
            self._sub_phase = "player_magic"

    def _handle_item_input(self, key: int):
        if not self._usable_items:
            self._sub_phase = "player_input"
            return
        if key in (pygame.K_UP, pygame.K_w):
            self._item_cursor = (self._item_cursor - 1) % len(self._usable_items)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self._item_cursor = (self._item_cursor + 1) % len(self._usable_items)
        elif key in (pygame.K_RETURN, pygame.K_z):
            entry   = self._usable_items[self._item_cursor]
            item_id = entry["item_id"]
            item    = self._inv.items.get(item_id, {})
            # Determine target
            itype   = item.get("type", "consumable")
            if itype == "battle_item":
                i_target_type = item.get("target", "single_enemy")
                if i_target_type == "all_enemies":
                    target = None  # use_item handles all_enemies via battle_state
                else:
                    alive = [e for e in self._enemies if e.is_alive]
                    target = alive[0] if alive else self._player
            else:
                target = self._player
            msg = self._inv.use_item(
                item_id, self._player, target, self._player.inventory, self._bs
            )
            self._bs.log.append(msg)
            # Check if smoke bomb fled
            if self._bs.phase == "fled":
                self._sub_phase = "fled"
                return
            victory = self._engine.check_victory(self._bs)
            if victory == "player_win":
                self._begin_victory()
                return
            self._start_enemy_turn()
        elif key in (pygame.K_ESCAPE, pygame.K_x):
            self._sub_phase = "player_input"

    # ------------------------------------------------------------------
    # Action execution
    # ------------------------------------------------------------------

    def _execute_player_action(self, action: dict):
        # Tick player status effects before acting
        msgs = self._player.tick_statuses()
        self._bs.log.extend(msgs)

        result = self._engine.execute_action(self._player, action, self._bs)
        self._bs.log.append(result.message)

        victory = self._engine.check_victory(self._bs)
        if victory == "player_win":
            self._begin_victory()
            return

        self._start_enemy_turn()

    def _start_enemy_turn(self):
        self._enemy_queue = [
            (e, e.ai_action(self._bs))
            for e in self._enemies
            if e.is_alive
        ]
        self._sub_phase = "enemy_turn"
        self._anim_timer = 0.0

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt: float):
        if self._sub_phase == "animating":
            self._anim_timer -= dt
            if self._anim_timer <= 0.0:
                self._process_next_enemy()

        elif self._sub_phase == "enemy_turn":
            self._process_next_enemy()

        elif self._sub_phase == "defeat":
            self._defeat_timer -= dt
            if self._defeat_timer <= 0.0:
                self.game.change_state("game_over")

        elif self._sub_phase == "fled":
            self.game.change_state("overworld")

    def _process_next_enemy(self):
        if not self._enemy_queue:
            # All enemies acted; back to player input
            self._bs.turn_number += 1
            self._sub_phase = "player_input"
            return

        enemy, action = self._enemy_queue.pop(0)

        # Tick enemy status effects
        msgs = enemy.tick_statuses()
        self._bs.log.extend(msgs)

        if not enemy.is_alive:
            self._process_next_enemy()
            return

        result = self._engine.execute_action(enemy, action, self._bs)
        self._bs.log.append(result.message)

        # Check defeat
        victory = self._engine.check_victory(self._bs)
        if victory == "enemy_win":
            self._sub_phase  = "defeat"
            self._defeat_timer = 2.0
            self._bs.log.append("You were defeated…")
            return

        # Pause between enemy actions
        self._sub_phase  = "animating"
        self._anim_timer = 0.5

    # ------------------------------------------------------------------
    # Victory
    # ------------------------------------------------------------------

    def _begin_victory(self):
        self._sub_phase  = "victory"
        self._total_xp   = sum(e.xp   for e in self._enemies)
        self._total_gold = sum(e.gold for e in self._enemies)

        self._levelup_msgs = self._player.gain_experience(self._total_xp)
        self._player.gain_gold(self._total_gold)

        self._bs.log.append(f"Victory! Gained {self._total_xp} XP and {self._total_gold} gold.")

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------

    def draw(self, surface: pygame.Surface):
        # Background gradient (two rectangles)
        surface.fill(_BG_TOP)
        pygame.draw.rect(surface, _BG_BOTTOM, (0, 136, NATIVE_W, NATIVE_H - 136))
        pygame.draw.line(surface, _SEP_COLOR, (0, 136), (NATIVE_W, 136))

        self._draw_enemies(surface)
        self._draw_player_hud(surface)
        self._draw_messages(surface)

        if self._sub_phase == "player_input":
            self._hud.draw_command_menu(surface, _COMMANDS, self._cmd_idx, 196, 140)

        elif self._sub_phase == "player_target":
            self._draw_target_cursor(surface)
            self._hud.draw_command_menu(surface, _COMMANDS, self._cmd_idx, 196, 140)

        elif self._sub_phase == "player_magic":
            self._draw_magic_menu(surface)

        elif self._sub_phase == "player_magic_target":
            self._draw_target_cursor(surface)
            self._draw_magic_menu(surface)

        elif self._sub_phase == "player_item":
            self._draw_item_menu(surface)

        elif self._sub_phase == "victory":
            self._draw_victory_overlay(surface)

        elif self._sub_phase == "defeat":
            self._draw_defeat_overlay(surface)

    # ------------------------------------------------------------------

    def _draw_enemies(self, surface: pygame.Surface):
        alive = [e for e in self._enemies if e.is_alive]
        count = len(alive)
        if count == 0:
            return

        spacing = NATIVE_W // (count + 1)
        for i, enemy in enumerate(alive):
            ex = spacing * (i + 1) - 16
            ey = 30
            surface.blit(enemy.image, (ex, ey))
            # HP bar + name above sprite
            self._hud.draw_enemy_info(surface, enemy, ex, ey - 14)

            # Highlight selected target
            if self._sub_phase == "player_target" and i == self._target_idx:
                pygame.draw.rect(surface, YELLOW, (ex - 2, ey - 2, 36, 36), 2)

    def _draw_player_hud(self, surface: pygame.Surface):
        self._hud.draw_player_info(surface, self._player, 6, 140)

    def _draw_messages(self, surface: pygame.Surface):
        self._hud.draw_message_log(surface, self._bs.log, 6, 165, width=186)

    def _draw_target_cursor(self, surface: pygame.Surface):
        hint = self._font_sm.render("Select target  X=back", True, WHITE)
        surface.blit(hint, (6, 157))

    def _draw_magic_menu(self, surface: pygame.Surface):
        """Draw spell list overlay."""
        panel_x, panel_y = 4, 137
        panel_w, panel_h = 160, 60
        overlay = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        overlay.fill((10, 10, 40, 220))
        surface.blit(overlay, (panel_x, panel_y))
        pygame.draw.rect(surface, (180, 180, 200), (panel_x, panel_y, panel_w, panel_h), 1)

        title = self._font_sm.render("Magic - ESC:back", True, YELLOW)
        surface.blit(title, (panel_x + 2, panel_y + 2))

        for i, spell_id in enumerate(self._spell_list[:5]):
            iy = panel_y + 12 + i * 9
            spell = self._magic.spells.get(spell_id)
            if spell:
                label = f"{spell['name']:10s} MP{spell['mp_cost']:2d}"
            else:
                label = spell_id
            if i == self._magic_cursor:
                pygame.draw.rect(surface, (60, 60, 120), (panel_x + 1, iy, panel_w - 2, 9))
                color = YELLOW
            else:
                color = WHITE
            s = self._font_sm.render(label, True, color)
            surface.blit(s, (panel_x + 4, iy + 1))

    def _draw_item_menu(self, surface: pygame.Surface):
        """Draw usable items overlay."""
        panel_x, panel_y = 4, 137
        panel_w, panel_h = 160, 60
        overlay = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        overlay.fill((10, 30, 10, 220))
        surface.blit(overlay, (panel_x, panel_y))
        pygame.draw.rect(surface, (180, 200, 180), (panel_x, panel_y, panel_w, panel_h), 1)

        title = self._font_sm.render("Items - ESC:back", True, YELLOW)
        surface.blit(title, (panel_x + 2, panel_y + 2))

        for i, entry in enumerate(self._usable_items[:5]):
            iy = panel_y + 12 + i * 9
            item = self._inv.items.get(entry["item_id"], {})
            label = f"{item.get('name', entry['item_id'])[:12]:12s} x{entry['qty']}"
            if i == self._item_cursor:
                pygame.draw.rect(surface, (20, 80, 20), (panel_x + 1, iy, panel_w - 2, 9))
                color = YELLOW
            else:
                color = WHITE
            s = self._font_sm.render(label, True, color)
            surface.blit(s, (panel_x + 4, iy + 1))

    def _draw_victory_overlay(self, surface: pygame.Surface):
        overlay = pygame.Surface((NATIVE_W, NATIVE_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        surface.blit(overlay, (0, 0))

        lbl = self._font_lg.render("Victory!", True, YELLOW)
        surface.blit(lbl, lbl.get_rect(center=(NATIVE_W // 2, 70)))

        xp_surf = self._font_md.render(
            f"+{self._total_xp} XP   +{self._total_gold} Gold", True, WHITE
        )
        surface.blit(xp_surf, xp_surf.get_rect(center=(NATIVE_W // 2, 95)))

        for i, msg in enumerate(self._levelup_msgs):
            s = self._font_sm.render(msg, True, GREEN)
            surface.blit(s, s.get_rect(center=(NATIVE_W // 2, 110 + i * 12)))

        hint = self._font_sm.render("Press ENTER to continue", True, WHITE)
        surface.blit(hint, hint.get_rect(center=(NATIVE_W // 2, 200)))

    def _draw_defeat_overlay(self, surface: pygame.Surface):
        overlay = pygame.Surface((NATIVE_W, NATIVE_H), pygame.SRCALPHA)
        overlay.fill((80, 0, 0, 180))
        surface.blit(overlay, (0, 0))

        lbl = self._font_lg.render("Defeated…", True, RED)
        surface.blit(lbl, lbl.get_rect(center=(NATIVE_W // 2, NATIVE_H // 2)))
