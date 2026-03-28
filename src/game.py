"""
Core Game class: initialises pygame, owns the state machine, runs the loop.

Native resolution: 256×224 (SNES-like).
Displayed at 3× scale → 768×672 window.
"""
import sys
import pygame

from settings import (
    NATIVE_W, NATIVE_H, SCALE, SCREEN_W, SCREEN_H, FPS, TITLE, BLACK,
)
from src.states.title      import TitleState
from src.states.overworld  import OverworldState
from src.states.battle     import BattleState
from src.states.town       import TownState
from src.states.shop       import ShopState
from src.states.dialog     import DialogState
from src.states.pause_menu import PauseMenuState
from src.states.game_over  import GameOverState


class Game:
    """
    Owns the pygame window, the native surface, the clock, and the
    state-machine.  All game logic lives in individual State classes.
    """

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)

        # The window shown to the player
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))

        # Low-resolution canvas that every state draws onto; this is then
        # scaled up to fill the window once per frame.
        self.native = pygame.Surface((NATIVE_W, NATIVE_H))

        self.clock = pygame.time.Clock()

        # ------------------------------------------------------------------
        # State machine
        # ------------------------------------------------------------------
        # All state instances are created once and reused.
        self.states: dict = {
            "title":      TitleState(self),
            "overworld":  OverworldState(self),
            "battle":     BattleState(self),
            "town":       TownState(self),
            "shop":       ShopState(self),
            "dialog":     DialogState(self),
            "pause_menu": PauseMenuState(self),
            "game_over":  GameOverState(self),
        }

        # History stack – supports push/pop for overlay states (e.g. pause)
        self._state_stack: list[str] = []

        # Boot into the title screen
        self.current_state: str = "title"
        self.states["title"].enter()

    # ------------------------------------------------------------------
    # State-machine helpers
    # ------------------------------------------------------------------

    def change_state(self, name: str, **kwargs):
        """
        Cleanly exit the current state and enter *name*.
        Clears the history stack.
        """
        self.states[self.current_state].exit()
        self._state_stack.clear()
        self.current_state = name
        self.states[name].enter(**kwargs)

    def push_state(self, name: str, **kwargs):
        """
        Push the current state onto the stack and activate *name* on top.
        The previous state is suspended (not exited) – useful for overlays
        like pause menus.
        """
        self._state_stack.append(self.current_state)
        self.current_state = name
        self.states[name].enter(**kwargs)

    def pop_state(self):
        """Return to the most recently pushed state."""
        if not self._state_stack:
            return
        self.states[self.current_state].exit()
        self.current_state = self._state_stack.pop()

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0   # seconds

            # --- Events -------------------------------------------------
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    break
                self.states[self.current_state].handle_input(event)

            # --- Update -------------------------------------------------
            self.states[self.current_state].update(dt)

            # --- Draw ---------------------------------------------------
            self.native.fill(BLACK)
            self.states[self.current_state].draw(self.native)

            # Scale native canvas → window
            pygame.transform.scale(self.native, (SCREEN_W, SCREEN_H), self.screen)
            pygame.display.flip()

        pygame.quit()
        sys.exit()
