"""HUD de la partida y tablero de resumen."""

import pygame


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
             defeated, total_enemies, blink_time, water=100, energy=100):
        panel = pygame.Surface((912, 158), pygame.SRCALPHA)
        panel.fill(PANEL_COLOR)
        pygame.draw.rect(panel, PANEL_BORDER, panel.get_rect(), width=2)
        surface.blit(panel, (24, 18))

        for index in range(3):
            self._draw_heart(surface, (49 + index * 25, 43), index < lives)

        seconds = max(0, int(remaining_seconds + 0.999))
        clock_text = f"{seconds // 60:02d}:{seconds % 60:02d}"
        clock_color = TEXT_COLOR
        if remaining_seconds <= 30 and int(blink_time / 0.4) % 2 == 0:
            clock_color = (255, 75, 75)
        clock = self.font.render(clock_text, True, clock_color)
        surface.blit(clock, clock.get_rect(midtop=(480, 31)))

        score_text = self.font.render(f"{score:06d}", True, TEXT_COLOR)
        surface.blit(score_text, (822, 31))

        self._draw_text(surface, f"Muertes: {deaths}", (42, 69))
        enemy_text = f"Enemigos: {defeated}/{total_enemies}"
        enemy = self.font.render(enemy_text, True, TEXT_COLOR)
        surface.blit(enemy, enemy.get_rect(topright=(916, 69)))

        pygame.draw.line(surface, PANEL_BORDER, (40, 100), (920, 100), 1)
        self._draw_bar(surface, "agua", water, (42, 112), (53, 166, 225))
        self._draw_bar(surface, "energía", energy, (42, 137), (235, 185, 68))

    def draw_result(self, surface, state, remaining_seconds, lives, score,
                    deaths, defeated, total_enemies, water, energy):
        veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 165))
        surface.blit(veil, (0, 0))

        panel = pygame.Rect(145, 92, 670, 456)
        pygame.draw.rect(surface, (18, 23, 31), panel, border_radius=8)
        pygame.draw.rect(surface, PANEL_BORDER, panel, width=2, border_radius=8)

        titles = {
            "paused": "PAUSA",
            "game_over": "GAME OVER",
            "victory": "VICTORIA",
        }
        title = self.title_font.render(titles[state], True, TEXT_COLOR)
        surface.blit(title, title.get_rect(center=(480, 132)))

        seconds = max(0, int(remaining_seconds + 0.999))
        summary = (
            f"Puntaje: {score:06d}",
            f"Vidas restantes: {lives}",
            f"Muertes: {deaths}",
            f"Enemigos: {defeated}/{total_enemies}",
            f"Tiempo restante: {seconds // 60:02d}:{seconds % 60:02d}",
            f"Agua: {round(water)}%   Energía: {round(energy)}%",
        )
        for index, text in enumerate(summary):
            rendered = self.font.render(text, True, TEXT_COLOR)
            surface.blit(rendered, rendered.get_rect(center=(480, 174 + index * 28)))

        self.menu_buttons = {}
        buttons = [("restart", "Repetir misión")]
        if state == "paused":
            buttons.append(("resume", "Volver al juego"))
        buttons.append(("exit", "Salir del juego"))

        button_width = 300
        button_height = 42
        button_x = (surface.get_width() - button_width) // 2
        first_y = 452 - (len(buttons) - 1) * 48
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
