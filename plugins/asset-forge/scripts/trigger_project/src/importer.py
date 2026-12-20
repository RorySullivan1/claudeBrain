from parser import parse


def run(path):
    with open(path, encoding="utf-8") as f:
        return [parse(line) for line in f if line.strip()]
