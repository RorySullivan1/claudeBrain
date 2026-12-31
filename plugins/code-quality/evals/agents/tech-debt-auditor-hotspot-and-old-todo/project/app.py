"""Entry point: python app.py export|summary."""
import json
import sys

from billing.engine import final_amount
from reports.export import export
from reports.summary import summary
from utils.dates import month_start


def main(argv=None):
    argv = argv or sys.argv[1:]
    rows = json.load(sys.stdin)
    print((export if argv[0] == "export" else summary)(rows), end="")


if __name__ == "__main__":
    main()
