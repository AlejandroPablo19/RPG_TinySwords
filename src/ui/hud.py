"""HUD de la partida y tablero de resumen."""

import pygame

from systems.inventory import ITEM_LABELS


PANEL_COLOR = (13, 18, 25, 115)
PANEL_BORDER = (239, 232, 210)
TEXT_COLOR = (248, 246, 238)


class GameHUD:
    def __init__(self):
        self.font = pygame.font.SysFont("monospace", 22, bold=True)
        self.small_font = pygame.font.SysFont("monospace", 19)
        self.title_font = pygame.font.SysFont("monospace", 38, bold=True)
        self.button_font = pygame.font.SysFont("monospace", 20, bold=True)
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
        bar_width = 112
        bar_height = 15
        self._draw_text(surface, label, (x, y - 2), self.small_font)
        bar_x = x + 112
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
        pygame.draw.rect(
            surface,
            PANEL_BORDER,
            (bar_x, y, bar_width, bar_height),
            width=1,
            border_radius=3,
        )

    def draw(self, surface, remaining_seconds, lives, deaths, score,
             defeated, total_enemies, blink_time, water=100.0, energy=100.0,
             current_level=1, level_count=5, level_name="", arrows=0,
             gold=0, level_defeated=0, level_total=0):
        panel_width = min(912, surface.get_width() - 48)
        panel = pygame.Surface((panel_width, 158), pygame.SRCALPHA)
        panel.fill(PANEL_COLOR)
        pygame.draw.rect(panel, PANEL_BORDER, panel.get_rect(), width=2)
        panel_x = (surface.get_width() - panel_width) // 2
        surface.blit(panel, (panel_x, 18))

        for index in range(3):
            self._draw_heart(
                surface,
                (panel_x + 25 + index * 25, 43),
                index < lives,
            )

        seconds = max(0, int(remaining_seconds + 0.999))
        clock_text = f"{seconds // 60:02d}:{seconds % 60:02d}"
        clock_color = TEXT_COLOR
        if remaining_seconds <= 30 and int(blink_time / 0.4) % 2 == 0:
            clock_color = (255, 75, 75)
        clock = self.font.render(clock_text, True, clock_color)
        surface.blit(clock, clock.get_rect(midtop=(surface.get_width() // 2, 31)))

        score_text = self.font.render(f"{score:06d}", True, TEXT_COLOR)
        surface.blit(score_text, (panel_x + panel_width - 94, 31))
        self._draw_text(
            surface,
            f"Flechas: {arrows}",
            (panel_x + 112, 34),
            self.small_font,
        )
        self._draw_text(
            surface,
            f"Oro: {gold}",
            (panel_x + 242, 34),
            self.small_font,
        )

        self._draw_text(surface, f"Muertes: {deaths}", (panel_x + 18, 69))
        level_text = f"Nivel {current_level}/{level_count}"
        if level_name:
            level_text += f": {level_name}"
        self._draw_text(
            surface,
            level_text,
            (panel_x + 18, 92),
            self.small_font,
        )
        remaining = max(0, level_total - level_defeated)
        enemy_text = (
            f"Nivel: {level_defeated}/{level_total}  "
            f"Restan: {remaining}  Campaña: {defeated}/{total_enemies}"
        )
        enemy = self.small_font.render(enemy_text, True, TEXT_COLOR)
        surface.blit(
            enemy,
            enemy.get_rect(topright=(panel_x + panel_width - 18, 69)),
        )

        pygame.draw.line(
            surface,
            PANEL_BORDER,
            (panel_x + 16, 113),
            (panel_x + panel_width - 16, 113),
            1,
        )
        self._draw_bar(surface, "agua", water, (panel_x + 18, 123), (53, 166, 225))
        self._draw_bar(surface, "energía", energy, (panel_x + 18, 143), (235, 185, 68))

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
        pygame.draw.rect(surface, (18, 23, 31), panel, border_radius=8)
        pygame.draw.rect(surface, PANEL_BORDER, panel, width=2, border_radius=8)

        titles = {
            "paused": "PAUSA",
            "game_over": "GAME OVER",
            "victory": "VICTORIA",
        }
        title = self.title_font.render(titles[state], True, TEXT_COLOR)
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
            rendered = self.small_font.render(text, True, TEXT_COLOR)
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
            buttons.append(("instructions", "Instrucciones"))
        buttons.append(("exit", "Salir del juego"))

        button_width = 300
        button_height = 42
        button_x = (surface.get_width() - button_width) // 2
        first_y = panel.bottom - 42 - (len(buttons) - 1) * 48
        for index, (action, label) in enumerate(buttons):
            rect = pygame.Rect(
                button_x,
                first_y + index * 48,
                button_width,
                button_height,
            )
            pygame.draw.rect(surface, (49, 64, 78), rect, border_radius=6)
            pygame.draw.rect(surface, PANEL_BORDER, rect, width=1, border_radius=6)
            rendered = self.button_font.render(label, True, TEXT_COLOR)
            surface.blit(rendered, rendered.get_rect(center=rect.center))
            self.menu_buttons[action] = rect

    def draw_instructions(self, surface):
        veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 190))
        surface.blit(veil, (0, 0))

        panel_width = min(800, surface.get_width() - 48)
        panel_height = min(500, surface.get_height() - 64)
        panel = pygame.Rect(
            (surface.get_width() - panel_width) // 2,
            (surface.get_height() - panel_height) // 2,
            panel_width,
            panel_height,
        )
        pygame.draw.rect(surface, (18, 23, 31), panel, border_radius=8)
        pygame.draw.rect(surface, PANEL_BORDER, panel, width=2, border_radius=8)

        title = self.title_font.render("INSTRUCCIONES", True, TEXT_COLOR)
        surface.blit(title, title.get_rect(center=(panel.centerx, panel.y + 42)))
        instructions = (
            "Movimiento: WASD o flechas",
            "Ataque: Espacio o K; disparar: F; saltar: X",
            "Defender: J; curarse con agua: H",
            "Interactuar: E; abrir inventario: I",
            "Inventario: flechas para elegir, E para usar, Q para descartar",
            "Derrota a todos los enemigos para habilitar la salida.",
            "Luego entra en el area verde SALIDA para cambiar de mapa.",
            "Resuelve los mecanismos de cada nivel cuando sea necesario.",
            "Botiquin: restaura vida y agua. Carne: recupera vida.",
        )
        for index, text in enumerate(instructions):
            rendered = self.small_font.render(text, True, TEXT_COLOR)
            surface.blit(
                rendered,
                rendered.get_rect(
                    center=(
                        panel.centerx,
                        panel.y + 110 + index * 36,
                    )
                ),
            )
        footer = self.small_font.render(
            "Esc o Enter: volver al menu de pausa",
            True,
            PANEL_BORDER,
        )
        surface.blit(
            footer,
            footer.get_rect(center=(panel.centerx, panel.bottom - 34)),
        )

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
        pygame.draw.rect(surface, (18, 23, 31), panel, border_radius=8)
        pygame.draw.rect(surface, PANEL_BORDER, panel, width=2, border_radius=8)
        title = self.title_font.render("INVENTARIO", True, TEXT_COLOR)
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

    def draw_tutorial(self, surface, message):
        panel = pygame.Rect(24, surface.get_height() - 70, surface.get_width() - 48, 48)
        pygame.draw.rect(surface, (13, 18, 25, 210), panel, border_radius=6)
        pygame.draw.rect(surface, PANEL_BORDER, panel, width=1, border_radius=6)
        rendered = self.small_font.render(message, True, TEXT_COLOR)
        surface.blit(rendered, rendered.get_rect(center=panel.center))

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
        pygame.draw.rect(surface, (18, 23, 31), panel, border_radius=8)
        pygame.draw.rect(surface, PANEL_BORDER, panel, width=2, border_radius=8)
        title = self.title_font.render("CONFIGURACIÓN", True, TEXT_COLOR)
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
