"""Carga el mapa de Tiled y administra sus colisiones."""

import heapq
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pygame
import pytmx


ROOT = Path(__file__).resolve().parents[2]
MAP_PATH = ROOT / "assets" / "maps" / "camp.tmx"
PATROL_LAYER_NAME = "Rutas_Patrulla"

PatrolType = Literal["segment", "waypoints", "state_machine"]
PatrolAxis = Literal["horizontal", "vertical"]


@dataclass(frozen=True)
class PatrolRoute:
    name: str
    patrol_type: PatrolType
    unit_type: Literal["red", "black"]
    points: tuple[tuple[float, float], ...]
    speed: float
    detection_radius: float
    lose_radius: float
    chase_speed: float
    axis: PatrolAxis | None = None


class TiledMap:
    def __init__(self):
        if not MAP_PATH.exists():
            raise FileNotFoundError(
                f"No se encontró el mapa: {MAP_PATH}"
            )

        self.tmx = pytmx.util_pygame.load_pygame(str(MAP_PATH))

        self.width = self.tmx.width * self.tmx.tilewidth
        self.height = self.tmx.height * self.tmx.tileheight

        # Rectángulos de colisión definidos en Tiled.
        self.collision_rects = []

        if "Colisiones" not in self.tmx.layernames:
            raise ValueError(
                "No existe una capa llamada 'Colisiones' en camp.tmx."
            )

        collision_layer = self.tmx.get_layer_by_name("Colisiones")

        for obj in collision_layer:
            if obj.width > 0 and obj.height > 0:
                rect = pygame.Rect(
                    round(obj.x),
                    round(obj.y),
                    round(obj.width),
                    round(obj.height),
                )
                self.collision_rects.append(rect)

        self.patrol_routes = self._load_patrol_routes()

    def _load_patrol_routes(self) -> list[PatrolRoute]:
        if PATROL_LAYER_NAME not in self.tmx.layernames:
            raise ValueError(
                f"No existe una capa llamada '{PATROL_LAYER_NAME}' en camp.tmx."
            )

        routes = []
        layer = self.tmx.get_layer_by_name(PATROL_LAYER_NAME)
        for obj in layer:
            name = obj.name or f"Ruta {obj.id}"
            properties = obj.properties
            patrol_type = properties.get("patrol_type")
            if patrol_type not in ("segment", "waypoints", "state_machine"):
                raise ValueError(
                    f"La ruta '{name}' debe tener patrol_type: "
                    "'segment', 'waypoints' o 'state_machine'."
                )

            points = tuple(
                (float(point.x), float(point.y))
                for point in getattr(obj, "points", ())
            )
            minimum_points = 2 if patrol_type == "segment" else 3
            if patrol_type == "segment" and len(points) != 2:
                raise ValueError(
                    f"La ruta '{name}' de tipo segment debe tener exactamente "
                    "dos puntos."
                )
            if len(points) < minimum_points:
                raise ValueError(
                    f"La ruta '{name}' necesita al menos {minimum_points} puntos."
                )

            unit_type = properties.get("unit_type")
            if unit_type not in ("red", "black"):
                raise ValueError(
                    f"La ruta '{name}' debe tener unit_type: 'red' o 'black'."
                )

            speed = self._positive_property(properties, "speed", name)
            axis = None
            if patrol_type == "segment":
                axis_value = properties.get("axis")
                if axis_value not in ("horizontal", "vertical"):
                    raise ValueError(
                        f"La ruta '{name}' debe tener axis: "
                        "'horizontal' o 'vertical'."
                    )
                axis = axis_value
                first, last = points
                axis_delta = (
                    last[0] - first[0]
                    if axis == "horizontal"
                    else last[1] - first[1]
                )
                other_delta = (
                    last[1] - first[1]
                    if axis == "horizontal"
                    else last[0] - first[0]
                )
                if axis_delta == 0 or other_delta != 0:
                    raise ValueError(
                        f"La ruta '{name}' debe dibujarse sobre el eje "
                        f"{axis} indicado."
                    )

            detection_radius = self._positive_property(
                properties, "detection_radius", name
            )
            lose_radius = self._positive_property(
                properties, "lose_radius", name
            )
            chase_speed = self._positive_property(
                properties, "chase_speed", name
            )
            if lose_radius <= detection_radius:
                raise ValueError(
                    f"La ruta '{name}' requiere lose_radius mayor que "
                    "detection_radius."
                )
            if chase_speed <= speed:
                raise ValueError(
                    f"La ruta '{name}' requiere chase_speed mayor que speed."
                )

            routes.append(
                PatrolRoute(
                    name=name,
                    patrol_type=patrol_type,
                    unit_type=unit_type,
                    points=points,
                    speed=speed,
                    axis=axis,
                    detection_radius=detection_radius,
                    lose_radius=lose_radius,
                    chase_speed=chase_speed,
                )
            )

        if not routes:
            raise ValueError(
                f"La capa '{PATROL_LAYER_NAME}' debe contener al menos una ruta."
            )
        return routes

    @staticmethod
    def _positive_property(properties, key: str, route_name: str) -> float:
        try:
            value = float(properties[key])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(
                f"La ruta '{route_name}' necesita la propiedad numérica "
                f"'{key}'."
            ) from error
        if value <= 0:
            raise ValueError(
                f"La propiedad '{key}' de la ruta '{route_name}' debe ser mayor "
                "que cero."
            )
        return value

    def find_path(
        self,
        start: tuple[float, float],
        target: tuple[float, float],
    ) -> list[tuple[float, float]]:
        spacing = 16
        margin = 48
        columns = (self.width - margin * 2) // spacing + 1
        rows = (self.height - margin * 2) // spacing + 1

        def world_position(node: tuple[int, int]) -> tuple[float, float]:
            return margin + node[0] * spacing, margin + node[1] * spacing

        def is_walkable(node: tuple[int, int]) -> bool:
            if not (0 <= node[0] < columns and 0 <= node[1] < rows):
                return False
            x, y = world_position(node)
            rect = pygame.Rect(
                round(x - 15),
                round(y + 11),
                30,
                22,
            )
            return not self.collides(rect)

        def nearest_walkable(
            position: tuple[float, float],
        ) -> tuple[int, int] | None:
            center = (
                round((position[0] - margin) / spacing),
                round((position[1] - margin) / spacing),
            )
            candidates = []
            for x in range(max(0, center[0] - 5), min(columns, center[0] + 6)):
                for y in range(max(0, center[1] - 5), min(rows, center[1] + 6)):
                    node = (x, y)
                    if is_walkable(node):
                        node_x, node_y = world_position(node)
                        distance = (node_x - position[0]) ** 2 + (
                            node_y - position[1]
                        ) ** 2
                        candidates.append((distance, node))
            return min(candidates)[1] if candidates else None

        start_node = nearest_walkable(start)
        target_node = nearest_walkable(target)
        if start_node is None or target_node is None:
            return []
        if start_node == target_node:
            return [world_position(target_node)]

        def heuristic(node: tuple[int, int]) -> float:
            dx = abs(node[0] - target_node[0])
            dy = abs(node[1] - target_node[1])
            return max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)

        frontier = [(heuristic(start_node), 0.0, start_node)]
        came_from: dict[tuple[int, int], tuple[int, int]] = {}
        costs = {start_node: 0.0}
        directions = (
            (-1, -1), (-1, 0), (-1, 1),
            (0, -1), (0, 1),
            (1, -1), (1, 0), (1, 1),
        )

        while frontier:
            _, cost, current = heapq.heappop(frontier)
            if current == target_node:
                path = []
                while current != start_node:
                    path.append(world_position(current))
                    current = came_from[current]
                path.reverse()
                return path
            if cost > costs[current]:
                continue

            for dx, dy in directions:
                neighbor = (current[0] + dx, current[1] + dy)
                if not is_walkable(neighbor):
                    continue
                if dx and dy and (
                    not is_walkable((current[0] + dx, current[1]))
                    or not is_walkable((current[0], current[1] + dy))
                ):
                    continue
                next_cost = cost + (math.sqrt(2) if dx and dy else 1)
                if next_cost >= costs.get(neighbor, float("inf")):
                    continue
                costs[neighbor] = next_cost
                came_from[neighbor] = current
                heapq.heappush(
                    frontier,
                    (next_cost + heuristic(neighbor), next_cost, neighbor),
                )
        return []

    def draw(self, surface):
        """Dibuja las capas de tiles del mapa."""
        
        for layer in self.tmx.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                for x, y, image in layer.tiles():
                    if image is not None:
                        surface.blit(
                            image,
                            (
                                x * self.tmx.tilewidth,
                                y * self.tmx.tileheight,
                            ),
                            
                        )

    

    def collides(self, rect):
        """Devuelve True si el rectángulo toca algún obstáculo."""
        return any(
            rect.colliderect(obstacle)
            for obstacle in self.collision_rects
        )