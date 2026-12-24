# Santa Mission Control: why a companion?

## Decision

[TinyJettyApps’ Santa Tracker](https://github.com/tinyjettyapps/santa-tracker-home-assistant/tree/019c1fd2b37247cc940947d441eddcf8cdcccf12) already supplies the route, clock and animated map. Mission Control adds instruments, counters and cameras using that same flight data. Its own domain, `santa_mission_control`, lets it install alongside `santa_tracker` without overwriting the tracker’s files. A single source also avoids duplicate downloads and conflicting positions or arrival times.

A dashboard-only plugin would not give HA automations persistent entity IDs. A Supervisor app would need its own process, authentication and bridge, and would exclude Container users. A config-entry integration serves the card, runs inside Core and can use local state events directly. It runs with Core privileges. Marketplace/HACS packaging is not catalog approval. The repository ships one component and `hacs.json`; manifest tests use Core’s actual Marketplace validators, not a remote installation.

## Ownership and data flow

```text
Google → TinyJettyApps → HA status, location, takeoff → local estimates → HA sensors
                       → tracker card ───────────────────────────┐
Local MP4s → browser player ──────────────────────────────────────┴→ combined card
```

- Tracker owns the API, cache, real and preview clocks, map, route, presents, next stop and `zone.home` estimate. Mission Control does not import tracker internals, request Google data, send coordinates or store a second route. It cannot provide an independent offline flight. The original YAML, templates and videos are not redistributed.
- The config flow looks for an enabled trio of `sensor` registry entries from a single `santa_tracker` entry by translation key, not English names or guessed IDs. This is a runtime compatibility check, not an installer for third-party code. Core dependencies are `frontend` and `http`. Already configured entries can start in either order; registry events rebind subscriptions. Missing or unusable inputs make the companion unavailable. Removal cancels subscriptions and the active timer. Static routes are registered once per Core process and disappear on restart after uninstall.
- [Upstream sensor contract](https://github.com/tinyjettyapps/santa-tracker-home-assistant/blob/019c1fd2b37247cc940947d441eddcf8cdcccf12/custom_components/santa_tracker/sensor.py): status is `pre_flight`, `flying`, `at_stop` or `landed`. Status and location must agree on boolean `preview`. Location supplies `clock.speed` and optional newest-first `recent_stops`; only five city labels are retained, bounded to 255 characters. These attributes are not a versioned public API. If they change, retest against the new release before changing the adapter.
- Takeoff is already translated to real time. Multiply the UTC time since that timestamp by the clock speed (1 or 60); applying the API offset again would shift the flight twice. No final landing timestamp is exposed. Use a nominal 25 hours for the story, hold progress below 100% while active, force 0% before takeoff and 100% at landing. Estimated counters scale linearly from integer targets and never accumulate restart drift. The sleigh gets lighter; speed and altitude vary only in flight. They are fictional, not inferred from geographic coordinates.
- Refresh on input changes and every 30 seconds in active normal flight or 2 seconds at 60×. No repeating timer outside active flight. Shared snapshots feed all sensors; history volume increases during preview. Automation examples check preview explicitly rather than treating missing data as real flight.
- The wrapper uses the registered `santa-tracker-card` element; no upstream JS or assets are copied. The embedded standalone player advances on video completion rather than a fixed automation. Browser-local camera selection means different screens need not match. Static files are public and must contain only publishable material. See [generation provenance](examples/VIDEO-PROMPTS.md).

## Route preview and compatibility

The provider publishes recent stops but only one next stop as entities. Rather than polling Google again or inventing a list, `route_view.py` optionally reads a bounded view of the same installed tracker’s `runtime_data.data` snapshot. This is a private compatibility dependency, not a supported API. Check the entry, phase and preview mode, take at most five city names beginning at `next_index`, and validate the final gift count as a positive JSON-safe integer. On incompatible data, prefer the public Next stop sensor, then the current `to_stop` only in flight. A missing gift goal leaves the gauge unfilled. No route is stored, copied into HA attributes or sent to another service. If upstream exposes these fields publicly, replace this adapter.

The two route sensors expose bounded `cities` arrays. The progress entity supplies `targets`, `phase` and `speed_multiplier` for the display. Story totals use the original project’s numerical goals where available, including a nominal 168,125-mile distance, converted to km. It is not a GPS odometer. The blueprint checks live flight and future arrival inside its action sequence as well as requiring a time trigger, so manual runs cannot bypass those checks.

## Dashboard design

The original screenshot is a design reference, not a template or an asset. All three layouts share one Lovelace element and the same view of the sensors. The wide grid puts route and video alongside gauges; container queries collapse the same elements for narrow cards. Resizing does not restart playback. The full-screen button uses the browser API, not an HA panel registration. The nested tracker is still responsible for its own map and controls. Localized labels and imperial conversion affect presentation only.

HA stays authoritative for automation. A visible browser updates the UTC clock and countdown every second, and optionally projects the simulated counters forward at most one sample interval using the provider speed. For gifts it uses just the two stop bounds and the provider’s 30% transit / 70% stop split. It never writes to the state machine. Hiding or removing the card stops the timer and suspends the media. Reduced-motion mode disables the projected values. City strings are rendered as text and custom clip directories are restricted to local static files.

## Verification boundary

The offline suite exercises arithmetic, config flow, state loss, local HTTP content, removal, example automation schema and Marketplace manifests. The opt-in suite boots both integrations in temporary Core, fetches through the real tracker, exercises accelerated preview, registry rename, unload and recovery. Playwright covers browser behavior separately. These checks are not a production deployment, a test of every browser, or a full Christmas Eve flight. See [development commands](README.md#development).

## What we learned from the original YAML project

Baseline: [chrisefrost/HomeAssistant-Santa-Tracker at 172c2f4](https://github.com/chrisefrost/HomeAssistant-Santa-Tracker/tree/172c2f49021013d873434b716c31bdd03bd8f2cc), including the README, REST configuration, templates, automation, file layout, recent history and **six issues with five comments** (open and closed, checked 2026-12-22). Findings concern that revision, not every installation.

| Upstream thread | Evidence and design response |
| --- | --- |
| [#1 – indentation](https://github.com/chrisefrost/HomeAssistant-Santa-Tracker/issues/1) (closed) | The corrected automation already puts `target` outside `data`. Its description still says eight seconds but `/6` fires every six. A timer does not know if the browser finished playback. Use the media element’s `ended` event instead. |
| [#2 – missing helper](https://github.com/chrisefrost/HomeAssistant-Santa-Tracker/issues/2) (closed) | Current `configuration.yaml` **does** define `input_text.random_video_filename`, while the README also suggests creating it manually. No helper, random filename service call or per-house playback state is needed here. |
| [#3 – location](https://github.com/chrisefrost/HomeAssistant-Santa-Tracker/issues/3) (open) | The `/info` response included a coordinate pair consistent with the requester, not the preflight village. Never display that field. The thread points to the route file and timing algorithm. Use an itinerary and bounded cache, not a shell command, full-route state attributes or a fixed test offset. No photo hotlinking. |
| [#4 – HAOS install](https://github.com/chrisefrost/HomeAssistant-Santa-Tracker/issues/4) (open) | Address the installation problem with one HACS integration and a manual fallback. It will not appear in Settings → Apps. |
| [#5 – first clip only](https://github.com/chrisefrost/HomeAssistant-Santa-Tracker/issues/5) (open) | The upstream tree has no promised `dashboard/` player. Changing text alone cannot advance a video, random repeats need not change state, and the sample MP4s run just over six seconds. These are plausible failure modes, not a diagnosis of the reporter’s browser. Ship a separate browser player with the examples. |
| [#6 – generation prompt](https://github.com/chrisefrost/HomeAssistant-Santa-Tracker/issues/6) (open) | The README has a suggested prompt, not provenance for the exact clips. Link to it rather than claiming to know the prompt or redistributing movies. |

The reviewed template uses `_fixed` city IDs instead of the documented IDs. Its GPS branch expects three sensors not created by the REST snippet. Otherwise three copies of a city list move at a constant rate, independently of the fixed UK ETA. The status templates parse local strings and remove timezone information. Some counters use rounded per-second rates; elapsed time, laughter, random altitude and speed can continue after landing. The separate API duration is not consistently used. The trigger runs every second even in the off-season. The dashboard directory referenced by the upstream README is absent, so Mission Control provides its own combined card.
