import sys

from shop.models import Order
from shop.utils import load_orders


def format_price(cents: int) -> str:
    return f"${cents / 100:.2f}"


def main() -> None:
    for o in load_orders(sys.argv[1]):
        print(Order(**o).summary())
