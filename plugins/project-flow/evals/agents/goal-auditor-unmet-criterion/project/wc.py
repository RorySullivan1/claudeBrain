import argparse
import sys


def count_words(text: str) -> int:
    return len(text.split())


def count_lines(text: str) -> int:
    return text.count("\n")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--lines", action="store_true")
    p.add_argument("--chars", action="store_true")
    a = p.parse_args(argv)
    text = open(a.file, encoding="utf-8").read()
    if a.lines:
        print(count_lines(text))
    elif a.chars:
        print(len(text))
    else:
        print(count_words(text))


if __name__ == "__main__":
    sys.exit(main())
