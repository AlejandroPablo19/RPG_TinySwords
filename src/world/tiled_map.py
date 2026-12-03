"""Carga el mapa de Tiled y administra sus colisiones."""

import heapq
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pygame
import pytmx


ROOT = Path(__file__).resolve().parents[2]
MAPS_DIR = ROOT / "assets" / "maps"
DEFAULT_MAP_FILENAME = "camp.tmx"
PATROL_LAYER_NAME = "Rutas_Patrulla"

PatrolType = Literal["segment", "waypoints", "state_machine"]
PatrolAxis = Literal["horizontal", "vertical"]
EnemyType = Literal["warrior", "archer", "lancer", "monk", "pawn", "sheep"]
ItemType = Literal["medkit", "ammo", "key", "powerup", "meat", "gold"]


@dataclass(frozen=True)
class PatrolRoute:
    name: str
    patrol_type: PatrolType
    unit_type: Literal["red", "black", "neutral"]
    enemy_type: EnemyType
    points: tuple[tuple[float, float], ...]
    speed: float
    detection_radius: float
    lose_radius: float
    chase_speed: float
    axis: PatrolAxis | None = None


@dataclass(frozen=True)
class MapItem:
    item_type: ItemType
    amount: int
    rect: pygame.Rect


@dataclass
class Mechanism:
    name: str
    mechanism_type: Literal["switch", "door"]
    rect: pygame.Rect
    puzzle_index: int | None = None
    requires_key: bool = False
    active: bool = False


@dataclass(frozen=True)
class ExitZone:
    name: str
    rect: pygame.Rect


