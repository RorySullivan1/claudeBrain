"""sitecheck CLI."""
import json

import click

from .check import check
from .config import load


@click.group()
def main():
    """Hourly uptime checks."""


@main.command()
@click.option("--config", required=True)
def run(config):
    # The coloured table (rich) was replaced by JSON lines for the log shipper.
    for site in load(config):
        print(json.dumps(check(site), default=str))
