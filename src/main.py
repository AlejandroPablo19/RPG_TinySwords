"""Punto de entrada de la campaña RPG."""

import pygame

from entities.enemy import Enemy
from entities.player import Player
from settings import (
    ENEMY_SCORE,
    FPS,
    MATCH_DURATION,
    PLAYER_LIVES,
    POWERUP_TIME_BONUS,
    SCREEN_TITLE,
)
from systems.audio_manager import AudioManager
from systems.game_settings import GameSettings
from systems.game_stats import GameStats
from systems.save_game import load_game, save_game
from ui.hud import GameHUD
from world.camera import Camera
from world.tiled_map import TiledMap


CAMPAIGN_MAPS = (
    "camp.tmx",
    "black_town.tmx",
    "river_crossing.tmx",
    "gold_mines.tmx",
    "shepherds_field.tmx",
)


def main():
    pygame.init()
    game_settings = GameSettings()
    screen = pygame.display.set_mode(game_settings.resolution)
    pygame.display.set_caption(SCREEN_TITLE)

    clock = pygame.time.Clock()
    hud = GameHUD()
    audio = AudioManager(game_settings.volume)

    def create_enemies(world):
        return pygame.sprite.Group(
            *(
                Enemy(route, game_settings, audio)
                for route in world.patrol_routes
            )
        )

    def count_hostile_enemies(enemies):
        return sum(enemy.enemy_type != "sheep" for enemy in enemies)

    def choose_spawn(world, preferred=None):
        candidates = [preferred] if preferred is not None else []
        candidates.extend(
            (
                (world.width / 2, world.height * 0.75),
                (world.width / 2, world.height / 2),
                (world.width * 0.25, world.height * 0.5),
                (world.width * 0.75, world.height * 0.5),
                (64, 64),
            )
        )
        for x, y in candidates:
            if (
                48 <= x <= world.width - 48
                and 48 <= y <= world.height - 48
                and not world.collides(
                    pygame.Rect(round(x - 15), round(y + 11), 30, 22)
                )
            ):
                return x, y
        raise ValueError(f"No se encontró un punto de inicio libre en {world.map_filename}.")

    def load_level(index, preferred_spawn=None):
        world = TiledMap(CAMPAIGN_MAPS[index])
        if not world.exit_zones:
            raise ValueError(
                f"No hay una zona de salida definida en {world.map_filename}."
            )
        spawn = choose_spawn(world, preferred_spawn)
        enemies = create_enemies(world)
        camera = Camera(
            world.width,
            world.height,
            screen.get_width(),
            screen.get_height(),
        )
        return world, enemies, camera, spawn

    current_level_index = 0
    saved_position = load_game()
    preferred_spawn = None
    if saved_position is not None:
        preferred_spawn = (saved_position["x"], saved_position["y"])
    world, enemy_group, camera, spawn = load_level(
        current_level_index,
        preferred_spawn,
    )
    player = Player(*spawn, game_settings, audio)
    arrow_group = pygame.sprite.Group()
    stats = GameStats(
        lives=PLAYER_LIVES,
        enemies_total=count_hostile_enemies(enemy_group),
        level_enemies_total=count_hostile_enemies(enemy_group),
    )
    stage_enemy_count = count_hostile_enemies(enemy_group)
    exit_armed = False
    audio.play_level_music(stats.current_level)

    game_state = "playing"
    death_counted = False
    respawn_elapsed = 0.0
    result_sound_played = False
    selected_setting = 0
    waiting_for_key = False
    message = ""
    message_elapsed = 0.0
    running = True

    def set_message(text):
        nonlocal message, message_elapsed
        message = text
        message_elapsed = 3.0

    def register_enemy_kill(enemy):
        drop_type = "meat" if enemy.enemy_type == "sheep" else "gold"
        world.add_item_drop(drop_type, (enemy.x, enemy.y))
        enemy.begin_death()
        if enemy.enemy_type != "sheep":
            stats.score += ENEMY_SCORE
            stats.enemies_defeated += 1
            stats.level_enemies_defeated += 1

    def start_campaign():
        nonlocal current_level_index, world, enemy_group, camera, spawn
        nonlocal player, arrow_group, stats, stage_enemy_count, death_counted
        nonlocal respawn_elapsed, exit_armed
        nonlocal game_state, result_sound_played
        if player.footsteps_channel is not None:
            player._update_footsteps(False)
        current_level_index = 0
        world, enemy_group, camera, spawn = load_level(current_level_index)
        player = Player(*spawn, game_settings, audio)
        arrow_group.empty()
        stats = GameStats(
            lives=PLAYER_LIVES,
            current_level=1,
            enemies_total=count_hostile_enemies(enemy_group),
            level_enemies_total=count_hostile_enemies(enemy_group),
        )
        stage_enemy_count = count_hostile_enemies(enemy_group)
        exit_armed = False
        death_counted = False
        respawn_elapsed = 0.0
        result_sound_played = False
        audio.play_level_music(stats.current_level)
        game_state = "playing"

    def resize_display():
        nonlocal screen, camera
        screen = pygame.display.set_mode(game_settings.resolution)
        camera.resize(screen.get_width(), screen.get_height())

    def adjust_setting(option, direction):
        if option == "volume":
            game_settings.volume = max(
                0.0,
                min(1.0, round(game_settings.volume + direction * 0.1, 2)),
            )
            audio.set_volume(game_settings.volume)
        elif option == "resolution":
            game_settings.cycle_resolution(direction)
            resize_display()
        elif option == "difficulty":
            game_settings.cycle_difficulty(direction)
            for enemy in enemy_group:
                enemy.apply_difficulty()

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_game(player)
                running = False
                continue

            if event.type == pygame.KEYDOWN:
                if game_state == "settings":
                    if waiting_for_key:
                        if event.key == pygame.K_ESCAPE:
                            waiting_for_key = False
                        else:
                            option = hud.settings_rows[selected_setting][0]
                            key_name = pygame.key.name(event.key)
                            if any(
                                action != option and bound_key == key_name
                                for action, bound_key in game_settings.controls.items()
                            ):
                                set_message("Esa tecla ya está asignada.")
                            else:
                                game_settings.controls[option] = key_name
                                waiting_for_key = False
                        continue

                    if event.key == pygame.K_ESCAPE:
                        game_state = "paused"
                    elif event.key == pygame.K_UP:
                        selected_setting = (
                            selected_setting - 1
                        ) % len(hud.settings_rows)
                    elif event.key == pygame.K_DOWN:
                        selected_setting = (
                            selected_setting + 1
                        ) % len(hud.settings_rows)
                    elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                        option = hud.settings_rows[selected_setting][0]
                        adjust_setting(
                            option,
                            -1 if event.key == pygame.K_LEFT else 1,
                        )
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        option = hud.settings_rows[selected_setting][0]
                        if option in game_settings.controls:
                            waiting_for_key = True
                    continue

                if game_state == "inventory":
                    if event.key in (
                        pygame.K_ESCAPE,
                        pygame.key.key_code(game_settings.controls["inventory"]),
                    ):
                        game_state = "playing"
                    elif event.key in (pygame.K_LEFT, pygame.K_UP):
                        player.inventory.select_next(-1)
                    elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
                        player.inventory.select_next(1)
                    elif event.key == pygame.K_q:
                        set_message(player.discard_selected_item())
                    elif event.key in (
                        pygame.K_e,
                        pygame.key.key_code(game_settings.controls["interact"]),
                    ):
                        set_message(player.use_selected_item())
                    continue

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
                        start_campaign()
                    elif event.key == pygame.K_q:
                        save_game(player)
                        running = False
                elif game_state in ("game_over", "victory"):
                    if event.key == pygame.K_r:
                        start_campaign()
                elif game_state == "playing":
                    if event.key == pygame.K_p:
                        game_state = "paused"
                    elif event.key == pygame.key.key_code(
                        game_settings.controls["inventory"]
                    ):
                        game_state = "inventory"
                    elif event.key == pygame.key.key_code(
                        game_settings.controls["jump"]
                    ):
                        player.jump()
                    elif event.key == pygame.key.key_code(
                        game_settings.controls["shoot"]
                    ):
                        arrow = player.shoot_arrow()
                        if arrow is not None:
                            damage_multiplier = (
                                game_settings.player_damage_multiplier
                                * player.attack_damage_bonus
                            )
                            arrow.damage = round(arrow.damage * damage_multiplier)
                            arrow_group.add(arrow)
                    elif event.key == pygame.key.key_code(
                        game_settings.controls["interact"]
                    ):
                        response = world.interact(
                            (player.position.x, player.position.y),
                            player.inventory,
                        )
                        if response:
                            set_message(response)
                            if response == "Puerta abierta.":
                                audio.play_effect("door")

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if game_state in ("paused", "game_over", "victory"):
                    for action, button in hud.menu_buttons.items():
                        if not button.collidepoint(event.pos):
                            continue
                        if action == "resume":
                            game_state = "playing"
                        elif action == "settings":
                            game_state = "settings"
                        elif action == "restart":
                            start_campaign()
                        elif action == "exit":
                            save_game(player)
                            running = False
                        break

        if not running:
            break

        world.update(dt)
        if game_state == "playing":
            time_limit = MATCH_DURATION + stats.time_bonus
            stats.elapsed_time = min(
                time_limit,
                stats.elapsed_time + dt,
            )
            message_elapsed = max(0.0, message_elapsed - dt)
            keys = pygame.key.get_pressed()
            player.update(dt, keys, world, enemy_group)

            for item in tuple(world.items):
                if item.rect.colliderect(player.collision_rect):
                    if item.item_type == "gold":
                        world.items.remove(item)
                        stats.gold += item.amount
                        set_message(f"Recogiste {item.amount} piedra(s) de oro.")
                        audio.play_effect("pickup")
                    elif player.inventory.add(item.item_type, item.amount):
                        world.items.remove(item)
                        if item.item_type == "powerup":
                            bonus_seconds = POWERUP_TIME_BONUS * item.amount
                            stats.time_bonus += bonus_seconds
                            set_message(
                                f"Potenciador: +{bonus_seconds} s al tiempo; "
                                "tambien se guardo en el inventario."
                            )
                        else:
                            set_message(
                                f"Recogiste {item.amount} {item.item_type}."
                            )
                        audio.play_effect("pickup")
                    else:
                        set_message("Inventario lleno.")

            attack_hit = player.consume_attack_hit()
            if attack_hit is not None:
                hitbox, base_damage = attack_hit
                damage = round(
                    base_damage
                    * game_settings.player_damage_multiplier
                    * player.attack_damage_bonus
                )
                for enemy in enemy_group:
                    if enemy.collision_rect.colliderect(hitbox):
                        if enemy.take_damage(damage):
                            register_enemy_kill(enemy)

            for enemy in enemy_group:
                enemy.update(player, world, dt)

            arrow_group.update(dt)
            for arrow in arrow_group:
                if not (
                    0 <= arrow.rect.centerx < world.width
                    and 0 <= arrow.rect.centery < world.height
                ):
                    arrow.kill()
                    continue
                for enemy in pygame.sprite.spritecollide(
                    arrow,
                    enemy_group,
                    False,
                ):
                    player.sounds["arrow_hit"].play()
                    if enemy.take_damage(arrow.damage):
                        register_enemy_kill(enemy)
                    arrow.kill()
                    break

            if player.is_dead and not death_counted:
                stats.deaths += 1
                stats.lives -= 1
                death_counted = True
                respawn_elapsed = 0.0
            if player.is_dead and stats.lives > 0:
                respawn_elapsed += dt
                if respawn_elapsed >= 1.0:
                    player.position.update(spawn)
                    player.respawn()
                    death_counted = False
                    respawn_elapsed = 0.0
            elif not player.is_dead:
                death_counted = False
                respawn_elapsed = 0.0

            stage_cleared = (
                stage_enemy_count > 0
                and stats.level_enemies_defeated >= stage_enemy_count
            )
            exit_ready = stage_cleared and world.can_advance
            player_in_exit = any(
                zone.rect.colliderect(player.collision_rect)
                for zone in world.exit_zones
            )
            if not stage_cleared:
                exit_armed = False
            elif not player_in_exit:
                exit_armed = True

            time_limit = MATCH_DURATION + stats.time_bonus
            if stats.lives <= 0 or stats.elapsed_time >= time_limit:
                game_state = "game_over"
            elif (
                exit_ready
                and player_in_exit
                and exit_armed
            ):
                if current_level_index + 1 < len(CAMPAIGN_MAPS):
                    current_level_index += 1
                    world, enemy_group, camera, spawn = load_level(
                        current_level_index
                    )
                    stats.current_level = current_level_index + 1
                    stage_enemy_count = count_hostile_enemies(enemy_group)
                    exit_armed = False
                    stats.enemies_total += stage_enemy_count
                    stats.level_enemies_defeated = 0
                    stats.level_enemies_total = stage_enemy_count
                    stats.elapsed_time = 0.0
                    player.position.update(spawn)
                    player.rect.center = (round(spawn[0]), round(spawn[1]))
                    arrow_group.empty()
                    audio.play_level_music(stats.current_level)
                    set_message(f"Nivel {stats.current_level}: {world.level_name}")
                else:
                    game_state = "victory"
            elif (
                stage_cleared
                and not world.can_advance
                and message_elapsed <= 0
            ):
                set_message(
                    "Activa el puzzle y abre la puerta para avanzar."
                )
            elif exit_ready and not player_in_exit and message_elapsed <= 0:
                set_message("Nivel despejado: entra en el area SALIDA.")
            elif (
                exit_ready
                and player_in_exit
                and not exit_armed
                and message_elapsed <= 0
            ):
                set_message("Sal del area y vuelve a entrar para avanzar.")

            if game_state in ("game_over", "victory") and not result_sound_played:
                audio.play_effect(
                    "victory" if game_state == "victory" else "game_over"
                )
                result_sound_played = True

        camera.update(player)
        offset = (camera.x, camera.y)
        world.draw(screen, offset)
        exit_enabled = (
            stage_enemy_count > 0
            and stats.level_enemies_defeated >= stage_enemy_count
            and world.can_advance
        )
        world.draw_objects(screen, offset, exit_enabled)
        for enemy in enemy_group:
            enemy.draw(screen, offset)
        for arrow in arrow_group:
            arrow.draw(screen, offset)
        player.draw(screen, offset)

        time_limit = MATCH_DURATION + stats.time_bonus
        remaining_time = max(0, time_limit - stats.elapsed_time)
        exit_ready = (
            stage_enemy_count > 0
            and stats.level_enemies_defeated >= stage_enemy_count
            and world.can_advance
        )
        hud.draw(
            screen,
            remaining_time,
            stats.lives,
            stats.deaths,
            stats.score,
            stats.enemies_defeated,
            stats.enemies_total,
            stats.elapsed_time,
            player.water,
            player.energy,
            stats.current_level,
            len(CAMPAIGN_MAPS),
            world.level_name,
            player.inventory.counts["ammo"],
            stats.gold,
            stats.level_enemies_defeated,
            stats.level_enemies_total,
            health=player.health,
            max_health=player.max_health,
            has_mechanisms=bool(world.mechanisms),
            mechanisms_ready=world.can_advance,
            exit_ready=exit_ready,
        )
        if message and message_elapsed > 0:
            hud.draw_message(screen, message)

        if game_state in ("paused", "game_over", "victory"):
            hud.draw_result(
                screen,
                game_state,
                remaining_time,
                stats.lives,
                stats.score,
                stats.deaths,
                stats.enemies_defeated,
                stats.enemies_total,
                player.water,
                player.energy,
                stats.current_level,
                len(CAMPAIGN_MAPS),
                world.level_name,
                player.inventory.counts["ammo"],
                stats.gold,
                stats.level_enemies_defeated,
                stats.level_enemies_total,
            )
        elif game_state == "inventory":
            hud.draw_inventory(screen, player.inventory)
        elif game_state == "settings":
            hud.draw_settings(
                screen,
                game_settings,
                selected_setting,
                waiting_for_key,
            )
        pygame.display.flip()

    audio.stop()
    pygame.quit()


if __name__ == "__main__":
    main()
