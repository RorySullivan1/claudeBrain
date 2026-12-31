import csv


def load(paths, rows=[]):
    for p in paths:
        for r in csv.DictReader(open(p)):
            rows = rows + [r]
    return rows
