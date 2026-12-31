from shop.models import Order


def test_summary():
    assert Order(1, 1999).summary() == "Order 1: $19.99"
