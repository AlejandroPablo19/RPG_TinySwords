"""Inventario con acumulación por tipo y selección de objetos."""


ITEM_LABELS = {
    "medkit": "Botiquín",
    "ammo": "Munición",
    "key": "Llave",
    "powerup": "Potenciador",
    "meat": "Carne",
}


class Inventory:
    def __init__(self, slot_limit: int = 6):
        self.slot_limit = slot_limit
        self.counts = {item_type: 0 for item_type in ITEM_LABELS}
        self.selected_index = 0

    @property
    def available_items(self) -> list[str]:
        return [
            item_type
            for item_type, amount in self.counts.items()
            if amount > 0
        ]

    @property
    def selected_item(self) -> str | None:
        items = self.available_items
        if not items:
            return None
        self.selected_index %= len(items)
        return items[self.selected_index]

    def add(self, item_type: str, amount: int = 1) -> bool:
        if item_type not in self.counts:
            raise ValueError(f"Tipo de objeto desconocido: {item_type}")
        if amount <= 0:
            raise ValueError("La cantidad del objeto debe ser mayor que cero.")
        if (
            self.counts[item_type] == 0
            and len(self.available_items) >= self.slot_limit
        ):
            return False
        self.counts[item_type] += amount
        return True

    def consume(self, item_type: str, amount: int = 1) -> bool:
        if item_type not in self.counts:
            raise ValueError(f"Tipo de objeto desconocido: {item_type}")
        if amount <= 0:
            raise ValueError("La cantidad a consumir debe ser mayor que cero.")
        if self.counts[item_type] < amount:
            return False
        self.counts[item_type] -= amount
        self._normalize_selection()
        return True

    def discard_selected(self) -> str | None:
        item_type = self.selected_item
        if item_type is not None:
            self.consume(item_type)
        return item_type

    def select_next(self, direction: int = 1) -> str | None:
        items = self.available_items
        if not items:
            self.selected_index = 0
            return None
        self.selected_index = (self.selected_index + direction) % len(items)
        return self.selected_item

    def _normalize_selection(self) -> None:
        items = self.available_items
        if not items:
            self.selected_index = 0
        else:
            self.selected_index %= len(items)
