"""Utility: frame-based animation controller."""


class AnimationController:
    """
    Manages named animations, each being a list of pygame.Surface frames.

    Usage::

        anim = AnimationController()
        anim.add("walk_down", frames_list, fps=8)
        anim.play("walk_down")
        current_frame = anim.get_frame()
        anim.update(dt)
    """

    def __init__(self):
        # name → {"frames": [...], "fps": float}
        self._animations: dict = {}
        self._current: str | None = None
        self._frame_index: int = 0
        self._timer: float = 0.0

    # ------------------------------------------------------------------
    def add(self, name: str, frames: list, fps: float = 8.0):
        """Register an animation."""
        self._animations[name] = {"frames": frames, "fps": fps}

    def play(self, name: str):
        """Switch to animation *name*. Resets frame counter if changed."""
        if name not in self._animations:
            return
        if self._current != name:
            self._current = name
            self._frame_index = 0
            self._timer = 0.0

    def update(self, dt: float):
        """Advance animation timer and flip frame when due."""
        if self._current is None:
            return
        anim = self._animations[self._current]
        fps = anim["fps"]
        if fps <= 0:
            return
        self._timer += dt
        frame_duration = 1.0 / fps
        while self._timer >= frame_duration:
            self._timer -= frame_duration
            self._frame_index = (self._frame_index + 1) % len(anim["frames"])

    def get_frame(self):
        """Return the current frame surface, or None if no animation set."""
        if self._current is None:
            return None
        anim = self._animations[self._current]
        return anim["frames"][self._frame_index]

    @property
    def current(self) -> str | None:
        return self._current
