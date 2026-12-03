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
from systems.audio_manager import load_sound
from systems.game_settings import GameSettings
from ui.health_bar import HealthBar
from world.tiled_map import PatrolRoute


ROOT = Path(__file__).resolve().parents[2]
ENEMY_SPRITES = ROOT / "assets" / "images" / "enemies"
EFFECTS = ROOT / "assets" / "images" / "effects"
SHEEP_SPRITES = ROOT / "assets" / "maps" / "resource" / "Meat" / "Sheep"
ENEMY_DRAW_SIZE = PLAYER_DRAW_SIZE


class Enemy(pygame.sprite.Sprite):

  def __init__(
      self,
      route: PatrolRoute,
      game_settings=None,
      audio_manager=None,
  ):
    super().__init__()
    self.route = route
    self.points = route.points
    self.x, self.y = self.points[0]
    self.unit_type = route.unit_type
    self.enemy_type = route.enemy_type
    self.game_settings = game_settings or GameSettings()
    self.audio_manager = audio_manager
    self.patrol_speed = route.speed
    self.chase_speed = route.chase_speed
    self.detection_radius = route.detection_radius
    self.lose_radius = route.lose_radius
    self.attack_range = 190 if self.enemy_type == "archer" else 44
    self.attack_cooldown = 0.0
    self.attacking = False
    self.jumping = False
    self.attack_type = 2
    self.attack_elapsed = 0.0
    self.attack_hit_applied = False
    self.dying = False
    self.death_elapsed = 0.0
    self.death_frame_index = 0
    self.facing = "down"
    self.jump_elapsed = 0.0
    self.jump_duration = 0.35
    self.jump_cooldown = 1.5
    self.hurt_elapsed = 0.0
    self.footsteps_sound = load_sound(
      "Walking In Suit Of Armour Sound Effect.mp3"
    )
    self.footsteps_channel = None

    self.state = "PATROL"
    self.patrol_direction = 1
    self.patrol_target_index = 1
    self.return_target = None
    self.chase_path = []
    self.chase_path_elapsed = 0.0
    self.chase_path_target = None

    if self.enemy_type == "sheep":
      self.sprite_folder = SHEEP_SPRITES
    else:
      unit_folder = "Red Units" if self.unit_type == "red" else "Black Units"
      self.sprite_folder = ENEMY_SPRITES / unit_folder / self._unit_folder_name()
    self._load_animations()
    self.death_effect_frames = self._load_death_effect_frames()
    self.attack_sounds = {
      1: load_sound("Sword Attack 1 Sound Effect.mp3"),
      2: load_sound("Sword Attack 2 Sound Effect.mp3"),
    }
    self.special_attack_sound = (
      load_sound("Arrow Sound Effect (Bow).mp3")
      if self.enemy_type == "archer"
      else load_sound("Heal Sound Effect.mp3")
      if self.enemy_type == "monk"
      else None
    )
    self.frame_index = 0
    self.animation_elapsed = 0.0
    self.image = self.idle_frames[0]
    self.rect = self.image.get_rect(center=(round(self.x), round(self.y)))

    base_health = 30 if self.enemy_type == "sheep" else 100
    self.max_health = round(
      base_health * self.game_settings.enemy_health_multiplier
    )
    self.health = self.max_health
    self.damage = (
      0
      if self.enemy_type == "sheep"
      else round(
        ENEMY_ATTACK_DAMAGE * self.game_settings.enemy_damage_multiplier
      )
    )
    self.health_bar = HealthBar(-25, -54, 50, 6, self.max_health)

  def _unit_folder_name(self):
    return {
      "warrior": "Warrior",
      "archer": "Archer",
      "lancer": "Lancer",
      "monk": "Monk",
      "pawn": "Pawn",
    }[self.enemy_type]

  def _load_animations(self):
    if self.enemy_type == "sheep":
      self.idle_frames = self._load_frames("Sheep_Idle.png", 128, 128)
      self.run_frames = self._load_frames("Sheep_Move.png", 128, 128)
      self.attack1_frames = self.idle_frames
      self.attack2_frames = self.idle_frames
    elif self.enemy_type == "warrior":
      self.idle_frames = self._load_frames("Warrior_Idle.png")
      self.run_frames = self._load_frames("Warrior_Run.png")
      self.attack1_frames = self._load_frames("Warrior_Attack1.png")
      self.attack2_frames = self._load_frames("Warrior_Attack2.png")
    elif self.enemy_type == "archer":
      self.idle_frames = self._load_frames("Archer_Idle.png")
      self.run_frames = self._load_frames("Archer_Run.png")
      self.attack1_frames = self._load_frames("Archer_Shoot.png")
      self.attack2_frames = self.attack1_frames
    elif self.enemy_type == "lancer":
      self.idle_frames = self._load_frames(
        "Lancer_Idle.png", 320, 320
      )
      self.run_frames = self._load_frames(
        "Lancer_Run.png", 320, 320
      )
      self.lancer_attack_frames = {
        "down": self._load_frames("Lancer_Down_Attack.png", 320, 320),
        "up": self._load_frames("Lancer_Up_Attack.png", 320, 320),
        "right": self._load_frames("Lancer_Right_Attack.png", 320, 320),
      }
      self.attack1_frames = self.lancer_attack_frames["down"]
      self.attack2_frames = self.lancer_attack_frames["right"]
    elif self.enemy_type == "monk":
      self.idle_frames = self._load_frames("Idle.png")
      self.run_frames = self._load_frames("Run.png")
      self.attack1_frames = self._load_frames("Heal.png")
      self.attack2_frames = self.attack1_frames
    else:
      self.idle_frames = self._load_frames("Pawn_Idle.png")
      self.run_frames = self._load_frames("Pawn_Run.png")
      self.attack1_frames = self._load_frames("Pawn_Interact Knife.png")
      self.attack2_frames = self.attack1_frames

  def apply_difficulty(self):
    health_ratio = self.health / self.max_health
    base_health = 30 if self.enemy_type == "sheep" else 100
    self.max_health = round(
      base_health * self.game_settings.enemy_health_multiplier
    )
    self.health = max(1, round(self.max_health * health_ratio))
    self.health_bar.max_health = self.max_health
    self.health_bar.health = self.health
    self.damage = (
      0
      if self.enemy_type == "sheep"
      else round(
        ENEMY_ATTACK_DAMAGE * self.game_settings.enemy_damage_multiplier
      )
    )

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

  def _load_frames(
      self,
      filename,
      frame_width=SPRITE_FRAME_WIDTH,
      frame_height=SPRITE_FRAME_HEIGHT,
  ):
    path = self.sprite_folder / filename
    if not path.exists():
      raise FileNotFoundError(f"No se encontró el sprite del enemigo: {path}")

    sheet = pygame.image.load(str(path)).convert_alpha()
    frames = []
    frame_count = sheet.get_width() // frame_width

    for index in range(frame_count):
      frame = pygame.Surface(
        (frame_width, frame_height),
        pygame.SRCALPHA,
      )
      frame.blit(
        sheet,
        (0, 0),
        (
          index * frame_width,
          0,
          frame_width,
          frame_height,
        ),
      )
      frames.append(
        pygame.transform.scale(frame, (ENEMY_DRAW_SIZE, ENEMY_DRAW_SIZE))
      )

    return frames

  @staticmethod
  def _load_death_effect_frames():
    sheet = pygame.image.load(str(EFFECTS / "Dust_01.png")).convert_alpha()
    frames = []
    for x in range(0, sheet.get_width(), 64):
      frame = sheet.subsurface((x, 0, 64, 64))
      frames.append(
        pygame.transform.scale(frame, (PLAYER_DRAW_SIZE, PLAYER_DRAW_SIZE))
      )
    return frames

  @staticmethod
  def _load_sound(filename):
    return load_sound(filename)

  def _attack_hitbox(self):
    reach = self.attack_range if self.enemy_type == "archer" else 44
    width = 48 if self.enemy_type == "archer" else 38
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
    if self.enemy_type == "lancer":
      self.attack_frames = self.lancer_attack_frames.get(
        self.facing,
        self.lancer_attack_frames["right"],
      )
    else:
      self.attack_frames = (
        self.attack2_frames
        if self.attack_type == 2
        else self.attack1_frames
      )
    if self.special_attack_sound is not None:
      self.special_attack_sound.play()
    else:
      self.attack_sounds[self.attack_type].play()

  def _update_attack(self, dt, player):
    frames = self.attack_frames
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
        player.take_damage(self.damage)

    if self.attack_elapsed >= len(frames) / ANIMATION_FPS:
      self.attacking = False
      self.attack_cooldown = 0.8
      self.frame_index = 0

  def update(self, player, world, dt):
    if self.dying:
      self.death_elapsed += dt
      self.death_frame_index = min(
        int(self.death_elapsed * ANIMATION_FPS),
        len(self.death_effect_frames) - 1,
      )
      if self.death_elapsed >= len(self.death_effect_frames) / ANIMATION_FPS:
        self.kill()
      return

    self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
    self.jump_cooldown = max(0.0, self.jump_cooldown - dt)
    self.hurt_elapsed = max(0.0, self.hurt_elapsed - dt)
    if self.jumping:
      self.jump_elapsed += dt
      if self.jump_elapsed >= self.jump_duration:
        self.jumping = False
        self.jump_elapsed = 0.0
    previous_position = (self.x, self.y)
    dist_to_player = math.hypot(
      player.position.x - self.x,
      player.position.y - self.y,
    )

    if self.enemy_type == "sheep":
      self._update_patrol(world, dt)
    else:
      self._update_state_machine(player, world, dt, dist_to_player)
    if (
        self.enemy_type != "archer"
        and self.enemy_type != "sheep"
        and self.state == "CHASE"
        and not self.attacking
        and not self.jumping
        and self.jump_cooldown <= 0
    ):
      self.jumping = True
      self.jump_elapsed = 0.0
      self.jump_cooldown = 3.0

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
      self.attack_frames
      if self.attacking
      else self.run_frames
      if walking or self.jumping
      else self.idle_frames
    )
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

  def take_damage(self, amount):
    if self.dying:
      return False
    self.health = max(0, self.health - amount)
    self.health_bar.health = self.health
    self.hurt_elapsed = 0.3
    return self.health == 0

  def begin_death(self):
    if self.dying:
      return
    self.dying = True
    self.death_elapsed = 0.0
    self.death_frame_index = 0
    if self.footsteps_channel is not None:
      self.footsteps_channel.stop()
      self.footsteps_channel = None

  def kill(self):
    if self.footsteps_channel is not None:
      self.footsteps_channel.stop()
      self.footsteps_channel = None
    super().kill()

  def draw(self, surface, offset=(0, 0)):
    if self.dying:
      frame = self.death_effect_frames[self.death_frame_index]
      surface.blit(
        frame,
        frame.get_rect(
          center=(
            round(self.x - offset[0]),
            round(self.y - offset[1]),
          )
        ),
      )
      return

    jump_height = (
      round(math.sin(math.pi * self.jump_elapsed / self.jump_duration) * 20)
      if self.jumping
      else 0
    )
    image = self.image
    if self.hurt_elapsed > 0:
      image = image.copy()
      image.fill((75, 0, 0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    surface.blit(
      image,
      self.rect.move(-offset[0], -offset[1] - jump_height),
    )
    if self.enemy_type != "sheep":
      self.health_bar.draw(
        surface,
        self.x - offset[0],
        self.y - offset[1] - jump_height,
      )