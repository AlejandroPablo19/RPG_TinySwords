"""Opciones modificables desde el menú durante la partida."""

from dataclasses import dataclass, field

from settings import SCREEN_HEIGHT, SCREEN_WIDTH


RESOLUTIONS = ((SCREEN_WIDTH, SCREEN_HEIGHT), (1280, 720), (1600, 900))
DIFFICULTIES = ("Fácil", "Normal", "Difícil")


@dataclass
class GameSettings:
    volume: float = 0.65
    resolution: tuple[int, int] = (SCREEN_WIDTH, SCREEN_HEIGHT)
    difficulty: str = "Normal"
    controls: dict[str, str] = field(
        default_factory=lambda: {
            "up": "w",
            "down": "s",
            "left": "a",
            "right": "d",
            "attack": "space",
            "shoot": "f",
            "interact": "e",
            "inventory": "i",
            "jump": "x",
        }
    )

    @property
    def player_damage_multiplier(self) -> float:
        return {"Fácil": 1.25, "Normal": 1.0, "Difícil": 0.75}[
            self.difficulty
        ]

    @property
    def enemy_damage_multiplier(self) -> float:
        return {"Fácil": 0.75, "Normal": 1.0, "Difícil": 1.35}[
            self.difficulty
        ]

    @property
    def enemy_health_multiplier(self) -> float:
        return {"Fácil": 0.8, "Normal": 1.0, "Difícil": 1.3}[
            self.difficulty
        ]

    def cycle_resolution(self, direction: int) -> tuple[int, int]:
        index = RESOLUTIONS.index(self.resolution)
        self.resolution = RESOLUTIONS[(index + direction) % len(RESOLUTIONS)]
        return self.resolution

    def cycle_difficulty(self, direction: int) -> str:
        index = DIFFICULTIES.index(self.difficulty)
        self.difficulty = DIFFICULTIES[
            (index + direction) % len(DIFFICULTIES)
        ]
        return self.difficulty
