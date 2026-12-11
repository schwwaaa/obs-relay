# obs-relay

> Remote OBS Studio control API explorer
> REST API · WebSocket relay · TouchOSC bridge · M3U playlist scheduler

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://python.org)
[![OBS WebSocket 5.x](https://img.shields.io/badge/OBS%20WebSocket-5.x-purple.svg)](https://github.com/obsproject/obs-websocket)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## What it does

_obs-relay_ sits between your control surfaces and OBS Studio. It exposes a REST API and WebSocket endpoint that any device on your network can call to control OBS — switch scenes, manage video playlists, start/stop streams, control audio, and more.

The codebase is also bundled with an API explorer. Think of it as a **Pluto.tv-style channel controller**: define playlists of video files, name each broadcast state (Live, BRB, Standby, Intermission), and switch between them from a phone, tablet, custom controller, or automation script.

```
                   ┌─────────────────────┐
  REST clients ───▶│                     │
  WebSocket   ───▶ │    obs-relay        │──▶ OBS Studio (WebSocket 5.x)
  TouchOSC    ───▶ │  (FastAPI + asyncio)│       ↑ events flow back too
  (UDP OSC)        └─────────────────────┘
                           │
                    Playlist Manager
                   (M3U auto-scheduler)
```

---

## Features

| Feature | Details |
|---|---|
| **Scene control** | Switch scenes, presets, studio mode, transitions |
| **Playlist scheduler** | M3U playlists with **auto-advance** when a video ends |
| **Hot-swap channels** | Switch between playlists mid-show (Pluto.tv style) |
| **WebSocket relay** | Real-time bidirectional control + push events |
| **TouchOSC / OSC** | UDP bridge — build a custom hardware controller |
| **Recording** | Start, stop, pause, resume, status |
| **Audio** | Volume (dB) and mute per source |
| **Transition control** | Set type (Fade/Cut/etc) and duration from API |
| **Preflight validation** | Check all playlist files exist before going live |
| **State persistence** | Survives restarts — resumes playlist position |
| **Auth** | Optional Bearer token for REST + `?token=` for WebSocket |
| **Standalone build** | Single executable via PyInstaller |

---

## Requirements

- **Python 3.10 or higher**
- **OBS Studio 28+** (WebSocket 5.x is built in — no plugin needed)
- macOS, Windows, or Linux

---

## Installation

### 1. Clone the repo

```bash
git clone https://github.com/schwwaaa/obs-relay.git
cd obs-relay
```

> **No Python?** Download a ready-to-run program for macOS, Windows or Linux from
> [Releases](https://github.com/schwwaaa/obs-relay/releases) and use it in place of `python run.py`
> in every command below.

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

Or manually:

```bash
pip install fastapi "uvicorn[standard]" websockets obs-websocket-py python-osc \
            pydantic pydantic-settings aiofiles httpx rich typer \
            python-multipart pyyaml apscheduler
```

> **Recommended — use a virtual environment:**
> ```bash
> python -m venv .venv
> source .venv/bin/activate      # macOS/Linux
> .venv\Scripts\activate         # Windows
> pip install -r requirements.txt
> ```

### 3. (Optional) Install the package for the `obs-relay` command

```bash
pip install -e .
```

> **If `obs-relay` command is not found on macOS/zsh** — use `python run.py` instead.
> It always works without any PATH setup. Or add pip's script dir to your shell:
> ```bash
> echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
> ```

---

## OBS Setup

1. Open OBS Studio
2. Go to **Tools → WebSocket Server Settings**
3. **Enable** the WebSocket server
4. Set port: **4455**
5. Set a password (recommended)
6. Click OK

> **Important for playlists:** Create a **Media Source** input in your scene named
> `MediaSource` (or whatever you set in `config.yaml` under `playlist.source_name`).
> obs-relay controls playlist playback by swapping files into this source.

---

## Quick Start

### 1. Generate your config

```bash
python run.py init-config
```

Edit `config.yaml` — at minimum set your OBS password:

```yaml
obs:
  password: "your_obs_password_here"
```

### 2. Test the connection

```bash
python run.py check --password your_obs_password_here
```

You should see your OBS version, scene list, and current transition.

### 3. Start the relay

```bash
python run.py start
```

Or with inline flags (no config file needed):

```bash
python run.py start --obs-password mypassword --port 8080
```

### 4. Verify

```bash
curl http://localhost:8080/health
```

```json
{"status": "ok", "obs_connected": true, "ws_clients": 0, "osc_active": true, "version": "1.2.0"}
```

Interactive API docs: **http://localhost:8080/docs**

---

## Playlists — How They Work

A playlist is a `.m3u` file containing a list of video paths. When you activate a playlist, obs-relay loads the **first file** into your OBS Media Source. When that video finishes, OBS fires a `MediaInputPlaybackEnded` event — obs-relay catches it and automatically loads the next file. No polling, no timers.

Drop `.m3u` files into the `playlists/` folder. They load automatically on startup.

### M3U format

```m3u
#EXTM3U

#EXTINF:15,Intro Bumper
/absolute/path/to/intro.mp4

#EXTINF:3600,Main Content Block
/absolute/path/to/episode-01.mp4

#EXTINF:-1,Outro (unknown duration)
/absolute/path/to/outro.mp4
```

> **Always use absolute paths.** OBS resolves paths from its own working directory.

### Trim in/out points (optional)

```m3u
#EXTINF:30,Bumper (trimmed from a longer file)
#EXTVLCOPT:start-time=120.0
#EXTVLCOPT:stop-time=150.0
/media/long-video.mp4
```

### Before going live — preflight check

```bash
python run.py validate-playlists
```

```
✓ main:         6/6 files OK
✗ friday-show:  1 missing
    → /media/episode-03.mp4
```

---

## Common Commands

```bash
# Check what scenes OBS has
curl http://localhost:8080/obs/scenes

# Switch to a scene immediately
curl -X POST http://localhost:8080/obs/scene/Live

# Activate a preset (scene switch + side effects)
curl -X POST http://localhost:8080/presets/brb/activate

# Load and start a playlist
curl -X POST http://localhost:8080/playlists/main/activate

# Advance to next track manually
curl -X POST http://localhost:8080/playlists/next

# Set transition to a 500ms fade
curl -X POST http://localhost:8080/obs/transition \
  -H "Content-Type: application/json" \
  -d '{"name": "Fade", "duration_ms": 500}'

# Start/stop streaming
curl -X POST http://localhost:8080/obs/stream/start
curl -X POST http://localhost:8080/obs/stream/stop

# Start/stop recording
curl -X POST http://localhost:8080/obs/record/start
curl -X POST http://localhost:8080/obs/record/stop

# Mute/unmute a source
curl -X POST http://localhost:8080/obs/source/Mic/mute \
  -H "Content-Type: application/json" \
  -d '{"muted": true}'

# Check recording status
curl http://localhost:8080/obs/record/status

# Validate all playlists
curl http://localhost:8080/playlists/validate
```

---

## WebSocket

Connect to `ws://localhost:8080/ws` (add `?token=YOUR_KEY` if auth is enabled).

### Send commands

```json
{"cmd": "activate_preset",   "params": {"name": "brb"}}
{"cmd": "switch_scene",      "params": {"scene_name": "Live"}}
{"cmd": "playlist_activate", "params": {"name": "main"}}
{"cmd": "playlist_next"}
{"cmd": "playlist_prev"}
{"cmd": "playlist_seek",     "params": {"position": 3}}
{"cmd": "stream_start"}
{"cmd": "stream_stop"}
{"cmd": "record_start"}
{"cmd": "record_stop"}
{"cmd": "set_transition",    "params": {"name": "Fade", "duration_ms": 300}}
{"cmd": "get_status"}
```

### Events pushed to all clients

```json
{"event": "scene_switched",         "data": {"scene": "BRB"}}
{"event": "scene_changed_external", "data": {"scene": "Live"}}
{"event": "preset_activated",       "data": {"preset": "brb", "actions": [...]}}
{"event": "playlist_activated",     "data": {"playlist": "main", "track": "Intro"}}
{"event": "track_changed",          "data": {"track": "Content Block 2", "status": "advanced"}}
{"event": "stream_started",         "data": {"status": "streaming_started"}}
{"event": "recording_started",      "data": {"status": "recording_started"}}
```

`scene_changed_external` fires whenever the scene is changed from the OBS UI or another client — keeps all connected panels in sync.

---

## Scene Presets

Presets are named broadcast states. Built-in defaults:

| Preset | OBS Scene | Side effects |
|---|---|---|
| `live` | Live | — |
| `brb` | BRB | Auto-mutes Mic |
| `standby` | Standby | — |
| `intermission` | Intermission | Activates intermission playlist |
| `end_card` | EndCard | — |

Configure scene names in `config.yaml` to match your OBS setup. Activate:

```bash
curl -X POST http://localhost:8080/presets/live/activate
```

---

## TouchOSC / OSC

obs-relay listens on UDP port 9000 and sends feedback on port 9001.

**TouchOSC device setup:**
1. TouchOSC → Connections → OSC
2. Host: your server's IP
3. Send port: `9000` / Receive port: `9001`
4. In `config.yaml`, let that device in (see [Security](#security)):
   ```yaml
   osc:
     listen_host: "0.0.0.0"
     client_host: "192.168.1.42"     # your device's IP: feedback goes only to it
     allowed_hosts: ["192.168.1.42"] # only this device can control OBS
   ```

See the **[API and OSC reference](https://obsrelay.schwwaaa.net/docs.html)** for the full OSC address map.

---

## Security

**Out of the box, obs-relay only accepts control from the computer it runs on.**
The API listens on `127.0.0.1`, no web page on another site can call it, and OSC
listens on `127.0.0.1` and sends feedback only to `127.0.0.1`.

To control OBS from a phone, tablet, Stream Deck on another machine, or TouchOSC:

1. Make a key:
   ```bash
   python run.py gen-key
   ```
2. Put it in `config.yaml` and open the API to the network:
   ```yaml
   api:
     host: "0.0.0.0"
     api_key: "the-key-you-just-made"
   ```
3. For TouchOSC, list each device's IP address (OSC can't carry a key):
   ```yaml
   osc:
     listen_host: "0.0.0.0"
     client_host: "192.168.1.42"
     allowed_hosts: ["192.168.1.42"]
   ```

obs-relay **refuses to start** if the API is on the network without a key, or OSC is on
the network without `allowed_hosts`, and tells you which setting to change.

Using the key:

```bash
# REST requests
curl -H "Authorization: Bearer the-key-you-just-made" http://192.168.1.10:8080/obs/scenes

# WebSocket
wscat -c "ws://192.168.1.10:8080/ws?token=the-key-you-just-made"
```

To let a web control panel hosted elsewhere call the API from a browser, list its address:
`cors_origins: ["https://panel.example.com"]`.

Never put obs-relay directly on the public internet; use a VPN such as Tailscale to reach it remotely.

---

## Configuration Reference

```yaml
obs:
  host: localhost
  port: 4455
  password: ""
  reconnect_interval: 5.0
  max_reconnect_attempts: 0     # 0 = infinite

api:
  host: "127.0.0.1"               # "0.0.0.0" for other devices (needs api_key)
  port: 8080
  api_key: ""                     # python run.py gen-key
  cors_origins: []                # web pages allowed to call the API
  log_level: info

osc:
  enabled: true
  listen_host: "127.0.0.1"        # "0.0.0.0" for TouchOSC (needs allowed_hosts)
  listen_port: 9000
  reply_port: 9001
  client_host: "127.0.0.1"        # your TouchOSC device's IP
  allowed_hosts: []               # IPs allowed to control OBS over OSC

playlist:
  directory: playlists
  default_playlist: ""            # e.g. "main" to auto-load
  loop: true
  source_name: MediaSource        # must match your OBS source name
```

All values can be set as environment variables: `OBS_PASSWORD=x API_PORT=8080 python run.py start`

**Which value wins:** command-line flags, then environment variables, then `config.yaml`, then the defaults above.

---

## CLI Reference

```
python run.py start                  Start the server
python run.py gen-key                Print a new random API key
python run.py init-config            Create config.yaml
python run.py check                  Test OBS connection
python run.py list-presets           Show scene presets
python run.py validate-playlists     Check all playlist files exist
python run.py build-standalone       Build standalone exe (needs pyinstaller)
```

---

## Troubleshooting

**`obs-relay: command not found`**  
Use `python run.py start` — it always works. See [Installation](#installation) for the PATH fix.

**OBS keeps reconnecting**  
- WebSocket must be enabled in OBS: Tools → WebSocket Server Settings  
- Check the password is exact (case-sensitive)  
- Run `python run.py check --password yourpassword` to isolate the issue  

**Playlist not auto-advancing**  
- The OBS Media Source must be named exactly as `playlist.source_name` (default: `MediaSource`)  
- Confirm with `GET /playlists/status` → `auto_advance` should be `true`  
- Check `GET /obs/source/MediaSource/media` to see if OBS is playing the file  

**Videos not loading / black screen**  
- Use **absolute paths** in `.m3u` files  
- Run `python run.py validate-playlists` to find missing files  
- Confirm the file format is supported by OBS (mp4, mov, mkv, etc.)  

**WebSocket drops immediately with auth enabled**  
- Connect as: `ws://host:8080/ws?token=YOUR_API_KEY`  

**TouchOSC not receiving feedback**  
- Set `osc.client_host` to your specific device IP (not broadcast)  
- Send `/obs/state/query` with value `1.0` to trigger a state broadcast  

---

## Roadmap

- [ ] Scheduled cue queue / show rundown
- [ ] HTTPS/TLS for internet-facing deployments  
- [ ] Web control panel UI  
- [ ] Multi-OBS support (backup failover)  
- [ ] Log rotation to file  

---

## Project Structure

```
obs-relay/
├── run.py                   Direct launcher (no install needed)
├── config.yaml.example      Copy to config.yaml (config.yaml is not committed)
├── requirements.txt         Dependencies
├── requirements-dev.txt     + test and build tools
├── pyproject.toml           Package metadata
├── playlists/               Drop .m3u files here
├── index.html, docs.html, GETTING_STARTED.html   Website (obsrelay.schwwaaa.net)
├── obs_relay/
│   ├── main.py              CLI + app assembly
│   ├── config/              Settings (pydantic + YAML + env)
│   ├── core/                OBS WebSocket client
│   ├── api/                 FastAPI REST + WebSocket
│   ├── osc/                 TouchOSC / OSC bridge
│   ├── playlist/            M3U parser + auto-advance
│   └── scenes/              Scene presets
├── scripts/
│   └── build.py             PyInstaller helper
├── tests/
│   ├── test_core.py
│   └── test_security.py
└── .github/workflows/       CI tests; release builds on version tags
```

---

## Contributing

1. Fork the repo  
2. Create a branch: `git checkout -b feature/my-feature`  
3. Install test tools and run the tests: `pip install -r requirements-dev.txt && pytest -v`  
4. Open a pull request  

---

<p align="center">
  <img width="20%" height="20%" src="https://ko-fi.com/img/githubbutton_sm.svg">
    <a href="https://ko-fi.com/F1F71V9CQG"></a>
  <img>
</p>


## License

MIT — see [LICENSE](LICENSE).

Built on [obs-websocket-py](https://github.com/obsproject/obs-websocket) and [FastAPI](https://fastapi.tiangolo.com/).  
Part of the **drop-zone-ops** broadcast toolchain.
