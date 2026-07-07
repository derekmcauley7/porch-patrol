#!/usr/bin/env python3
import json, datetime
LOG = "/config/porch_patrol_log.json"
def fmt_time(dt, now):
    day = "Today" if dt.date() == now.date() else ("Yesterday" if dt.date() == (now - datetime.timedelta(days=1)).date() else dt.strftime("%a %d %b"))
    h = dt.strftime("%I").lstrip("0") or "12"
    return f"{day} {h}:{dt.strftime('%M%p').lower()}"
def main():
    now = datetime.datetime.now().astimezone()
    cutoff = now - datetime.timedelta(hours=24)
    try:
        log = json.load(open(LOG))
    except Exception:
        log = []
    events = []
    for e in log:
        try:
            dt = datetime.datetime.fromisoformat(e["ts"])
        except Exception:
            continue
        if dt.tzinfo is None:
            dt = dt.astimezone()
        if dt >= cutoff:
            events.append((dt, e.get("desc", "").strip()))
    events.sort(key=lambda x: x[0], reverse=True)
    event_list = [{"time": fmt_time(dt, now), "iso": dt.isoformat(), "desc": d} for dt, d in events]
    if event_list:
        md = "\n".join(f"**{x['time']}**  \n{x['desc']}" for x in event_list)
    else:
        md = "_No visitors in the last 24 hours._"
    print(json.dumps({"state": len(event_list), "events": event_list, "markdown": md, "last_updated": now.isoformat()}))
if __name__ == "__main__":
    main()