class TiledMap:
    def __init__(self, map_filename: str = DEFAULT_MAP_FILENAME):
        self.map_filename = map_filename
        map_path = MAPS_DIR / map_filename
        if not map_path.exists():
            raise FileNotFoundError(
                f"No se encontró el mapa: {map_path}"
            )

        self.tmx = pytmx.util_pygame.load_pygame(str(map_path))

        self.width = self.tmx.width * self.tmx.tilewidth
        self.height = self.tmx.height * self.tmx.tileheight

        # Rectángulos de colisión definidos en Tiled.
        self.collision_rects = []

        if "Colisiones" not in self.tmx.layernames:
            raise ValueError(
                f"No existe una capa llamada 'Colisiones' en {map_filename}."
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
        self.level_name = self.tmx.properties.get(
            "level_name", Path(map_filename).stem.replace("_", " ").title()
        )
        self.tutorial = self.tmx.properties.get("tutorial", "")
        self.items = self._load_items()
        self.item_images = self._load_item_images()
        self.mechanisms = self._load_mechanisms()
        self.exit_zones = self._load_exit_zones()
        self.object_font = pygame.font.SysFont("monospace", 18, bold=True)
        self.animation_elapsed = 0.0
        sequence = self.tmx.properties.get("puzzle_sequence", "")
        self.puzzle_sequence = tuple(
            int(index.strip())
            for index in sequence.split(",")
            if index.strip()
        )
        self.puzzle_progress: list[int] = []
        self.puzzle_solved = not self.puzzle_sequence
        self.door_open = not any(
            mechanism.mechanism_type == "door"
            for mechanism in self.mechanisms
        )

    @property
    def can_advance(self) -> bool:
        return self.puzzle_solved and self.door_open

    def _load_items(self) -> list[MapItem]:
        if "Objetos" not in self.tmx.layernames:
            return []

        items = []
        for obj in self.tmx.get_layer_by_name("Objetos"):
            properties = obj.properties
            item_type = properties.get("item_type")
            if item_type not in (
                "medkit",
                "ammo",
                "key",
                "powerup",
                "meat",
                "gold",
            ):
                raise ValueError(
                    f"El objeto '{obj.name or obj.id}' tiene item_type inválido."
                )
            try:
                amount = int(properties.get("amount", 1))
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"El objeto '{obj.name or obj.id}' necesita amount entero."
                ) from error
            if amount <= 0 or obj.width <= 0 or obj.height <= 0:
                raise ValueError(
                    f"El objeto '{obj.name or obj.id}' necesita tamaño y amount "
                    "mayores que cero."
                )
            items.append(
                MapItem(
                    item_type=item_type,
                    amount=amount,
                    rect=pygame.Rect(
                        round(obj.x),
                        round(obj.y),
                        round(obj.width),
                        round(obj.height),
                    ),
                )
            )
        return items

    @staticmethod
    def _load_item_images():
        resource_root = ROOT / "assets" / "maps" / "resource"
        meat_path = resource_root / "Meat" / "Meat Resource" / "Meat Resource.png"
        gold_root = resource_root / "Gold" / "Gold Stones"
        meat = pygame.image.load(str(meat_path)).convert_alpha()
        gold = [
            pygame.image.load(str(gold_root / f"Gold Stone {index}.png"))
            .convert_alpha()
            for index in range(1, 7)
        ]
        return {
            "meat": pygame.transform.scale(meat, (28, 28)),
            "gold": [
                pygame.transform.scale(image, (28, 28))
                for image in gold
            ],
        }

    def add_item_drop(
        self,
        item_type: ItemType,
        position: tuple[float, float],
        amount: int = 1,
    ) -> None:
        if item_type not in (
            "medkit",
            "ammo",
            "key",
            "powerup",
            "meat",
            "gold",
        ):
            raise ValueError(f"Tipo de objeto desconocido: {item_type}")
        if amount <= 0:
            raise ValueError("La cantidad del objeto debe ser mayor que cero.")
        self.items.append(
            MapItem(
                item_type,
                amount,
                pygame.Rect(
                    round(position[0] - 14),
                    round(position[1] - 14),
                    28,
                    28,
                ),
            )
        )

    def _load_mechanisms(self) -> list[Mechanism]:
        if "Mecanismos" not in self.tmx.layernames:
            return []

        mechanisms = []
        for obj in self.tmx.get_layer_by_name("Mecanismos"):
            properties = obj.properties
            mechanism_type = properties.get("mechanism")
            if mechanism_type not in ("switch", "door"):
                raise ValueError(
                    f"El mecanismo '{obj.name or obj.id}' tiene tipo inválido."
                )
            puzzle_index = properties.get("puzzle_index")
            if mechanism_type == "switch":
                try:
                    puzzle_index = int(puzzle_index)
                except (TypeError, ValueError) as error:
                    raise ValueError(
                        f"La palanca '{obj.name or obj.id}' necesita "
                        "'puzzle_index' entero."
                    ) from error
            mechanisms.append(
                Mechanism(
                    name=obj.name or f"Mecanismo {obj.id}",
                    mechanism_type=mechanism_type,
                    puzzle_index=puzzle_index,
                    requires_key=(
                        str(properties.get("requires_key", "false")).lower()
                        == "true"
                    ),
                    rect=pygame.Rect(
                        round(obj.x),
                        round(obj.y),
                        round(obj.width),
                        round(obj.height),
                    ),
                )
            )
        return mechanisms

    def _load_exit_zones(self) -> list[ExitZone]:
        if "Salidas" not in self.tmx.layernames:
            return []

        zones = []
        for obj in self.tmx.get_layer_by_name("Salidas"):
            if obj.width <= 0 or obj.height <= 0:
                raise ValueError(
                    f"La salida '{obj.name or obj.id}' necesita ancho y alto."
                )
            zones.append(
                ExitZone(
                    obj.name or "Salida",
                    pygame.Rect(
                        round(obj.x),
                        round(obj.y),
                        round(obj.width),
                        round(obj.height),
                    ),
                )
            )
        return zones

    def _load_patrol_routes(self) -> list[PatrolRoute]:
        if PATROL_LAYER_NAME not in self.tmx.layernames:
            raise ValueError(
                f"No existe una capa llamada '{PATROL_LAYER_NAME}' "
                f"en {self.map_filename}."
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
            if unit_type not in ("red", "black", "neutral"):
                raise ValueError(
                    f"La ruta '{name}' debe tener unit_type: "
                    "'red', 'black' o 'neutral'."
                )
            enemy_type = properties.get("enemy_type", "warrior")
            if enemy_type not in (
                "warrior",
                "archer",
                "lancer",
                "monk",
                "pawn",
                "sheep",
            ):
                raise ValueError(
                    f"La ruta '{name}' debe tener un enemy_type válido."
                )
            if (enemy_type == "sheep") != (unit_type == "neutral"):
                raise ValueError(
                    f"La ruta '{name}' debe usar unit_type 'neutral' "
                    "solo para ovejas."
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
                    enemy_type=enemy_type,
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

    def update(self, dt: float) -> None:
        self.animation_elapsed += dt

    def _tile_image(self, gid: int):
        properties = self.tmx.get_tile_properties_by_gid(gid) or {}
        frames = properties.get("frames", [])
        if not frames:
            return self.tmx.get_tile_image_by_gid(gid)

        duration = sum(frame.duration for frame in frames)
        frame_time = int(self.animation_elapsed * 1000) % duration
        for frame in frames:
            if frame_time < frame.duration:
                return self.tmx.get_tile_image_by_gid(frame.gid)
            frame_time -= frame.duration
        return self.tmx.get_tile_image_by_gid(frames[-1].gid)

    def draw(self, surface, offset: tuple[int, int] = (0, 0)):
        """Dibuja las capas de tiles del mapa."""
        for layer in self.tmx.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                for x, y, gid in layer.iter_data():
                    if gid:
                        image = self._tile_image(gid)
                        surface.blit(
                            image,
                            (
                                x * self.tmx.tilewidth - offset[0],
                                y * self.tmx.tileheight - offset[1],
                            ),
                        )
            elif (
                isinstance(layer, pytmx.TiledObjectGroup)
                and layer.name == "Decoraciones"
            ):
                for obj in layer:
                    if not obj.gid or not obj.visible or obj.image is None:
                        continue
                    image = obj.image
                    width = round(obj.width) or image.get_width()
                    height = round(obj.height) or image.get_height()
                    if image.get_size() != (width, height):
                        image = pygame.transform.scale(image, (width, height))
                    rect = image.get_rect(
                        bottomleft=(
                            round(obj.x - offset[0]),
                            round(obj.y - offset[1]),
                        )
                    )
                    surface.blit(image, rect)

    def draw_objects(
        self,
        surface,
        offset: tuple[int, int] = (0, 0),
        exit_enabled: bool = False,
    ):
        for zone in self.exit_zones:
            rect = zone.rect.move(-offset[0], -offset[1])
            color = (90, 225, 125) if exit_enabled else (235, 190, 75)
            overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
            overlay.fill((*color, 45))
            surface.blit(overlay, rect.topleft)
            pygame.draw.rect(surface, color, rect, width=3, border_radius=5)
            label = self.object_font.render("SALIDA", True, color)
            surface.blit(label, label.get_rect(center=rect.center))

        item_colors = {
            "medkit": (220, 65, 75),
            "ammo": (235, 190, 60),
            "key": (240, 220, 110),
            "powerup": (95, 190, 245),
        }
        item_symbols = {"medkit": "+", "ammo": "A", "key": "K", "powerup": "P"}
        for item in self.items:
            rect = item.rect.move(-offset[0], -offset[1])
            if item.item_type == "meat":
                surface.blit(self.item_images["meat"], rect)
                continue
            if item.item_type == "gold":
                image_index = (item.rect.x // 32 + item.rect.y // 32) % 6
                surface.blit(self.item_images["gold"][image_index], rect)
                continue
            pygame.draw.ellipse(surface, item_colors[item.item_type], rect)
            label = self.object_font.render(
                item_symbols[item.item_type],
                True,
                (20, 24, 28),
            )
            surface.blit(label, label.get_rect(center=rect.center))

        for mechanism in self.mechanisms:
            if mechanism.mechanism_type == "door" and self.door_open:
                continue
            rect = mechanism.rect.move(-offset[0], -offset[1])
            color = (
                (75, 210, 115)
                if mechanism.active
                else (205, 145, 55)
                if mechanism.mechanism_type == "switch"
                else (105, 65, 45)
            )
            pygame.draw.rect(surface, color, rect)
            pygame.draw.rect(surface, (28, 29, 34), rect, width=2)

    def interact(self, position, inventory=None) -> str | None:
        nearby = pygame.Rect(
            round(position[0] - 42),
            round(position[1] - 42),
            84,
            84,
        )
        candidates = [
            mechanism
            for mechanism in self.mechanisms
            if mechanism.rect.colliderect(nearby)
        ]
        if not candidates:
            return "No hay ningún mecanismo cerca."

        mechanism = min(
            candidates,
            key=lambda item: math.dist(position, item.rect.center),
        )
        if mechanism.mechanism_type == "door":
            if not self.puzzle_solved:
                return "La puerta está cerrada: resuelve el puzzle."
            if mechanism.requires_key and (
                inventory is None or not inventory.consume("key")
            ):
                return "La puerta necesita una llave."
            self.door_open = True
            return "Puerta abierta."
        if mechanism.active:
            return f"{mechanism.name} ya está activada."

        if self.puzzle_sequence:
            next_index = len(self.puzzle_progress)
            if (
                next_index >= len(self.puzzle_sequence)
                or mechanism.puzzle_index != self.puzzle_sequence[next_index]
            ):
                self.puzzle_progress.clear()
                for switch in self.mechanisms:
                    if switch.mechanism_type == "switch":
                        switch.active = False
                return "Orden incorrecto. El puzzle se reinició."
            self.puzzle_progress.append(mechanism.puzzle_index)
            mechanism.active = True
            if len(self.puzzle_progress) == len(self.puzzle_sequence):
                self.puzzle_solved = True
                return "Puzzle resuelto. Ahora abre la puerta con una llave."
        else:
            mechanism.active = True
            self.puzzle_solved = all(
                switch.active
                for switch in self.mechanisms
                if switch.mechanism_type == "switch"
            )
        return f"{mechanism.name} activada."

    def collides(self, rect):
        """Devuelve True si el rectángulo toca algún obstáculo."""
        if any(rect.colliderect(obstacle) for obstacle in self.collision_rects):
            return True
        return not self.door_open and any(
            mechanism.mechanism_type == "door"
            and rect.colliderect(mechanism.rect)
            for mechanism in self.mechanisms
        )