"""HUD de la partida y tablero de resumen."""

from pathlib import Path

import pygame

from systems.inventory import ITEM_LABELS


ROOT = Path(__file__).resolve().parents[2]
UI_ELEMENTS = ROOT / "assets" / "images" / "UI Elements"
PANEL_BORDER = (239, 232, 210)
TEXT_COLOR = (248, 246, 238)
PAPER_TEXT_COLOR = (75, 53, 34)


class GameHUD:
    def __init__(self):
        self.font = pygame.font.SysFont("monospace", 22, bold=True)
        self.small_font = pygame.font.SysFont("monospace", 19)
        self.title_font = pygame.font.SysFont("monospace", 38, bold=True)
        self.button_font = pygame.font.SysFont("monospace", 20, bold=True)
        self.banner = pygame.image.load(
            str(UI_ELEMENTS / "Banners" / "Banner.png")
        ).convert_alpha()
        self.regular_paper = pygame.image.load(
            str(UI_ELEMENTS / "Papers" / "RegularPaper.png")
        ).convert_alpha()
        self.special_paper = pygame.image.load(
            str(UI_ELEMENTS / "Papers" / "SpecialPaper.png")
        ).convert_alpha()
        self.blue_button = pygame.image.load(
            str(UI_ELEMENTS / "Buttons" / "BigBlueButton_Regular.png")
        ).convert_alpha()
        self.red_button = pygame.image.load(
            str(UI_ELEMENTS / "Buttons" / "BigRedButton_Regular.png")
        ).convert_alpha()
        self.small_bar_image = pygame.image.load(
            str(UI_ELEMENTS / "Bars" / "SmallBar_Base.png")
        ).convert_alpha()
        self.small_bar = pygame.transform.scale(self.small_bar_image, (145, 18))
        self.menu_buttons = {}
        self.settings_rows = (
            ("volume", "Volumen"),
            ("resolution", "Resolución"),
            ("difficulty", "Dificultad"),
            ("up", "Mover arriba"),
            ("down", "Mover abajo"),
            ("left", "Mover izquierda"),
            ("right", "Mover derecha"),
            ("attack", "Atacar"),
            ("shoot", "Disparar"),
            ("interact", "Interactuar"),
            ("inventory", "Inventario"),
            ("jump", "Saltar"),
        )

    @staticmethod
    def _draw_nine_slice(
        surface,
        image,
        rect,
        border=48,
        fill_color=(239, 225, 192),
        alpha=255,
    ):
        target_surface = surface
        target_rect = rect
        if alpha < 255:
            target_surface = pygame.Surface(rect.size, pygame.SRCALPHA)
            target_rect = target_surface.get_rect()

        source_width, source_height = image.get_size()
        cell_width = source_width // 5
        cell_height = source_height // 5
        target_border = min(
            border,
            cell_width,
            cell_height,
            rect.width // 2,
            rect.height // 2,
        )
        target_surface.fill(fill_color, target_rect)
        source_origins_x = (0, 2 * cell_width, source_width - cell_width)
        source_origins_y = (0, 2 * cell_height, source_height - cell_height)
        target_x = (
            target_rect.left,
            target_rect.left + target_border,
            target_rect.right - target_border,
            target_rect.right,
        )
        target_y = (
            target_rect.top,
            target_rect.top + target_border,
            target_rect.bottom - target_border,
            target_rect.bottom,
        )

        for row in range(3):
            for column in range(3):
                if row == 1 and column == 1:
                    continue
                source_rect = pygame.Rect(
                    source_origins_x[column],
                    source_origins_y[row],
                    cell_width,
                    cell_height,
                )
                patch = pygame.transform.scale(
                    image.subsurface(source_rect),
                    (
                        target_x[column + 1] - target_x[column],
                        target_y[row + 1] - target_y[row],
                    ),
                )
                target_surface.blit(patch, (target_x[column], target_y[row]))

        if alpha < 255:
            target_surface.set_alpha(alpha)
            surface.blit(target_surface, rect.topleft)

    def _draw_banner_panel(self, surface, rect):
        cell_size = 64
        border = min(76, rect.width // 4, rect.height // 4)
        source_origins = (cell_size, cell_size * 3, cell_size * 5)
        target_x = (
            rect.left,
            rect.left + border,
            rect.right - border,
            rect.right,
        )
        target_y = (
            rect.top,
            rect.top + border,
            rect.bottom - border,
            rect.bottom,
        )

        for row in range(3):
            for column in range(3):
                source_rect = pygame.Rect(
                    source_origins[column],
                    source_origins[row],
                    cell_size,
                    cell_size,
                )
                patch = pygame.transform.scale(
                    self.banner.subsurface(source_rect),
                    (
                        target_x[column + 1] - target_x[column],
                        target_y[row + 1] - target_y[row],
                    ),
                )
                surface.blit(patch, (target_x[column], target_y[row]))

            for source_x, target_left in (
                (0, rect.left),
                (self.banner.get_width() - cell_size, rect.right - border),
            ):
                side = pygame.transform.scale(
                    self.banner.subsurface(
                        (
                            source_x,
                            source_origins[row],
                            cell_size,
                            cell_size,
                        )
                    ),
                    (border, target_y[row + 1] - target_y[row]),
                )
                surface.blit(side, (target_left, target_y[row]))

        footer = pygame.transform.scale(
            self.banner.subsurface(
                (
                    0,
                    self.banner.get_height() - cell_size,
                    self.banner.get_width(),
                    cell_size,
                )
            ),
            (rect.width, border),
        )
        surface.blit(footer, (rect.left, rect.bottom - border))

    def _draw_text(self, surface, text, position, font=None, color=TEXT_COLOR):
        rendered = (font or self.font).render(text, True, color)
        surface.blit(rendered, position)
        return rendered.get_rect(topleft=position)

    @staticmethod
    def _draw_heart(surface, center, filled):
        x, y = center
        color = (235, 73, 84) if filled else (192, 196, 203)
        width = 0 if filled else 2
        pygame.draw.circle(surface, color, (x - 4, y - 2), 5, width)
        pygame.draw.circle(surface, color, (x + 4, y - 2), 5, width)
        pygame.draw.polygon(
            surface,
            color,
            ((x - 9, y), (x + 9, y), (x, y + 10)),
            width,
        )

    def _draw_bar(self, surface, label, value, position, color):
        x, y = position
        bar_width = 145
        bar_height = 18
        self._draw_text(
            surface,
            label,
            (x, y - 2),
            self.small_font,
            PAPER_TEXT_COLOR,
        )
        bar_x = x + 95
        pygame.draw.rect(
            surface,
            (34, 39, 47),
            (bar_x, y, bar_width, bar_height),
            border_radius=3,
        )
        fill_width = round((bar_width - 4) * max(0, min(100, value)) / 100)
        if fill_width:
            pygame.draw.rect(
                surface,
                color,
                (bar_x + 2, y + 2, fill_width, bar_height - 4),
                border_radius=2,
            )
        surface.blit(self.small_bar, (bar_x, y))
        self._draw_text(
            surface,
            f"{round(value)}%",
            (bar_x + bar_width + 6, y - 2),
            self.small_font,
            PAPER_TEXT_COLOR,
        )

    def draw(self, surface, remaining_seconds, lives, deaths, score,
             defeated, total_enemies, blink_time, water=100.0, energy=100.0,
             current_level=1, level_count=5, level_name="", arrows=0,
             gold=0, level_defeated=0, level_total=0, health=100,
             max_health=100, has_mechanisms=False, mechanisms_ready=True,
             exit_ready=False):
        player_panel = pygame.Rect(18, 18, 320, 220)
        self._draw_nine_slice(
            surface,
            self.regular_paper,
            player_panel,
            border=42,
            alpha=175,
        )
        self._draw_text(
            surface,
            "JUGADOR",
            (player_panel.x + 14, player_panel.y + 10),
            self.font,
            PAPER_TEXT_COLOR,
        )
        for index in range(3):
            self._draw_heart(
                surface,
                (
                    player_panel.right - 82 + index * 24,
                    player_panel.y + 23,
                ),
                index < lives,
            )

        self._draw_bar(
            surface,
            "Vida",
            health * 100 / max_health if max_health else 0,
            (player_panel.x + 12, player_panel.y + 43),
            (205, 62, 66),
        )
        self._draw_bar(
            surface,
            "Agua",
            water,
            (player_panel.x + 12, player_panel.y + 69),
            (53, 166, 225),
        )
        self._draw_bar(
            surface,
            "Energía",
            energy,
            (player_panel.x + 12, player_panel.y + 95),
            (235, 185, 68),
        )

        seconds = max(0, int(remaining_seconds + 0.999))
        clock_text = f"{seconds // 60:02d}:{seconds % 60:02d}"
        clock_color = PAPER_TEXT_COLOR
        if remaining_seconds <= 30 and int(blink_time / 0.4) % 2 == 0:
            clock_color = (174, 45, 37)
        self._draw_text(
            surface,
            f"Tiempo: {clock_text}",
            (player_panel.x + 14, player_panel.y + 126),
            self.small_font,
            clock_color,
        )
        self._draw_text(
            surface,
            f"Flechas: {arrows}   Oro: {gold}",
            (player_panel.x + 14, player_panel.y + 153),
            self.small_font,
            PAPER_TEXT_COLOR,
        )
        self._draw_text(
            surface,
            f"Puntos {score:06d}   Muertes {deaths}",
            (player_panel.x + 14, player_panel.y + 180),
            self.small_font,
            PAPER_TEXT_COLOR,
        )

        objective_panel_width = min(380, surface.get_width() - 40)
        objective_panel = pygame.Rect(
            surface.get_width() - objective_panel_width - 18,
            18,
            objective_panel_width,
            164,
        )
        self._draw_nine_slice(
            surface,
            self.regular_paper,
            objective_panel,
            border=42,
            alpha=175,
        )
        self._draw_text(
            surface,
            f"OBJETIVOS  {current_level}/{level_count}",
            (objective_panel.x + 14, objective_panel.y + 10),
            self.font,
            PAPER_TEXT_COLOR,
        )
        self._draw_text(
            surface,
            level_name,
            (objective_panel.x + 14, objective_panel.y + 40),
            self.small_font,
            PAPER_TEXT_COLOR,
        )

        enemies_remaining = max(0, level_total - level_defeated)
        enemy_objective = (
            f"Derrota hostiles: {enemies_remaining} restantes"
            if enemies_remaining
            else "Enemigos hostiles: completado"
        )
        objective_y = objective_panel.y + 68
        self._draw_text(
            surface,
            enemy_objective,
            (objective_panel.x + 14, objective_y),
            self.small_font,
            (75, 53, 34) if enemies_remaining else (45, 120, 67),
        )
        if has_mechanisms:
            mechanism_objective = (
                "Mecanismos: completados"
                if mechanisms_ready
                else "Completa los mecanismos"
            )
        else:
            mechanism_objective = "Mecanismos: no requeridos"
        self._draw_text(
            surface,
            mechanism_objective,
            (objective_panel.x + 14, objective_y + 26),
            self.small_font,
            (45, 120, 67) if mechanisms_ready else PAPER_TEXT_COLOR,
        )
        self._draw_text(
            surface,
            "Salida: disponible" if exit_ready else "Salida: bloqueada",
            (objective_panel.x + 14, objective_y + 52),
            self.small_font,
            (45, 120, 67) if exit_ready else PAPER_TEXT_COLOR,
        )

    def draw_result(self, surface, state, remaining_seconds, lives, score,
                    deaths, defeated, total_enemies, water, energy,
                    current_level=1, level_count=5, level_name="",
                    arrows=0, gold=0, level_defeated=0, level_total=0):
        veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 165))
        surface.blit(veil, (0, 0))

        panel_width = min(670, surface.get_width() - 48)
        panel = pygame.Rect(
            (surface.get_width() - panel_width) // 2,
            50,
            panel_width,
            min(540, surface.get_height() - 80),
        )
        if state == "paused":
            self._draw_banner_panel(surface, panel)
        else:
            self._draw_nine_slice(
                surface,
                self.special_paper,
                panel,
                border=48,
            )

        titles = {
            "paused": "PAUSA",
            "game_over": "GAME OVER",
            "victory": "VICTORIA",
        }
        title = self.title_font.render(
            titles[state],
            True,
            PAPER_TEXT_COLOR,
        )
        surface.blit(
            title,
            title.get_rect(center=(panel.centerx, panel.y + 40)),
        )

        seconds = max(0, int(remaining_seconds + 0.999))
        summary = (
            f"Puntaje: {score:06d}",
            f"Vidas: {lives}   Muertes: {deaths}",
            (
                f"Nivel: {level_defeated}/{level_total}   "
                f"Restan: {max(0, level_total - level_defeated)}"
            ),
            f"Campaña: {defeated}/{total_enemies} enemigos derrotados",
            f"Flechas: {arrows}   Oro: {gold}",
            f"Mapa: {current_level}/{level_count} {level_name}",
            f"Tiempo: {seconds // 60:02d}:{seconds % 60:02d}",
            f"Agua: {round(water)}%   Energia: {round(energy)}%",
        )
        for index, text in enumerate(summary):
            rendered = self.small_font.render(
                text,
                True,
                PAPER_TEXT_COLOR,
            )
            surface.blit(
                rendered,
                rendered.get_rect(
                    center=(
                        panel.centerx,
                        panel.y + 86 + index * 24,
                    )
                ),
            )

        self.menu_buttons = {}
        buttons = [("restart", "Repetir misión")]
        if state == "paused":
            buttons.append(("resume", "Volver al juego"))
            buttons.append(("settings", "Configuración"))
        buttons.append(("exit", "Salir del juego"))

        button_width = 300
        button_height = 40
        button_x = (surface.get_width() - button_width) // 2
        summary_bottom = (
            panel.y
            + 86
            + (len(summary) - 1) * 24
            + self.small_font.get_linesize() // 2
        )
        first_y = summary_bottom + 24
        for index, (action, label) in enumerate(buttons):
            rect = pygame.Rect(
                button_x,
                first_y + index * 46,
                button_width,
                button_height,
            )
            button_image = (
                self.red_button if action == "exit" else self.blue_button
            )
            self._draw_nine_slice(
                surface,
                button_image,
                rect,
                border=48,
                fill_color=(
                    (190, 68, 61)
                    if action == "exit"
                    else (58, 143, 157)
                ),
            )
            rendered = self.button_font.render(label, True, TEXT_COLOR)
            surface.blit(rendered, rendered.get_rect(center=rect.center))
            self.menu_buttons[action] = rect

    def draw_inventory(self, surface, inventory):
        veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 145))
        surface.blit(veil, (0, 0))
        panel = pygame.Rect(
            surface.get_width() // 2 - 300,
            surface.get_height() // 2 - 220,
            600,
            440,
        )
        self._draw_nine_slice(
            surface,
            self.regular_paper,
            panel,
            border=48,
        )
        title = self.title_font.render(
            "INVENTARIO",
            True,
            PAPER_TEXT_COLOR,
        )
        surface.blit(title, title.get_rect(center=(panel.centerx, panel.y + 42)))
        items = inventory.available_items
        if not items:
            self._draw_text(
                surface,
                "Vacío",
                (panel.x + 36, panel.y + 110),
                self.font,
            )
        for index, item_type in enumerate(items):
            selected = index == inventory.selected_index
            row = pygame.Rect(panel.x + 28, panel.y + 86 + index * 48, 544, 40)
            pygame.draw.rect(
                surface,
                (72, 91, 108) if selected else (32, 42, 54),
                row,
                border_radius=4,
            )
            label = ITEM_LABELS[item_type]
            self._draw_text(
                surface,
                f"{label}  x{inventory.counts[item_type]}",
                (row.x + 14, row.y + 8),
            )
        self._draw_text(
            surface,
            "Flechas: seleccionar   E: usar   Q: descartar   I/Esc: cerrar",
            (panel.x + 28, panel.bottom - 42),
            self.small_font,
        )

    def draw_message(self, surface, message):
        rendered = self.small_font.render(message, True, TEXT_COLOR)
        panel = rendered.get_rect(midbottom=(surface.get_width() // 2, surface.get_height() - 82))
        panel.inflate_ip(28, 16)
        pygame.draw.rect(surface, (13, 18, 25, 220), panel, border_radius=5)
        pygame.draw.rect(surface, PANEL_BORDER, panel, width=1, border_radius=5)
        surface.blit(rendered, rendered.get_rect(center=panel.center))

    def draw_settings(self, surface, settings, selected_index, waiting_for_key):
        veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 180))
        surface.blit(veil, (0, 0))
        panel_width = min(700, surface.get_width() - 48)
        panel = pygame.Rect(
            (surface.get_width() - panel_width) // 2,
            32,
            panel_width,
            surface.get_height() - 64,
        )
        self._draw_nine_slice(
            surface,
            self.regular_paper,
            panel,
            border=48,
        )
        title = self.title_font.render(
            "CONFIGURACIÓN",
            True,
            PAPER_TEXT_COLOR,
        )
        surface.blit(title, title.get_rect(center=(panel.centerx, panel.y + 35)))

        for index, (option, label) in enumerate(self.settings_rows):
            row = pygame.Rect(panel.x + 22, panel.y + 66 + index * 37, panel.width - 44, 34)
            selected = index == selected_index
            pygame.draw.rect(
                surface,
                (72, 91, 108) if selected else (32, 42, 54),
                row,
                border_radius=4,
            )
            if option == "volume":
                value = f"{round(settings.volume * 100)}%"
            elif option == "resolution":
                value = f"{settings.resolution[0]} x {settings.resolution[1]}"
            elif option == "difficulty":
                value = settings.difficulty
            else:
                value = (
                    "Presiona una tecla"
                    if waiting_for_key and selected
                    else settings.controls[option].upper()
                )
            self._draw_text(surface, label, (row.x + 12, row.y + 6), self.small_font)
            rendered = self.small_font.render(value, True, TEXT_COLOR)
            surface.blit(rendered, rendered.get_rect(midright=(row.right - 12, row.centery)))
        self._draw_text(
            surface,
            "Arriba/abajo: opción   Izq/der: cambiar   Enter: reasignar   Esc: volver",
            (panel.x + 22, panel.bottom - 34),
            self.small_font,
        )
