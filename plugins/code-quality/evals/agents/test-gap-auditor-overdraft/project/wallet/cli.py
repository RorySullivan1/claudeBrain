"""wallet CLI: `wallet statement OWNER` prints a statement from wallet.json."""
import argparse
import json
from pathlib import Path

from .accounts import Account, statement


def main(argv=None):
    parser = argparse.ArgumentParser(prog="wallet")
    parser.add_argument("command", choices=["statement"])
    parser.add_argument("owner")
    args = parser.parse_args(argv)
    data = json.loads(Path("wallet.json").read_text())
    acct = Account(args.owner, data[args.owner]["balance"], data[args.owner]["history"])
    print(statement(acct))
