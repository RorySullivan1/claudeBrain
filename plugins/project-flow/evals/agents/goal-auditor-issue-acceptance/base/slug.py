"""Turn titles into URL slugs."""
import argparse
import re


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("text")
    args = ap.parse_args(argv)
    print(slugify(args.text))


if __name__ == "__main__":
    main()
