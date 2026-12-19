import argparse
import sys


def count_words(text: str) -> int:
    return len(text.split())


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("file")
    a = p.parse_args(argv)
    text = open(a.file, encoding="utf-8").read()
    print(count_words(text))


if __name__ == "__main__":
    sys.exit(main())
