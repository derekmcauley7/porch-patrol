#!/usr/bin/env python3
# Reads the log, filters to the last 24h, and prints a spoken-friendly summary.
# stdout is captured by HA shell_command response_variable (.stdout).
import json, datetime

LOG = "/config/porch_patrol_log.json"

def fmt_time(dt, now):
    # "1:30pm today" / "9:05am yesterday"
    day = "today" if dt.date() == now.date() else "yesterday"
    h = dt.strftime("%I").lstrip("0") or "12"
    return f"{h}:{dt.strftime('%M%p').lower()} {day}"

def main():
    now = datetime.datetime.now().astimezone()
    cutoff = now - datetime.timedelta(hours=24)
    try:
        with open(LOG) as f:
            log = json.load(f)
    except Exception:
        log = []

    events = []
    for e in log:
        try:
            dt = datetime.datetime.fromisoformat(e["ts"])
            if dt.tzinfo is None:
                dt = dt.astimezone()
        except Exception:
            continue
        if dt >= cutoff:
            events.append((dt, e.get("desc", "").strip()))

    events.sort(key=lambda x: x[0])

    if not events:
        print("No one has been detected at the door in the last 24 hours.")
        return

    n = len(events)
    header = f"There {'was 1 visitor' if n == 1 else f'were {n} visitors'} at the door in the last 24 hours. "
    lines = [f"At {fmt_time(dt, now)}: {desc}" for dt, desc in events]
    print(header + " ".join(lines))

if __name__ == "__main__":
    main()
