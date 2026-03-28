"""Shop state – Phase 4 full implementation."""
from __future__ import annotations

import json
import pygame
from src.states.base_state import BaseState
from settings import (
    WHITE, YELLOW, BLACK, GREEN, GREY, RED, NATIVE_W, NATIVE_H,
)

SHOPS_PATH = "data/shops.json"
ITEMS_PATH = "data/items.json"

_TAB_BUY  = "BUY"
_TAB_SELL = "SELL"


class ShopState(BaseState):
    """Two-panel shop: BUY from shop inventory, SELL from player inventory."""

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def enter(self, **kwargs):
        self._shop_id = kwargs.get("shop_id", "")
        self._player  = kwargs.get("player")

        # Load data
        self._shop_data:  dict       = {}
        self._items_data: dict[str, dict] = {}
        self._load_data()

        self._tab        = _TAB_BUY
        self._buy_cursor = 0
        self._sell_cursor= 0
        self._message    = ""
        self._msg_timer  = 0.0

        self._font_lg = pygame.font.SysFont("monospace", 9, bold=True)
        self._font_md = pygame.font.SysFont("monospace", 8, bold=True)
        self._font_sm = pygame.font.SysFont("monospace", 7)

    def exit(self):
        pass

    # ------------------------------------------------------------------
    # Data helpers
    # ------------------------------------------------------------------

    def _load_data(self) -> None:
        try:
            with open(SHOPS_PATH, "r", encoding="utf-8") as fh:
                self._shop_data = json.load(fh).get(self._shop_id, {})
        except Exception as exc:
            print(f"[Shop] Cannot load shops: {exc}")
        try:
            with open(ITEMS_PATH, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            self._items_data = {item["id"]: item for item in raw["items"]}
        except Exception as exc:
            print(f"[Shop] Cannot load items: {exc}")

    @property
    def _shop_item_ids(self) -> list[str]:
        return self._shop_data.get("items", [])

    @property
    def _player_inv(self) -> list[dict]:
        return self._player.inventory if self._player else []

    def _item(self, item_id: str) -> dict:
        return self._items_data.get(item_id, {"name": item_id, "price": 0, "description": ""})

    def _sell_price(self, item_id: str) -> int:
        ratio = self._shop_data.get("sell_ratio", 0.5)
        return max(1, int(self._item(item_id).get("price", 0) * ratio))

    def _is_equipped(self, item_id: str) -> bool:
        if not self._player:
            return False
        slots = ["weapon", "shield", "helmet", "armor", "accessory"]
        return any(getattr(self._player, s, None) == item_id for s in slots)

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_input(self, event):
        if event.type != pygame.KEYDOWN:
            return
        key = event.key

        if key == pygame.K_ESCAPE or key == pygame.K_x:
            self.game.pop_state()
            return

        # Tab switch
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            self._tab = _TAB_SELL if self._tab == _TAB_BUY else _TAB_BUY
            return

        if self._tab == _TAB_BUY:
            self._handle_buy_input(key)
        else:
            self._handle_sell_input(key)

    def _handle_buy_input(self, key: int) -> None:
        ids = self._shop_item_ids
        if not ids:
            return
        if key in (pygame.K_UP, pygame.K_w):
            self._buy_cursor = (self._buy_cursor - 1) % len(ids)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self._buy_cursor = (self._buy_cursor + 1) % len(ids)
        elif key in (pygame.K_RETURN, pygame.K_z):
            self._do_buy(ids[self._buy_cursor])

    def _handle_sell_input(self, key: int) -> None:
        inv = self._player_inv
        if not inv:
            return
        if key in (pygame.K_UP, pygame.K_w):
            self._sell_cursor = (self._sell_cursor - 1) % len(inv)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self._sell_cursor = (self._sell_cursor + 1) % len(inv)
        elif key in (pygame.K_RETURN, pygame.K_z):
            if self._sell_cursor < len(inv):
                self._do_sell(inv[self._sell_cursor]["item_id"])

    def _do_buy(self, item_id: str) -> None:
        item  = self._item(item_id)
        price = item.get("price", 0)
        if not self._player:
            return
        if self._player.gold < price:
            self._flash("Not enough gold!")
            return
        self._player.gold -= price
        # Add to inventory
        for entry in self._player.inventory:
            if entry["item_id"] == item_id:
                entry["qty"] = min(99, entry["qty"] + 1)
                break
        else:
            self._player.inventory.append({"item_id": item_id, "qty": 1})
        self._flash(f"Bought {item.get('name', item_id)}!")

    def _do_sell(self, item_id: str) -> None:
        if self._is_equipped(item_id):
            self._flash("Unequip it first!")
            return
        sell = self._sell_price(item_id)
        item = self._item(item_id)
        inv  = self._player_inv
        for entry in inv:
            if entry["item_id"] == item_id:
                entry["qty"] -= 1
                if entry["qty"] <= 0:
                    inv.remove(entry)
                    if self._sell_cursor >= len(inv):
                        self._sell_cursor = max(0, len(inv) - 1)
                self._player.gold += sell  # type: ignore[union-attr]
                self._flash(f"Sold {item.get('name', item_id)} +{sell}G")
                return
        self._flash("Item not found.")

    def _flash(self, msg: str) -> None:
        self._message  = msg
        self._msg_timer = 2.0

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt: float):
        if self._msg_timer > 0:
            self._msg_timer -= dt

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------

    def draw(self, surface: pygame.Surface):
        surface.fill((15, 15, 35))

        # ── Title bar ────────────────────────────────────────────────
        shop_name = self._shop_data.get("name", self._shop_id)
        title = self._font_lg.render(shop_name, True, YELLOW)
        surface.blit(title, title.get_rect(centerx=NATIVE_W // 2, y=2))

        # ── Tab buttons ──────────────────────────────────────────────
        for i, tab in enumerate([_TAB_BUY, _TAB_SELL]):
            tx = 30 + i * 90
            active = (tab == self._tab)
            col = (60, 60, 120) if active else (30, 30, 60)
            pygame.draw.rect(surface, col, (tx, 14, 60, 12))
            pygame.draw.rect(surface, (180, 180, 200), (tx, 14, 60, 12), 1)
            tc = YELLOW if active else WHITE
            ts = self._font_sm.render(tab, True, tc)
            surface.blit(ts, ts.get_rect(centerx=tx + 30, centery=20))

        # ── Panels ───────────────────────────────────────────────────
        panel_y = 28
        panel_h = NATIVE_H - 28 - 30
        mid_x   = NATIVE_W // 2

        # Left panel: shop inventory
        pygame.draw.rect(surface, (20, 20, 50), (0, panel_y, mid_x - 1, panel_h))
        pygame.draw.rect(surface, (80, 80, 120), (0, panel_y, mid_x - 1, panel_h), 1)
        lhdr = self._font_sm.render("SHOP", True, (180, 180, 220))
        surface.blit(lhdr, (4, panel_y + 2))
        self._draw_shop_list(surface, 4, panel_y + 12, mid_x - 8, panel_h - 14)

        # Right panel: player inventory
        pygame.draw.rect(surface, (20, 20, 50), (mid_x + 1, panel_y, mid_x - 1, panel_h))
        pygame.draw.rect(surface, (80, 80, 120), (mid_x + 1, panel_y, mid_x - 1, panel_h), 1)
        rhdr = self._font_sm.render("INVENTORY", True, (180, 180, 220))
        surface.blit(rhdr, (mid_x + 4, panel_y + 2))
        self._draw_player_list(surface, mid_x + 4, panel_y + 12, mid_x - 8, panel_h - 14)

        # ── Bottom bar ───────────────────────────────────────────────
        by = NATIVE_H - 28
        pygame.draw.rect(surface, (10, 10, 30), (0, by, NATIVE_W, 28))
        pygame.draw.rect(surface, (80, 80, 120), (0, by, NATIVE_W, 28), 1)
        gold_txt = f"Gold: {self._player.gold if self._player else 0}"
        surface.blit(self._font_sm.render(gold_txt, True, YELLOW), (4, by + 3))

        # Description of selected item
        desc = self._selected_description()
        if desc:
            ds = self._font_sm.render(desc[:40], True, WHITE)
            surface.blit(ds, (4, by + 14))

        # Flash message
        if self._msg_timer > 0:
            ms = self._font_sm.render(self._message, True, GREEN)
            surface.blit(ms, ms.get_rect(right=NATIVE_W - 4, y=by + 3))

        # Controls hint
        hint = self._font_sm.render("L/R:tab  UP/DN:nav  Z:confirm  ESC:exit", True, GREY)
        surface.blit(hint, hint.get_rect(centerx=NATIVE_W // 2, bottom=NATIVE_H - 1))

    def _draw_shop_list(self, surface, x, y, w, h) -> None:
        ids    = self._shop_item_ids
        active = (self._tab == _TAB_BUY)
        for i, iid in enumerate(ids):
            iy = y + i * 9
            if iy + 9 > y + h:
                break
            item  = self._item(iid)
            name  = item.get("name", iid)[:12]
            price = item.get("price", 0)
            label = f"{name:<12} {price:>4}G"
            sel   = active and (i == self._buy_cursor)
            if sel:
                pygame.draw.rect(surface, (50, 50, 100), (x, iy, w, 9))
            color = YELLOW if sel else WHITE
            surface.blit(self._font_sm.render(label, True, color), (x + 1, iy + 1))

    def _draw_player_list(self, surface, x, y, w, h) -> None:
        inv    = self._player_inv
        active = (self._tab == _TAB_SELL)
        for i, entry in enumerate(inv):
            iy = y + i * 9
            if iy + 9 > y + h:
                break
            iid  = entry["item_id"]
            item = self._item(iid)
            name = item.get("name", iid)[:10]
            qty  = entry["qty"]
            sp   = self._sell_price(iid)
            eqp  = " E" if self._is_equipped(iid) else ""
            label = f"{name:<10}x{qty} {sp}G{eqp}"
            sel   = active and (i == self._sell_cursor)
            if sel:
                pygame.draw.rect(surface, (50, 50, 100), (x, iy, w, 9))
            color = (150, 150, 150) if self._is_equipped(iid) else (YELLOW if sel else WHITE)
            surface.blit(self._font_sm.render(label[:22], True, color), (x + 1, iy + 1))

    def _selected_description(self) -> str:
        if self._tab == _TAB_BUY:
            ids = self._shop_item_ids
            if ids and 0 <= self._buy_cursor < len(ids):
                return self._item(ids[self._buy_cursor]).get("description", "")
        else:
            inv = self._player_inv
            if inv and 0 <= self._sell_cursor < len(inv):
                return self._item(inv[self._sell_cursor]["item_id"]).get("description", "")
        return ""
