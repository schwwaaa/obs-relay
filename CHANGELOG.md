# Changelog

All notable changes to obs-relay are documented here.

---

## [1.2.0] — 2026-12-11

### Security — secure by default
- **The API now listens on `127.0.0.1` (this computer only) by default**, not `0.0.0.0`.
- **obs-relay refuses to start** when the API is reachable from the network without `api.api_key`, or OSC is reachable without `osc.allowed_hosts`, and says which setting to change.
- **No cross-site browser access by default:** `api.cors_origins` is empty; listed origins no longer get credentials.
- **OSC only obeys listed devices:** new `osc.allowed_hosts`; messages from other addresses are dropped and logged once.
- **OSC feedback goes to `127.0.0.1` by default**, not a network-wide broadcast.
- API keys are compared in constant time.
- New `gen-key` command prints a random key.

### Fixed
- **Command-line flags now win** over environment variables and `config.yaml` (previously `--port 8099` was ignored when `config.yaml` set a port). Environment variables now also beat `config.yaml`, as documented.
- **`pip install .` and package builds work:** `pyproject.toml` named a build backend that doesn't exist.
- Version is now one value (`obs_relay.__version__`) used by the CLI, API and package; `pyproject.toml` said 1.0.0.
- PyInstaller build bundles `config.yaml.example` and the overlay module, and works on Windows.

### Changed
- `config.yaml` and `playlist_state.json` are no longer tracked: copy `config.yaml.example` to `config.yaml` (or run `init-config`). **If you edited `config.yaml` in your clone, copy it somewhere safe before pulling.**
- `requirements-dev.txt` lists the test tools (`pytest-asyncio` was missing, so half the tests failed).
- Tests run in GitHub Actions on macOS, Windows and Linux; pushing a `v*` tag builds standalone programs and the Python package and publishes a GitHub Release.

---

## [1.1.0] — 2026-02-24

### Added
- **Auto-advance playlists** — OBS `MediaInputPlaybackEnded` event now automatically advances to the next track when a video finishes. No more manual `/playlists/next` calls for unattended playback.
- **State persistence** — active playlist and position saved to `playlist_state.json` on every track change. Server restores position automatically after a restart or crash.
- **Preflight validation** — `GET /playlists/validate` and `python run.py validate-playlists` check all files exist before going live.
- **Recording endpoints** — `POST /obs/record/start`, `/stop`, `/pause`, `/resume` and `GET /obs/record/status` (were previously dead code).
- **Transition control** — `GET/POST /obs/transition` to set type (Fade, Cut, Stinger, etc.) and duration in milliseconds from the API.
- **WebSocket auth** — `?token=` query param on `/ws` endpoint. Required when `api.api_key` is set.
- **OBS scene-change passthrough** — `CurrentProgramSceneChanged` event forwarded to all WebSocket clients and OSC as `scene_changed_external`. Keeps control panels in sync when scene is changed directly in OBS UI.
- **Media source status** — `GET /obs/source/{name}/media` returns playback state, cursor, and duration.
- **`/healthz` endpoint** — returns HTTP 503 when OBS is disconnected. Designed for uptime monitoring tools.
- **Auto-advance toggle** — `POST /playlists/auto-advance` to enable/disable at runtime.
- **EXTVLCOPT trim support** — M3U parser now reads `#EXTVLCOPT:start-time` and `stop-time` directives.
- **`validate-playlists` CLI command** — preflight check from the command line.
- **`playlist_prev` and `playlist_seek` WebSocket commands**.
- `requirements.txt`, `LICENSE`, `.gitignore`, `config.yaml.example`, `CHANGELOG.md`.

### Fixed
- `set_media_source` now sets `looping: false` by default — obs-relay handles advancement via the event bus instead of OBS internal looping.
- WebSocket endpoint sends initial state on connect.
- Recording `stop_recording` now returns `output_path` from OBS.

### Changed
- Version bumped to `1.1.0`.
- `obs_relay/__init__.py` version string updated.

---

## [1.0.0] — 2026-02-23

### Initial release
- FastAPI REST API with full OBS control surface
- WebSocket relay with command routing and broadcast events
- M3U playlist parser and manager
- Scene preset system (live, brb, standby, intermission, end_card)
- TouchOSC / OSC UDP bridge
- Auto-reconnect to OBS on disconnect
- Pydantic settings with YAML + env var override
- PyInstaller standalone build support
- Typer CLI (start, init-config, check, list-presets, build-standalone)
