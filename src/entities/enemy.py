import math
from pathlib import Path

import pygame

from settings import (
  ANIMATION_FPS,
  ENEMY_ATTACK_DAMAGE,
  PLAYER_DRAW_SIZE,
  PLAYER_COLLISION_HEIGHT,
  PLAYER_COLLISION_OFFSET_Y,
  PLAYER_COLLISION_WIDTH,
  SPRITE_FRAME_HEIGHT,
  SPRITE_FRAME_WIDTH,
)
from ui.health_bar import HealthBar
from world.tiled_map import PatrolRoute


ROOT = Path(__file__).resolve().parents[2]
ENEMY_SPRITES = ROOT / "assets" / "images" / "enemies"
SOUNDS = ROOT / "assets" / "sounds"
ENEMY_DRAW_SIZE = PLAYER_DRAW_SIZE


class Enemy(pygame.sprite.Sprite):

  def __init__(self, route: PatrolRoute):
    super().__init__()
    self.route = route
    self.points = route.points
    self.x, self.y = self.points[0]
    self.unit_type = route.unit_type
    self.patrol_speed = route.speed
    self.chase_speed = route.chase_speed
    self.detection_radius = route.detection_radius
    self.lose_radius = route.lose_radius
    self.attack_range = 40
    self.attack_cooldown = 0.0
    self.attacking = False
    self.attack_type = 2
    self.attack_elapsed = 0.0
    self.attack_hit_applied = False
    self.facing = "down"
    footsteps_path = SOUNDS / "Walking In Suit Of Armour Sound Effect.mp3"
    if not footsteps_path.exists():
      raise FileNotFoundError(f"No se encontró el sonido: {footsteps_path}")
    self.footsteps_sound = pygame.mixer.Sound(str(footsteps_path))
    self.footsteps_channel = None

    self.state = "PATROL"
    self.patrol_direction = 1
    self.patrol_target_index = 1
    self.return_target = None
    self.chase_path = []
    self.chase_path_elapsed = 0.0
    self.chase_path_target = None

    unit_folder = "Red Units" if self.unit_type == "red" else "Black Units"
    self.sprite_folder = ENEMY_SPRITES / unit_folder / "Warrior"
    self.idle_frames = self._load_frames("Warrior_Idle.png")
    self.run_frames = self._load_frames("Warrior_Run.png")
    self.attack1_frames = self._load_frames("Warrior_Attack1.png")
    self.attack2_frames = self._load_frames("Warrior_Attack2.png")
    self.attack_sounds = {
      1: self._load_sound("Sword Attack 1 Sound Effect.mp3"),
      2: self._load_sound("Sword Attack 2 Sound Effect.mp3"),
    }
    self.frame_index = 0
    self.animation_elapsed = 0.0
    self.image = self.idle_frames[0]
    self.rect = self.image.get_rect(center=(round(self.x), round(self.y)))

    self.max_health = 100
    self.health = 100
    self.health_bar = HealthBar(-25, -54, 50, 6, self.max_health)

  @property
  def collision_rect(self):
    return pygame.Rect(
      round(self.x - PLAYER_COLLISION_WIDTH / 2),
      round(
        self.y
        + PLAYER_COLLISION_OFFSET_Y
        - PLAYER_COLLISION_HEIGHT / 2
      ),
      PLAYER_COLLISION_WIDTH,
      PLAYER_COLLISION_HEIGHT,
    )

  def _move(self, dx, dy, world):
    moved_x = False
    moved_y = False

    next_x = self.x + dx
    self.x = next_x
    if (
        self.x < ENEMY_DRAW_SIZE / 2
        or self.x > world.width - ENEMY_DRAW_SIZE / 2
        or self.y < ENEMY_DRAW_SIZE / 2
        or self.y > world.height - ENEMY_DRAW_SIZE / 2
        or world.collides(self.collision_rect)
    ):
      self.x -= dx
    else:
      moved_x = dx != 0

    next_y = self.y + dy
    self.y = next_y
    if (
        self.x < ENEMY_DRAW_SIZE / 2
        or self.x > world.width - ENEMY_DRAW_SIZE / 2
        or self.y < ENEMY_DRAW_SIZE / 2
        or self.y > world.height - ENEMY_DRAW_SIZE / 2
        or world.collides(self.collision_rect)
    ):
      self.y -= dy
    else:
      moved_y = dy != 0

    return moved_x or moved_y

  def _face_movement(self, dx, dy):
    if abs(dx) >= abs(dy) and dx != 0:
      self.facing = "right" if dx > 0 else "left"
    elif dy != 0:
      self.facing = "down" if dy > 0 else "up"

  def _move_towards(self, target, speed, world, dt):
    dx = target[0] - self.x
    dy = target[1] - self.y
    distance = math.hypot(dx, dy)
    if distance <= 0:
      return True

    step = min(speed * dt, distance)
    move_x = dx / distance * step
    move_y = dy / distance * step
    self._face_movement(move_x, move_y)
    self._move(move_x, move_y, world)
    return math.hypot(target[0] - self.x, target[1] - self.y) <= 0.1

  def _advance_patrol_target(self):
    next_index = self.patrol_target_index + self.patrol_direction
    if next_index < 0 or next_index >= len(self.points):
      self.patrol_direction *= -1
      next_index = self.patrol_target_index + self.patrol_direction
    self.patrol_target_index = next_index

  def _nearest_route_point(self):
    return min(
      self.points,
      key=lambda point: math.hypot(point[0] - self.x, point[1] - self.y),
    )

  def _begin_return(self):
    self.state = "RETURN"
    self.return_target = self._nearest_route_point()

  def _update_patrol(self, world, dt):
    target = self.points[self.patrol_target_index]
    if self._move_towards(target, self.patrol_speed, world, dt):
      self._advance_patrol_target()

  def _follow_player_path(self, player, world, dt):
    player_target = (player.position.x, player.position.y)
    target_moved = (
      self.chase_path_target is None
      or math.dist(player_target, self.chase_path_target) >= 32
    )
    self.chase_path_elapsed -= dt
    if self.chase_path_elapsed <= 0 or target_moved:
      self.chase_path = world.find_path(
        (self.x, self.y),
        player_target,
      )
      self.chase_path_target = player_target
      self.chase_path_elapsed = 0.25

    while self.chase_path and math.dist(
        (self.x, self.y),
        self.chase_path[0],
    ) <= 2:
      self.chase_path.pop(0)

    if self.chase_path:
      self._move_towards(
        self.chase_path[0],
        self.chase_speed,
        world,
        dt,
      )

  def _update_state_machine(self, player, world, dt, dist_to_player):
    if self.state == "PATROL":
      self._update_patrol(world, dt)
      if not player.is_dead and dist_to_player <= self.detection_radius:
        self.state = "CHASE"
    elif self.state == "CHASE":
      if (
          player.is_dead
          or dist_to_player > self.lose_radius
      ):
        self._begin_return()
      elif self.attacking:
        return
      elif dist_to_player <= self.attack_range:
        if self.attack_cooldown <= 0:
          self._start_attack(player)
      elif dist_to_player > 0:
        self._follow_player_path(player, world, dt)
    elif self.state == "RETURN":
      if self.return_target is None:
        self._begin_return()
      elif self._move_towards(
          self.return_target,
          self.patrol_speed,
          world,
          dt,
      ):
        self.patrol_target_index = self.points.index(self.return_target)
        self._advance_patrol_target()
        self.return_target = None
        self.state = "PATROL"

  def _load_frames(self, filename):
    path = self.sprite_folder / filename
    if not path.exists():
      raise FileNotFoundError(f"No se encontró el sprite del enemigo: {path}")

    sheet = pygame.image.load(str(path)).convert_alpha()
    frames = []
    frame_count = sheet.get_width() // SPRITE_FRAME_WIDTH

    for index in range(frame_count):
      frame = pygame.Surface(
        (SPRITE_FRAME_WIDTH, SPRITE_FRAME_HEIGHT),
        pygame.SRCALPHA,
      )
      frame.blit(
        sheet,
        (0, 0),
        (
          index * SPRITE_FRAME_WIDTH,
          0,
          SPRITE_FRAME_WIDTH,
          SPRITE_FRAME_HEIGHT,
        ),
      )
      frames.append(
        pygame.transform.scale(frame, (ENEMY_DRAW_SIZE, ENEMY_DRAW_SIZE))
      )

    return frames

  @staticmethod
  def _load_sound(filename):
    path = SOUNDS / filename
    if not path.exists():
      raise FileNotFoundError(f"No se encontró el sonido: {path}")
    return pygame.mixer.Sound(str(path))

  def _attack_hitbox(self):
    reach = 44
    width = 38
    center_x = round(self.x)
    center_y = round(self.y + PLAYER_COLLISION_OFFSET_Y)
    if self.facing == "up":
      return pygame.Rect(center_x - width // 2, center_y - reach + 11, width, reach)
    if self.facing == "down":
      return pygame.Rect(center_x - width // 2, center_y - 11, width, reach)
    if self.facing == "left":
      return pygame.Rect(center_x - reach + 11, center_y - width // 2, reach, width)
    return pygame.Rect(center_x - 11, center_y - width // 2, reach, width)

  def _start_attack(self, player):
    dx = player.position.x - self.x
    dy = player.position.y - self.y
    if abs(dx) > abs(dy):
      self.facing = "right" if dx > 0 else "left"
    else:
      self.facing = "down" if dy > 0 else "up"

    self.attacking = True
    self.attack_type = 1 if self.attack_type == 2 else 2
    self.attack_elapsed = 0.0
    self.attack_hit_applied = False
    self.frame_index = 0
    self.attack_sounds[self.attack_type].play()

  def _update_attack(self, dt, player):
    frames = self.attack2_frames if self.attack_type == 2 else self.attack1_frames
    self.attack_elapsed += dt
    self.frame_index = min(
      int(self.attack_elapsed * ANIMATION_FPS),
      len(frames) - 1,
    )
    hit_frame = max(1, len(frames) // 2)
    if (
        self.frame_index >= hit_frame
        and not self.attack_hit_applied
    ):
      self.attack_hit_applied = True
      if self._attack_hitbox().colliderect(player.collision_rect):
        player.take_damage(ENEMY_ATTACK_DAMAGE)

    if self.attack_elapsed >= len(frames) / ANIMATION_FPS:
      self.attacking = False
      self.attack_cooldown = 0.8
      self.frame_index = 0

  def update(self, player, world, dt):
    self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
    previous_position = (self.x, self.y)
    dist_to_player = math.hypot(
      player.position.x - self.x,
      player.position.y - self.y,
    )

    self._update_state_machine(player, world, dt, dist_to_player)

    if self.attacking:
      self._update_attack(dt, player)

    walking = previous_position != (self.x, self.y) and not self.attacking
    if walking:
      if (
          self.footsteps_channel is None
          or not self.footsteps_channel.get_busy()
      ):
        self.footsteps_channel = self.footsteps_sound.play(loops=-1)
    elif self.footsteps_channel is not None:
      self.footsteps_channel.stop()
      self.footsteps_channel = None

    frames = (
      self.attack2_frames if self.attack_type == 2 else self.attack1_frames
    ) if self.attacking else self.run_frames
    self.animation_elapsed += dt
    if not self.attacking and self.animation_elapsed >= 1 / ANIMATION_FPS:
      self.animation_elapsed = 0.0
      self.frame_index = (self.frame_index + 1) % len(frames)

    frame = frames[self.frame_index % len(frames)]
    if self.facing == "left":
      frame = pygame.transform.flip(frame, True, False)
    self.image = frame
    self.rect = self.image.get_rect(center=(round(self.x), round(self.y)))
    self.health_bar.health = self.health

  def kill(self):
    if self.footsteps_channel is not None:
      self.footsteps_channel.stop()
      self.footsteps_channel = None
    super().kill()

  def draw(self, surface):
    surface.blit(self.image, self.rect)
    self.health_bar.draw(surface, self.x, self.y)