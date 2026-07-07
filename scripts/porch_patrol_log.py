#!/usr/bin/env python3
# Appends a visitor event to the rolling JSON log. Called by Porch Patrol.
# Usage: porch_patrol_log.py "<description text>"
import json, os, sys, datetime

LOG = "/config/porch_patrol_log.json"
MAX_ENTRIES = 40  # ~keeps well over a day; reader filters to 24h

def main():
    desc = sys.argv[1] if len(sys.argv) > 1 else ""
    desc = desc.strip()
    if not desc:
        return
    try:
        with open(LOG) as f:
            log = json.load(f)
        if not isinstance(log, list):
            log = []
    except (FileNotFoundError, json.JSONDecodeError):
        log = []
    log.append({"ts": datetime.datetime.now().astimezone().isoformat(), "desc": desc})
    log = log[-MAX_ENTRIES:]
    tmp = LOG + ".tmp"
    with open(tmp, "w") as f:
        json.dump(log, f)
    os.replace(tmp, LOG)  # atomic

if __name__ == "__main__":
    main()
