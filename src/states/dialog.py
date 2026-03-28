"""Dialog state – Phase 4 full implementation."""
from __future__ import annotations

import json
import pygame
from src.states.base_state import BaseState
from src.ui.text_box import TextBox
from settings import WHITE, BLACK, DARK_GREY, YELLOW, NATIVE_W, NATIVE_H

DIALOG_PATH = "data/dialog.json"

# Quest flag → dialog branch mapping per NPC
_BRANCH_RULES: dict[str, list[tuple[str, str]]] = {
    # npc_id: [(flag_name, branch_name), ...] checked in order
    "ashenvale_elder": [
        ("defeated_lieutenant",  "after_lieutenant"),
        ("defeated_wolf_alpha",  "after_wolf_alpha"),
    ],
    "willowmere_healer": [
        ("found_subterra", "after_subterra"),
    ],
    "subterra_elder_marek": [
        ("met_elder_marek", "met_already"),
    ],
}


class DialogState(BaseState):
    """Typewriter dialog overlay; pushed on top of town/overworld states."""

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def enter(self, **kwargs):
        self._npc_id      = kwargs.get("npc_id", "")
        self._player      = kwargs.get("player")
        self._quest_flags: dict = kwargs.get(
            "quest_flags", getattr(self.game, "quest_flags", {})
        )

        # Capture the background frame from the state below us
        self._background = self._capture_background()

        # Load dialog data
        npc_data = self._load_npc_data()
        self._npc_name = npc_data.get("name", "???")
        self._lines    = self._select_branch(npc_data)

        self._line_idx = 0
        self._text_box: TextBox | None = self._make_box()

        self._font_name = pygame.font.SysFont("monospace", 7, bold=True)

    def exit(self):
        pass

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _capture_background(self) -> pygame.Surface:
        bg = pygame.Surface((NATIVE_W, NATIVE_H))
        bg.fill(BLACK)
        if self.game._state_stack:
            prev = self.game.states[self.game._state_stack[-1]]
            try:
                prev.draw(bg)
            except Exception:
                pass
        return bg

    def _load_npc_data(self) -> dict:
        try:
            with open(DIALOG_PATH, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data["npcs"].get(self._npc_id, {})
        except Exception as exc:
            print(f"[Dialog] Could not load dialog: {exc}")
            return {}

    def _select_branch(self, npc_data: dict) -> list[str]:
        dialogs = npc_data.get("dialogs", {})
        rules   = _BRANCH_RULES.get(self._npc_id, [])
        for flag, branch in rules:
            if self._quest_flags.get(flag) and branch in dialogs:
                return dialogs[branch]
        return dialogs.get("default", ["..."])

    def _make_box(self) -> TextBox | None:
        if not self._lines:
            return None
        return TextBox(
            self._lines[self._line_idx],
            x=8, y=NATIVE_H - 68,
            width=NATIVE_W - 16,
            height=60,
            font_size=7,
            typewriter_speed=40.0,
        )

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_input(self, event):
        if event.type != pygame.KEYDOWN:
            return
        key = event.key

        if key == pygame.K_ESCAPE:
            self.game.pop_state()
            return

        if key in (pygame.K_RETURN, pygame.K_z, pygame.K_SPACE):
            if self._text_box and self._text_box.advance():
                # Box complete – advance to next line or close
                self._line_idx += 1
                if self._line_idx < len(self._lines):
                    self._text_box = self._make_box()
                else:
                    self.game.pop_state()

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt: float):
        if self._text_box:
            self._text_box.update(dt)

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------

    def draw(self, surface: pygame.Surface):
        # Background: last rendered frame of the state below
        surface.blit(self._background, (0, 0))

        # Semi-transparent overlay to dim the background
        overlay = pygame.Surface((NATIVE_W, NATIVE_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100))
        surface.blit(overlay, (0, 0))

        if self._text_box:
            self._text_box.draw(surface)

        # NPC name tag above the text box
        name_surf = self._font_name.render(self._npc_name, True, YELLOW)
        surface.blit(name_surf, (10, NATIVE_H - 72))

        # Advance hint (show when text is fully revealed)
        if self._text_box and self._text_box.is_complete:
            hint = self._font_name.render("ENTER/Z to continue", True, (160, 160, 160))
            surface.blit(hint, hint.get_rect(right=NATIVE_W - 10, bottom=NATIVE_H - 4))
