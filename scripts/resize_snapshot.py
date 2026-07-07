#!/usr/bin/env python3
import sys
from PIL import Image
event_id = sys.argv[1]
src = f"/media/frigate_snapshots/{event_id}.jpg"
dst = f"/media/frigate_snapshots/{event_id}_small.jpg"
img = Image.open(src)
img.thumbnail((640, 640))
img.save(dst, "JPEG", quality=85)
