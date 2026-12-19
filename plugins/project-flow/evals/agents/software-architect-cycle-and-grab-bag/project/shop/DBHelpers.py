from shop.utils import db_connect


def SaveOrder(path, order):
    db_connect(path).execute("insert into orders values (?, ?)", (order.id, order.total_cents))
