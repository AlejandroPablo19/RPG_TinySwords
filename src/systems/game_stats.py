"""Estado de campaña compartido por la partida y el HUD."""

from dataclasses import dataclass


@dataclass
class GameStats:
    lives: int
    current_level: int = 1
    deaths: int = 0
    enemies_defeated: int = 0
    enemies_total: int = 0
    level_enemies_defeated: int = 0
    level_enemies_total: int = 0
    gold: int = 0
    score: int = 0
    elapsed_time: float = 0.0
    time_bonus: int = 0

    @property
    def enemies_remaining(self) -> int:
        return max(0, self.enemies_total - self.enemies_defeated)

    @property
    def level_enemies_remaining(self) -> int:
        return max(
            0,
            self.level_enemies_total - self.level_enemies_defeated,
        )
