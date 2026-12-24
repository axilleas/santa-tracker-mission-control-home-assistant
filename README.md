# Santa Mission Control for Home Assistant

**A companion to [TinyJettyApps’ Santa Tracker](https://github.com/tinyjettyapps/santa-tracker-home-assistant), based on [chrisefrost’s HomeAssistant-Santa-Tracker](https://github.com/chrisefrost/HomeAssistant-Santa-Tracker).** TinyJettyApps supplies the animated village, map, countdown, route and home ETA. Mission Control adds a rotating North Pole camera feed, sleigh instruments, snack and delivery counters, and a single dashboard card. Everything is a Christmas simulation, not live GPS or real surveillance.

Requires Home Assistant Core 2026.12.3 or newer on OS or Container. Tested with TinyJettyApps 0.3.0.

Choose a full-width flight console, a map-free CAPCOM layout, or a compact card. The default is **Hybrid**; select **Compact** for a smaller display.

![Wide CAPCOM layout in flight with gauges, cameras and route information](docs/images/capcom.png)

*CAPCOM layout, captured in Chromium using a preview flight from a temporary Home Assistant instance. The optional drinks display is enabled here. Choose Hybrid to add the animated map.*

## Development

### Credits and sources

- **[chrisefrost](https://github.com/chrisefrost/HomeAssistant-Santa-Tracker)** created the original YAML dashboard concept, refreshments, delivery counters and CCTV idea. This is a separate implementation, not a fork or a repackaging of that code.
- **[TinyJettyApps](https://github.com/tinyjettyapps/santa-tracker-home-assistant)** wrote the required tracker and the map/village card embedded here. Install it separately. Its [NOTICE](https://github.com/tinyjettyapps/santa-tracker-home-assistant/blob/main/NOTICE) covers its artwork, code and map sources.
- **[SHRMark](https://github.com/chrisefrost/HomeAssistant-Santa-Tracker/issues/3#issuecomment-6719934019)** identified the location problem and shared a Home Assistant example showing how to use Google’s flight plan to estimate Santa’s position and count presents between stops.
- **[Google’s Santa Tracker team](https://github.com/google/santa-tracker-web/blob/main/static/src/api/location.js)** provides the online itinerary and published the reference calculations for movement and gift delivery.

No third-party videos, tracker code, map assets or Google routes are bundled. This project is independent of the above authors, Google and Home Assistant. See the [architecture and original issue review](ARCHITECTURE.md).

### License

Santa Mission Control’s original work is available under the [MIT License](LICENSE). The separately installed Santa Tracker and other upstream projects retain their own licenses and terms.

### AI disclosure

**This integration, dashboard card, tests, examples and documentation were AI-generated** using OpenAI’s `gpt-6.3-astra` model through Hermes Agent. AI subagents helped with route analysis, telemetry, the dashboard, video player, notification blueprint and code review. The review was performed by AI, not an independent human reviewer. Mission Control does not use an AI model at runtime.

<details>
<summary>Original user prompt (verbatim)</summary>

> read https://github.com/chrisefrost/HomeAssistant-Santa-Tracker very carefully (code and issues). Find if anything needs updating, then do what it takes to turn it into an app or a marketplace integration. Create a new repo for the app/integration that uses either the code as is or our fork with any modifications. Document your reasoning into an architecture markdown file and add comprehensive instructions on how to install /use it in the readme. Spawn as many sub agents as needed.

</details>

The three fictional CCTV scenes were generated with **MiniMax Hailuo 3 Max** via OpenRouter. See [the exact video prompts and editing notes](examples/VIDEO-PROMPTS.md).

The follow-up prompt **“do A”** selected the companion approach: extend TinyJettyApps’ tracker with a CAPCOM-inspired dashboard rather than maintain another tracking engine.

<details>
<summary>Development setup and tests</summary>

Run from the repository root with Python 3.14 and `uv`:

```sh
uv venv --python 3.14
uv pip install -r requirements-dev.txt
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/python -m pytest -q
# Optional: run a real second integration in a temporary HA, contacting Google.
git clone https://github.com/tinyjettyapps/santa-tracker-home-assistant ../tiny-santa
git -C ../tiny-santa checkout 019c1fd2b37247cc940947d441eddcf8cdcccf12
SANTA_TRACKER_CHECKOUT="$PWD/../tiny-santa" .venv/bin/python -m pytest -q
# Browser checks (Chromium required)
uv run --no-project --with playwright python tests/card.py
TINY_SANTA_DIR="$PWD/../tiny-santa" uv run --no-project --with playwright python tests/card.py
uv run --no-project --with playwright python tests/player.py custom_components/santa_mission_control/www
```

</details>

## Install

### 1. Set up the tracker first

[![Open TinyJettyApps Santa Tracker in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=tinyjettyapps&repository=santa-tracker-home-assistant&category=integration)

Search Marketplace or HACS for **Santa Tracker** by **TinyJettyApps**. If missing, use Add from link or Custom repositories → Integration with `https://github.com/tinyjettyapps/santa-tracker-home-assistant`. Download, restart Home Assistant, then **Settings → Devices & services → Add integration → Santa Tracker**. Verify that Status, Location and Takeoff are enabled on the Santa device. Set your HA home location for a local ETA.

### 2. Install Mission Control

[![Open Santa Mission Control in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=axilleas&repository=santa-tracker-mission-control-home-assistant&category=integration)

In **Settings → Marketplace → Add from link** (or **HACS → Custom repositories**), enter `https://github.com/axilleas/santa-tracker-mission-control-home-assistant`. Choose **Integration** if prompted. Add the repository, open **Santa Mission Control** and install it. This is a custom repository, not a default catalog listing.

**Manual alternative:** Download the [main branch ZIP](https://github.com/axilleas/santa-tracker-mission-control-home-assistant/archive/refs/heads/main.zip), extract it and copy only `custom_components/santa_mission_control` (including `www`, `brand` and `translations`) into `/config/custom_components/`. Check that `/config/custom_components/santa_mission_control/manifest.json` exists exactly there. Keep TinyJettyApps’ `santa_tracker` directory alongside it.

Restart Home Assistant. In **Settings → Devices & services → Add integration**, select **Santa Mission Control** and confirm. Refresh the browser. No YAML configuration, manual JS resource, separate video download or Supervisor app is needed.

[Open the Mission Control setup dialog after restart](https://my.home-assistant.io/redirect/config_flow_start/?domain=santa_mission_control)

### 3. Make the dashboard

Open a dashboard → Edit → Add card → **Santa Mission Control**. Choose a layout in the visual editor and save. No YAML required. For a TV or wall tablet, use a **Panel (single card)** view or make the card full width. The expand button enters fullscreen on supported browsers; press it again or use Escape to leave.

| Layout | When to use it |
| --- | --- |
| `hybrid` (default) | Village or animated flight map, cameras, gauges, flight path and counters together. |
| `capcom` | Instrument console with CCTV but no map by default. Ideal alongside a separate map. |
| `compact` | Progress bar instead of gauges by default; vertically arranged on a phone. |

Layout follows **card width**, not screen size. A narrow dashboard column stacks the panels even on a desktop. The wide console needs at least 960 CSS pixels. To paste a card instead, choose **Manual** and start with:

```yaml
type: custom:santa-mission-control-card
layout: hybrid
```

[Full example](examples/dashboard.yaml) · Optional settings:

| Setting | Default | Effect |
| --- | --- | --- |
| `theme` | `dark` | `dark` or `light` console; the tracker and video retain their own styling. |
| `units` | `metric` | `imperial` displays miles, mph, feet, US short tons and US gallons. HA sensor values stay metric. |
| `language` | `auto` | Follow HA language, or set `en`, `fr` or `el` for the console and player. Setup translations follow HA. Entity IDs, city names, the editor and embedded tracker are not translated by this setting. |
| `show_tracker` | Off in CAPCOM, on otherwise | Show TinyJettyApps’ map/village. YAML alias `show_map` takes precedence. |
| `show_gauges` | Off in Compact, on otherwise | Journey, presents, mince pies and carrots. A gift total may be unavailable, in which case only the count is shown. |
| `show_telemetry`, `show_delivery_stats`, `show_refreshments`, `show_flight_path`, `show_cctv` | `true` | Hide individual sections with `false`. |
| `show_alcohol` | `false` | Include beer, wine and port in refreshments. |
| `animated_counters` | `true` | Advance estimates in the browser between sensor updates. Respects reduced motion. Automations use actual sensor updates, not intermediate frames. |
| `entity_prefix` | `sensor.santa_mission_control_` | Override if you renamed the companion sensors together. |
| `cctv_folder`, `cctv_count` | Bundled clips, `3` | [Use your own MP4s](#cctv-and-privacy). |

### 4. Try the flight today

Open **Santa Tracker** (not Mission Control) → **Configure → Preview → 60×**. The counters should advance within a few seconds. Real speed also works. **Return Preview to Off** for Christmas Eve. Preview affects the tracker’s real entities and can trigger existing automations. The CCTV clips rotate independently of the flight.

## Sensors and automation

All 19 companion sensors share `sensor.santa_mission_control_` by default, e.g. `sensor.santa_mission_control_carrots`. Check Developer Tools → States for actual IDs. Keep the tracker’s Presents delivered and Arrival at home sensors enabled for the gift count and local countdown.

| Suffixes | Meaning |
| --- | --- |
| `progress`, `elapsed` | Estimated flight %, virtual seconds since takeoff |
| `speed`, `altitude`, `weight` | Fictional km/h, metres and tonnes; speed and altitude drop to zero at stops |
| `homes`, `chimneys`, `laughs` | Story totals, not Google's presents count |
| `pies`, `carrots`, `cookies`, `milk` | Treat counts and litres of milk |
| `beer`, `wine`, `port` | Litres, available even when hidden on the card |
| `distance` | Estimated kilometres flown toward a fictional 168,125-mile tour, not distance from home |
| `recent_stops`, `upcoming_stops` | Up to five cities in each direction, nearest first; `cities` contains a list. Only one next stop may be available on other tracker versions. |
| `preview` | `on` or `off`; unavailable if the required source data is missing or inconsistent |

**Notification blueprint:** Copy [arrival.yaml](blueprints/automation/santa_mission_control/arrival.yaml) to `/config/blueprints/automation/santa_mission_control/arrival.yaml` (create the directories if needed) and reload automations. Go to **Settings → Automations & scenes → Blueprints → Santa Mission Control – Santa is approaching → Create automation**. Check the three sensor IDs, choose a lead time (5 minutes to 2 hours, default 30 minutes), keep the persistent notification or pick your own actions, and save. This optional file is outside the integration folder. It deliberately ignores manual runs, previews and missing data, and won't catch up on a missed reminder.

**Alternative without a blueprint:** Create an empty automation → Edit in YAML → paste [the simple 30-minute example](examples/arrival.yaml). Check entity IDs and save. It requires a valid home ETA, active flight and explicit non-preview states. This is not a prediction for your street. Running actions manually bypasses this example’s top-level conditions. Use one approach, not both.

## CCTV and privacy

The three included silent MP4s rotate when playback ends. If autoplay is blocked, tap play. For a standalone Webpage card use `/santa_mission_control/cctv.html?count=3`. **Static files can be accessed without login. Never put private footage there.**

For your own clips, put `a1.mp4`, `a2.mp4`, etc. under `/config/www/santa/` (H.264 is a good browser choice). Restart if you just created `/config/www`. Set the card’s folder and clip count in the editor or use:

```yaml
type: custom:santa-mission-control-card
cctv_folder: /local/santa/
cctv_count: 2
```

Use a directory under `/local/` with letters, digits, hyphens or underscores, and 1–100 sequentially numbered clips. External URLs are not supported. Clear the folder and reset the count to 3 to switch back. Files outside the integration survive updates.

## Troubleshooting and removal

- **Missing dependency or unavailable counters:** check the tracker’s three required sensors, preview settings and logs. A missing source is not treated as zero. Check tracker compatibility if this happened after an update.
- **Card not found:** confirm both integrations loaded, hard-refresh or reopen the mobile app, and verify `/santa_mission_control/santa-mission-control-card.js` loads. Do not register it twice.
- **Update manually:** back up, replace only `santa_mission_control`, restart and hard-refresh. To uninstall, remove the example automation and card, remove the Mission Control config entry, uninstall its files and restart. TinyJettyApps can continue on its own.
