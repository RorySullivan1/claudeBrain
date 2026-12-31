import json
from datetime import datetime


def process_event(event):
    return {"user": event["user_id"], "kind": event["type"], "at": datetime.utcnow().isoformat()}


def main(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            print(process_event(json.loads(line)))
