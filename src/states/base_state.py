"""Abstract base class that every game state inherits from."""
from abc import ABC, abstractmethod


class BaseState(ABC):
    def __init__(self, game):
        self.game = game

    @abstractmethod
    def enter(self, **kwargs):
        """Called when the state becomes active."""

    @abstractmethod
    def exit(self):
        """Called just before the state is deactivated."""

    @abstractmethod
    def handle_input(self, event):
        """Process a single pygame event."""

    @abstractmethod
    def update(self, dt: float):
        """Advance game logic. dt is seconds since last frame."""

    @abstractmethod
    def draw(self, surface):
        """Render to the native 256×224 surface."""
