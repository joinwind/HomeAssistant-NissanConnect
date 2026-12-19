# Handoff: NissanConnect fork with patches for the Qashqai e-POWER

🇮🇹 Versione italiana: [HANDOFF.md](HANDOFF.md)

This file is for whoever (a person or another assistant) picks the work up without the conversation history. It is public: it contains no addresses, credentials, VINs or positions. Those details are in the owner's local notes.

Last updated: 2026-12-19.

## Goal

The Home Assistant integration `dan-r/HomeAssistant-NissanConnect` (EU, installed with HACS) gave little data for a **Nissan Qashqai J12 2025 e-POWER** (the API calls it `GASOLINE` / `ICE`, `canGeneration` "C1A_HS EVO", gateway "AVN"). The work has been:

1. make the integration work, and give more data, for this car;
2. propose each improvement upstream as a separate PR;
3. keep a branch of the fork with all the code, installable from HACS;
4. document the API for other developers.

The owner writes in Italian. PRs, commits and the public documentation are in English.

## Branches and PRs

The fork's default branch (`joinwind/HomeAssistant-NissanConnect`) is **`joinwind-custom`**: upstream 0.10.0, all the PRs below, and the local additions. In HACS, add the fork as a custom repository (category Integration).

| PR (to dan-r) | Fork branch | Content |
|---|---|---|
| 175, 176, 177 | | merged upstream (unknown lock state, `state_class`, refresh after a location error) |
| 180 | `fix/qashqai-renumbered-services` | detects location, locks, horn/lights and trips with the **renumbered service IDs** (874, 886, 883, 891) |
| 181 | `feat/health-status` | tyre pressures from `health-status` |
| 182 | `feat/vehicle-status-main` (on the fork as `feat/vehicle-status`) | windows, per-door locks, engine oil range from `vehicle-status` |
| 183 | `feat/restrictions` | speed limit, curfew, area limits (`gfc_restrictions`) |
| 184 | `feat/last-notification` | time of the latest notification |
| 185 | `feat/warning-lamps` | instrument cluster warning lamps and engine hood |
| 186 | `docs/nissan-eu-api` | `docs/nissan-eu-api.md`: servers, service IDs, endpoints |
| 170, 111 | (other authors) | other people's PRs: Leaf 2026 (170), Patrol Y63 (111, in conflict) |

Status on 2026-12-19: 180–186 open, automatic checks passing where they have run, no maintainer review yet. The local additions not yet proposed (extended trip statistics, service mileage, climate state sensor, update times) exist only in `joinwind-custom`; the owner said "not now" to proposing them.

### How the PRs avoid conflicts with each other

The owner does not want to rebase. Every PR starts from `origin/main` and inserts its code at **different places** of the same files: initial attributes on distinct lines, separate `try:` blocks in `fetch_all`, new methods in different places, translations on different keys, classes at different spots. Before publishing, the merge is tried pairwise and all together with `git merge-tree --write-tree`. When you add a PR, pick an insertion point none of the others use and repeat the test.

### Commits and PRs

- Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`; PR descriptions end with `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
- PR descriptions say honestly what was tested and what was not, and have a **Tests** section with the test file and how many tests it holds. Lint is `ruff check .`.
- Before publishing anything (PRs, comments, pushing new branches) show the draft to the owner and wait for a yes.

## The code

`custom_components/nissan_connect/`:
- `kamereon/kamereon.py`: API client. `Vehicle.__init__` reads the services the car declares and sets `self.features`; `fetch_all` calls the `fetch_*` methods, each wrapped in a `try` so one failure does not stop the others. Optional features depend on `Feature` (in `kamereon_const.py`).
- `sensor.py`, `binary_sensor.py`: entities; an entity is created only when its data exists (`is not None`).
- `translations/en.json`, `it.json`: entity names (`translation_key`).

Conventions to keep: a missing state is "unknown", never a made-up value (for example "locked"); optional `fetch_*` methods must not break the rest.

### Renumbered service IDs (the key point)

