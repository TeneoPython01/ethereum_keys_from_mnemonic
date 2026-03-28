"""
EncounterSystem: tracks player steps and randomly triggers battles.

Usage
-----
    enc = EncounterSystem()
    enc.load_encounters("data/encounters.json")
    # each tile step:
    enemy_ids = enc.on_step("grasslands")
    if enemy_ids:
        # start battle with those enemy IDs
        ...
"""
from __future__ import annotations

import json
import random


class EncounterSystem:
    """Manages random encounter thresholds and encounter tables."""

    def __init__(self, min_steps: int = 80, max_steps: int = 120):
        self._min = min_steps
        self._max = max_steps

        self.step_count: float = 0.0
        self.step_threshold: int = random.randint(self._min, self._max)

        self._tables: dict[str, list[list[str]]] = {}

    # ------------------------------------------------------------------

    def load_encounters(self, path: str) -> None:
        with open(path, "r", encoding="utf-8") as fh:
            self._tables = json.load(fh)

    # ------------------------------------------------------------------

    def on_step(self, zone: str, delta: float = 1.0) -> list[str] | None:
        """
        Accumulate *delta* steps for *zone*.
        Returns a list of enemy IDs if an encounter triggers, else None.
        """
        self.step_count += delta
        if self.step_count >= self.step_threshold:
            self.reset()
            return self._pick_encounter(zone)
        return None

    def reset(self) -> None:
        """Reset the step counter and pick a new random threshold."""
        self.step_count = 0.0
        self.step_threshold = random.randint(self._min, self._max)

    # ------------------------------------------------------------------

    def _pick_encounter(self, zone: str) -> list[str]:
        table = self._tables.get(zone, [])
        if not table:
            # Fallback: single default enemy per zone
            fallbacks = {
                "grasslands":      ["dire_wolf"],
                "forest":          ["shadow_panther"],
                "mountains":       ["rock_golem"],
                "dark_lands":      ["black_knight_soldier"],
                "subterra_passage": ["cave_crawler"],
            }
            return fallbacks.get(zone, ["dire_wolf"])
        # Return a shallow copy so callers cannot mutate the encounter table
        return list(random.choice(table))
