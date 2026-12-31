"""Load and validate sites.yaml."""
from pathlib import Path

import yaml
from pydantic import BaseModel, HttpUrl


class Site(BaseModel):
    name: str
    url: HttpUrl
    timeout_s: float = 10.0


def load(path):
    raw = yaml.safe_load(Path(path).read_text())
    return [Site(**entry) for entry in raw["sites"]]
