from dataclasses import dataclass

from shop.cli import format_price


@dataclass
class Order:
    id: int
    total_cents: int

    def summary(self) -> str:
        return f"Order {self.id}: {format_price(self.total_cents)}"
