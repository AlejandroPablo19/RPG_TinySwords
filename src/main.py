"""Punto de entrada del RPG."""

import pygame

from settings import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    SCREEN_TITLE,
    FPS,
    MATCH_DURATION,
    PLAYER_LIVES,
    ENEMY_SCORE,
    PLAYER_HEAL_WATER_COST,
    PLAYER_ATTACK_ENERGY_COST,
)

from entities.player import Player
from world.tiled_map import TiledMap
from systems.save_game import save_game, load_game

from entities.enemy import Enemy
from entities.arrow import Arrow
from ui.hud import GameHUD

def main():
    pygame.init()

    screen = pygame.display.set_mode(
        (SCREEN_WIDTH, SCREEN_HEIGHT)
    )
    pygame.display.set_caption(SCREEN_TITLE)

    clock = pygame.time.Clock()
    hud = GameHUD()

    # Cargar mapa y colisiones.
    world = TiledMap()

    # Recuperar la posición guardada, si existe.
    saved_position = load_game()

    if saved_position is not None:
        start_x = saved_position["x"]
        start_y = saved_position["y"]
    else:
        start_x = world.width / 2
        start_y = world.height * 0.75

    if world.collides(
        pygame.Rect(round(start_x - 15), round(start_y + 11), 30, 22)
    ):
        start_x = world.width / 2
        start_y = world.height * 0.75

    def create_player():
        new_player = Player(start_x, start_y)
        new_player.respawn()
        return new_player

    def create_enemies():
        return pygame.sprite.Group(
            *(Enemy(route) for route in world.patrol_routes)
        )

    player = create_player()
    enemy_group = create_enemies()
    arrow_group = pygame.sprite.Group()
    map_bounds = pygame.Rect(0, 0, world.width, world.height)
    total_enemies = len(enemy_group)
    lives = PLAYER_LIVES
    deaths = 0
    score = 0
    elapsed_time = 0.0
    game_state = "playing"
    death_counted = False

    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_game(player)
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if game_state == "paused":
                        game_state = "playing"
                    elif game_state == "playing":
                        game_state = "paused"
                    elif game_state in ("game_over", "victory"):
                        save_game(player)
                        running = False

                elif event.key == pygame.K_F5:
                    save_game(player)

                elif game_state == "paused":
                    if event.key == pygame.K_p:
                        game_state = "playing"
                    elif event.key == pygame.K_r:
                        game_state = "restart"
                    elif event.key == pygame.K_q:
                        save_game(player)
                        running = False
                elif game_state == "playing":
                    if event.key == pygame.K_p:
                        game_state = "paused"
                    elif event.key == pygame.K_SPACE:
                        player.start_attack()
                    elif event.key == pygame.K_r:
                        if player.is_dead and lives > 0:
                            player.respawn()
                    elif event.key == pygame.K_f:
                        arrow = player.shoot_arrow()
                        if arrow is not None:
                            arrow_group.add(arrow)

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for action, button in hud.menu_buttons.items():
                    if button.collidepoint(event.pos):
                        if action == "resume":
                            game_state = "playing"
                        elif action == "restart":
                            game_state = "restart"
                        elif action == "exit":
                            save_game(player)
                            running = False
                        break

        if not running:
            break

        if game_state == "restart":
            player._update_footsteps(False)
            for enemy in enemy_group:
                enemy.kill()
            player = create_player()
            enemy_group = create_enemies()
            arrow_group.empty()
            total_enemies = len(enemy_group)
            lives = PLAYER_LIVES
            deaths = 0
            score = 0
            elapsed_time = 0.0
            death_counted = False
            game_state = "playing"

        if game_state == "playing":
            elapsed_time = min(MATCH_DURATION, elapsed_time + dt)
            keys = pygame.key.get_pressed()
            player.update(dt, keys, world)

            attack_hit = player.consume_attack_hit()
            if attack_hit is not None:
                hitbox, damage = attack_hit
                for enemy in enemy_group:
                    if enemy.collision_rect.colliderect(hitbox):
                        enemy.health = max(0, enemy.health - damage)
                        enemy.health_bar.health = enemy.health
                        if enemy.health == 0:
                            enemy.kill()
                            score += ENEMY_SCORE

            # Actualizar enemigos después de actualizar al jugador.
            for enemy in enemy_group:
                enemy.update(player, world, dt)

            arrow_group.update(dt)
            for arrow in arrow_group:
                if not map_bounds.colliderect(arrow.rect):
                    arrow.kill()
                    continue

                for enemy in pygame.sprite.spritecollide(arrow, enemy_group, False):
                    player.sounds["arrow_hit"].play()
                    enemy.health -= arrow.damage
                    enemy.health_bar.health = max(0, enemy.health)
                    arrow.kill()
                    if enemy.health <= 0:
                        enemy.kill()
                        score += ENEMY_SCORE
                    break

            if player.is_dead and not death_counted:
                deaths += 1
                lives -= 1
                death_counted = True
                if lives > 0:
                    player.position.update(start_x, start_y)
            elif not player.is_dead:
                death_counted = False

            if lives <= 0 or elapsed_time >= MATCH_DURATION:
                game_state = "game_over"
            elif total_enemies > 0 and len(enemy_group) == 0:
                game_state = "victory"

        # Dibujar el mapa completo sin cámara.
        world.draw(screen)

        # Dibujar enemigos entre el mapa y el jugador.
        for enemy in enemy_group:
            enemy.draw(screen)

        for arrow in arrow_group:
            arrow.draw(screen)

        # Dibujar al jugador encima del escenario.
        player.draw(screen)

        remaining_time = max(0, MATCH_DURATION - elapsed_time)
        defeated = total_enemies - len(enemy_group)
        hud.draw(
            screen,
            remaining_time,
            lives,
            deaths,
            score,
            defeated,
            total_enemies,
            elapsed_time,
            player.water,
            player.energy,
        )
        if game_state != "playing":
            hud.draw_result(
                screen,
                game_state,
                remaining_time,
                lives,
                score,
                deaths,
                defeated,
                total_enemies,
                player.water,
                player.energy,
            )

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()