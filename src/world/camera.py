import pygame
from settings import SCREEN_WIDTH, SCREEN_HEIGHT


class Camera:
    def __init__(
        self,
        world_width,
        world_height,
        viewport_width=SCREEN_WIDTH,
        viewport_height=SCREEN_HEIGHT,
    ):
        self.world_width = world_width
        self.world_height = world_height
        self.viewport_width = viewport_width
        self.viewport_height = viewport_height
        self.offset = pygame.Vector2(0, 0)

    def resize(self, width, height):
        self.viewport_width = width
        self.viewport_height = height

    def update(self, target):
        max_x = max(0, self.world_width - self.viewport_width)
        max_y = max(0, self.world_height - self.viewport_height)
        self.offset.x = max(
            0,
            min(max_x, target.position.x - self.viewport_width / 2),
        )
        self.offset.y = max(
            0,
            min(max_y, target.position.y - self.viewport_height / 2),
        )

    @property
    def x(self):
        return int(self.offset.x)

    @property
    def y(self):
        return int(self.offset.y)