Recent cars declare new numbers (800–900) instead of the old ones. The right ones, taken from the strings of the MyNISSAN 4.0.0 app: 874 car location, 878 remote lock/unlock and lock status, 883 horn and lights, 886 remote status check, 891 driving history, 884/893/894 curfew/zone/speed alerts. **866, 871 and 875 are NOT those** (old versions of #180 and PR #111 used them by mistake). The full table is in `docs/nissan-eu-api.md`.

The Qashqai **does not declare** 882, 907, 922, 896: so no remote climate or engine start. This was also checked with an `hvac-start` of type `cancel`, sent once with the owner's explicit yes: the answer was 403.

### Data available on this car

Location, locks and doors, windows, engine hood, tyre pressures (in millibar), engine oil range, warning lamps (18), limits, notifications, trip history (day, month, year), internal temperature (updated only when the car wakes up), mileage and service distance. **Not available:** remote climate/engine, service expiry, service due date (404), per-trip costs (they need the fuel price set in the app), quarterly summaries (error 400), charging (it is not an electric car). `co2Saving` in the trip history is not reliable.

## On the owner's Home Assistant

Access details (address, SSH key, config entry id) are in the local notes, not here. The procedure that worked:

1. The SSH user (BusyBox) is not root: files are written with `sudo tee`. `/config` is a symlink.
2. **Before touching files, make a copy** in a backup folder under `/config` and compare the written files with `cmp`.
3. **Reloading the config entry does not reload Python code**: changing code or the dashboard file (`.storage/lovelace.*`) needs a **full restart** of Home Assistant. The `homeassistant.restart` call answers 502 (normal); wait by polling `/manifest.json` (about 45 s plus 60–80 s).
4. To try an endpoint, put a **temporary probe** in `kamereon.py`, restart, read the core log (filter on the probe's name), **restore the original file** (checked with `cmp`) and restart again. Write only field names, states and numbers to the log.
5. HACS updates of the integration overwrite patches; with the fork as a custom repository this does not happen, but an upstream update must be merged into `joinwind-custom` by hand.

### Dashboard

The "Auto" view of the "Casa 2026" dashboard is generated by a local script (`dashboard_auto.py`, outside this repository, in the owner's working folder): it reads the dashboard JSON, replaces the `auto` view and writes the new JSON. Before writing to the live file, compare the current file with the last one installed.

## Safety and privacy rules (binding)

- **No command that writes to the car** without an explicit yes for that action: no lock/unlock, engine start, climate, charging. Horn and lights were tested with permission and work.
- Do not query the subscription store (POST calls to a payment server) or the access and pairing endpoints (delegated users, digital key, unpair, data reset).
- Never in logs or in public: VIN, module ids (ivi/ivc/IMEI/SIM), positions, addresses, notification texts, email, passwords. The time zone endpoint returns the car's position. In one case a probe wrote it to the log; that line stays in the Home Assistant log, and the log must not be shared.
- The app's APK is analysed statically only: it is not run and not downloaded from third-party sites; the owner supplies the file. Public documentation contains only numbers, names and paths, never app code.
- External effects (PRs, comments, pushes) need the owner's yes for each one.

## Automated tests

Each of PRs 180–185 has its own file in `tests/` (`test_renumbered_services.py`, `test_tyre_pressure.py`, `test_vehicle_status.py`, `test_restrictions.py`, `test_last_notification.py`, `test_warning_lamps.py`). They use invented data and the responses we have seen, never personal data, and do not use the network.

To run them locally:
1. You need **Python 3.14** and the dependencies of `requirements.test.txt` (`pytest-homeassistant-custom-component`, which requires Python 3.14; it does not install on 3.13). With `uv`: `uv venv --python 3.14 .venv`, then `uv pip install -r requirements.test.txt`.
2. `python -m pytest -q tests/`. It takes about a second.
3. In some environments (sandboxes) the test `tests/test_kamereon.py::test_car_command_is_sent_on_a_new_connection` **hangs**, because it opens a local network port. Skip it with `--deselect tests/test_kamereon.py::test_car_command_is_sent_on_a_new_connection`; it runs normally on GitHub's checks.
4. On `joinwind-custom` the test `test_area_attributes_do_not_expose_positions` is skipped on purpose: this branch keeps the zone position and address as attributes, the PRs do not.

Every new feature comes with its own tests, in a new file (so there are no conflicts with the other PRs).

## Pending and ideas

- Follow PRs 180–186 and the maintainer's replies (the owner pastes the comments). PR 163 (another author) conflicts with 181 and 182.
- Propose the local additions not yet sent, one PR each, with the same no-conflict method (postponed by the owner).
- Possible additions to the documentation (186): no quarterly summaries, service sub-features carry no extra data.
- Not done by choice: lock/unlock buttons (service 878 is declared), send-destination to the car (880).
- Warning lamps have only been seen all off: the "on" path and the meaning of `oilPressureSwitch` (it is 1 when everything is fine) are unconfirmed.

## Where things are

- This repository, branch `joinwind-custom`: the complete code and this file.
- `docs/nissan-eu-api.md`: servers, service IDs, endpoints, data format and advice on testing safely.
- The owner's local folder (outside the repository): dashboard generator, copies of the files in use, notes with the access details.
