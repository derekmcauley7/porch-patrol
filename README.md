# 🔔 Operation: Porch Patrol — Setup Guide

An AI-powered doorbell notification pipeline for Home Assistant + Frigate + Ollama.

When a person is detected at the doorbell, this pipeline:

1. Debounces off the Frigate occupancy sensor (3 seconds).
2. Logs into the Frigate API and looks up the latest matching event.
3. Fetches the full (uncropped) snapshot and saves it in two places.
4. Resizes a copy for the vision model.
5. Sends the image to a local Ollama vision model (via HA's AI Task) to
   generate a description of who's at the door.
6. Pushes an iOS notification with the snapshot + AI description.
7. Appends the visit to a rolling 24-hour log.
8. Lets you ask by voice: **"Who was at the door today?"**

---

## Architecture at a glance

| Component | Runs on | Role |
|-----------|---------|------|
| Home Assistant | Raspberry Pi (HA OS) | Orchestration, notifications, voice |
| Frigate NVR | ZimaBoard (ZimaOS) | Camera detection + snapshots (HTTPS :8971) |
| Ollama | ZimaBoard | Local vision model (e.g. `moondream`) |
| Nabu Casa | Cloud | Remote access for notification image links |

Snapshots are written to **two** locations on purpose:
- `/media/frigate_snapshots/` — readable by HA's AI Task (media source).
- `/config/www/frigate_snapshots/` — served unauthenticated at `/local/...`
  so the notification image link works without a login.

---

## What's in this bundle

```
porch-patrol/
├── README.md                          ← this file
├── home_assistant/
│   ├── configuration.yaml             ← rest_command, shell_command, sensor, intent
│   ├── automations.yaml               ← the main Porch Patrol automation
│   ├── scripts.yaml                   ← the "who was at the door" voice script
│   └── secrets.yaml.example           ← template for your Frigate login
├── custom_sentences/
│   └── en/
│       └── porch_patrol.yaml          ← voice sentence variants
└── scripts/
    ├── porch_patrol_log.py            ← append a visit to the JSON log
    ├── porch_patrol_read.py           ← spoken 24h summary (for voice)
    ├── porch_patrol_sensor.py         ← dashboard sensor (state + attrs)
    └── resize_snapshot.py             ← shrink snapshot for the vision model
```

---

## Placeholders to replace

Before anything works, search-and-replace these across the bundle:

| Placeholder | Replace with | Found in |
|-------------|--------------|----------|
| `<FRIGATE_HOST>` | Frigate host/IP (e.g. your ZimaBoard's LAN IP) | configuration.yaml |
| `<FRIGATE_PORT>` | Frigate HTTPS port (default `8971`) | configuration.yaml |
| `<FRIGATE_USERNAME>` / `<FRIGATE_PASSWORD>` | Frigate login | secrets.yaml |
| `<NABU_CASA_URL>` | Your Nabu Casa URL (`https://xxxx.ui.nabu.casa`) | automations.yaml |
| `<your_phone>` | Your mobile app notify target (e.g. `notify.mobile_app_iphone`) | automations.yaml |

---

## Step-by-step setup

### 1. Prerequisites

- Frigate running with a `doorbell` camera and a `driveway` zone.
- A Frigate occupancy binary sensor exposed to HA
  (`binary_sensor.driveway_person_occupancy` — adjust the name if yours differs).
- Ollama running on the ZimaBoard with a vision model pulled, e.g.:
  ```
  ollama pull moondream
  ```
- The **Ollama** integration added in HA, and an **AI Task** entity
  configured to use it (e.g. `ai_task.ollama_vision_task`).
- HA **Advanced Mode** on (Profile → Advanced Mode) so `command_line`
  and `shell_command` work as expected.
- Pillow available to HA's Python for the resize script. On HA OS the
  `command_line`/`shell_command` Python usually has it; if not, the
  resize step is optional (the AI Task can read the full snapshot too —
  just point `media_content_id` at the full `.jpg`).

### 2. Copy the Python scripts

Copy the four files from `scripts/` into `/config/scripts/` on your HA box:

```
/config/scripts/porch_patrol_log.py
/config/scripts/porch_patrol_read.py
/config/scripts/porch_patrol_sensor.py
/config/scripts/resize_snapshot.py
```

(The paths in the config point at `/config/scripts/…`, so keep that folder.)

### 3. Copy the custom sentences

Copy `custom_sentences/en/porch_patrol.yaml` to:

```
/config/custom_sentences/en/porch_patrol.yaml
```

This gives you the many phrasings of "who was at the door" so the
built-in conversation agent maps them all to the `WhoWasAtTheDoor` intent.

> Note: the sentence file's intent is `WhoWasAtTheDoor`, matched by the
> `intent_script` block in `configuration.yaml`. If you'd rather have the
> voice assistant run the `who_was_at_the_door` *script* instead of the
> intent's inline template, wire the intent's action to
> `script.who_was_at_the_door` — either approach works.

### 4. Merge the config

Open `home_assistant/configuration.yaml` and merge each block into your
real `configuration.yaml`. **Do not create duplicate top-level keys** —
if you already have `shell_command:`, `rest_command:`, `command_line:`,
or `intent_script:`, add the new entries *under* the existing key rather
than repeating the key. (This was the #1 source of "Invalid config"
errors when building it originally.)

### 5. Add the secret

Copy the line from `secrets.yaml.example` into your real
`/config/secrets.yaml` and fill in your Frigate username/password.
Keep it valid single-line JSON.

### 6. Create the helper

Create an **input_text** helper to hold the last event id
(Settings → Devices & Services → Helpers → Create Helper → Text):

- Name: `Last Porch Patrol Event ID`
- Entity id: `input_text.last_porch_patrol_event_id`
- Max length: bump to ~100 so full event ids fit.

### 7. Add the automation

Paste the automation from `home_assistant/automations.yaml` into your
`automations.yaml` (or recreate it via the UI in YAML mode). Fix the
`<NABU_CASA_URL>` and `<your_phone>` placeholders.

### 8. Add the voice script

Merge `home_assistant/scripts.yaml` into your `scripts.yaml`.

### 9. Restart & check config

- Developer Tools → YAML → **Check Configuration** first.
- Then restart Home Assistant.
- Confirm `sensor.porch_patrol_visitors` exists and has a numeric state.

### 10. Test

- Trigger a person detection at the doorbell (or manually run the
  automation from Developer Tools → run the `🔔 Operation: Porch Patrol`
  automation).
- You should get a push notification with an image + description.
- Then ask your voice assistant: **"Who was at the door today?"**

---

## Troubleshooting notes (hard-won)

- **Snapshot race condition:** Frigate sometimes isn't ready with the
  snapshot the instant the event fires. The `frigate_save_full_snapshot`
  shell command uses `curl --retry 5 --retry-delay 1 --retry-all-errors`
  to ride that out. If you still get blank images, bump the retries.
- **`!secret` inside JSON:** the login payload must be stored as a
  complete JSON string in `secrets.yaml` — you can't sprinkle `!secret`
  inside a JSON literal in configuration.yaml.
- **AI Task step failing shouldn't kill the notification:** that step has
  `continue_on_error: true`, and the `clean_desc` template falls back to
  "Someone is at the door." if the model returns nothing.
- **Ollama holding models in RAM (OOM on the ZimaBoard):** with Frigate's
  detection load + Ollama keeping a vision model resident, 8 GB gets
  tight. Consider setting `OLLAMA_KEEP_ALIVE` shorter so the model
  unloads between calls, and/or use a small model like `moondream`.
- **Duplicate YAML keys:** covered above but worth repeating — the single
  most common failure. One `shell_command:`, one `rest_command:`, etc.
- **Cookie parsing:** the automation reads `Set-Cookie` (some setups
  return lowercase `set-cookie`) — the template handles both.

---

*Built for a local-first smart home. No cloud vision APIs — the doorbell
description is generated entirely on-device by Ollama.*
