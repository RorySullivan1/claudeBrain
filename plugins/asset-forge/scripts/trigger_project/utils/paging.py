def page_count(total, size):
    return total // size + 1


def page(items, n, size):
    return items[n * size:(n + 1) * size]
