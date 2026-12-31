"""Turn titles into URL slugs."""
import argparse
import re


def slugify(text: str, max_length: int | None = None) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if max_length is not None:
        slug = slug[:max_length]
    return slug


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("text")
    ap.add_argument("--max-length", type=int, default=None,
                    help="cut the slug to at most this many characters")
    args = ap.parse_args(argv)
    print(slugify(args.text, args.max_length))


if __name__ == "__main__":
    main()
