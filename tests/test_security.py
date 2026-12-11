"""
tests/test_security.py — secure-by-default behaviour (v1.2.0) and settings priority.
Run with: pytest -v
"""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from obs_relay.config import Settings
from obs_relay.config.settings import is_loopback
from obs_relay.osc.bridge import FilteringDispatcher, OSCBridge, sender_allowed


# ─── Settings priority: CLI > env > config.yaml > defaults ────────────────────

def _yaml(tmp_path, text):
    p = tmp_path / "config.yaml"
    p.write_text(text)
    return p


def test_cli_override_beats_yaml(tmp_path):
    cfg = _yaml(tmp_path, "api:\n  port: 8080\n  host: 127.0.0.1\n")
    s = Settings.load(cfg, {"api": {"port": 8099, "host": None}})
    assert s.api.port == 8099          # flag given → wins
    assert s.api.host == "127.0.0.1"   # flag not given (None) → YAML kept


def test_env_beats_yaml(tmp_path, monkeypatch):
    cfg = _yaml(tmp_path, "api:\n  port: 8080\nobs:\n  host: yaml-host\n")
    monkeypatch.setenv("API_PORT", "8123")
    s = Settings.load(cfg)
    assert s.api.port == 8123
    assert s.obs.host == "yaml-host"


def test_cli_beats_env(tmp_path, monkeypatch):
    cfg = _yaml(tmp_path, "api:\n  port: 8080\n")
    monkeypatch.setenv("API_PORT", "8123")
    s = Settings.load(cfg, {"api": {"port": 8200}})
    assert s.api.port == 8200


def test_empty_api_key_in_yaml_means_unset(tmp_path):
    cfg = _yaml(tmp_path, 'api:\n  api_key: ""\n')
    assert not Settings.load(cfg).api.api_key


# ─── Secure defaults ──────────────────────────────────────────────────────────

def test_defaults_are_local_only():
    s = Settings()
    assert s.api.host == "127.0.0.1"
    assert s.api.cors_origins == []
    assert s.osc.listen_host == "127.0.0.1"
    assert s.osc.client_host == "127.0.0.1"
    assert s.security_problems() == []


def test_network_api_without_key_is_refused(tmp_path):
    cfg = _yaml(tmp_path, 'api:\n  host: "0.0.0.0"\n')
    problems = Settings.load(cfg).security_problems()
    assert any("api.api_key" in p for p in problems)


def test_network_api_with_key_is_allowed(tmp_path):
    cfg = _yaml(tmp_path, 'api:\n  host: "0.0.0.0"\n  api_key: "k"\nosc:\n  enabled: false\n')
    assert Settings.load(cfg).security_problems() == []


def test_network_osc_without_allowlist_is_refused(tmp_path):
    cfg = _yaml(tmp_path, 'osc:\n  listen_host: "0.0.0.0"\n')
    problems = Settings.load(cfg).security_problems()
    assert any("osc.allowed_hosts" in p for p in problems)


@pytest.mark.parametrize("host,expected", [
    ("127.0.0.1", True), ("::1", True), ("localhost", True),
    ("0.0.0.0", False), ("", False), ("192.168.1.10", False), ("my-mac.local", False),
])
def test_is_loopback(host, expected):
    assert is_loopback(host) is expected


# ─── OSC sender allowlist ─────────────────────────────────────────────────────

def test_sender_allowed():
    assert sender_allowed("127.0.0.1", [])
    assert sender_allowed("192.168.1.42", ["192.168.1.42"])
    assert not sender_allowed("192.168.1.99", ["192.168.1.42"])


def test_filtering_dispatcher_drops_unlisted_senders():
    from pythonosc.osc_message_builder import OscMessageBuilder

    hits = []
    d = FilteringDispatcher(["192.168.1.42"])
    d.map("/obs/stream/stop", lambda addr, *a: hits.append(addr))
    packet = OscMessageBuilder(address="/obs/stream/stop").build().dgram

    d.call_handlers_for_packet(packet, ("192.168.1.99", 50000))
    assert hits == []                                   # stranger ignored
    d.call_handlers_for_packet(packet, ("192.168.1.42", 50000))
    assert hits == ["/obs/stream/stop"]                 # listed device obeyed


@pytest.mark.asyncio
async def test_osc_refuses_network_listen_without_allowlist():
    bridge = OSCBridge(listen_host="0.0.0.0", listen_port=0, allowed_hosts=[])
    await bridge.start()
    assert not bridge.is_running()


# ─── REST / WebSocket auth and CORS ───────────────────────────────────────────

def _client(monkeypatch, **api):
    import obs_relay.api.server as server
    import obs_relay.config.settings as settings_mod

    s = Settings()
    for k, v in api.items():
        setattr(s.api, k, v)
    monkeypatch.setattr(settings_mod, "_settings", s)
    fake_obs = MagicMock()
    fake_obs.is_connected.return_value = False
    monkeypatch.setattr(server, "get_obs_client", lambda: fake_obs)
    return TestClient(server.create_app())


def test_key_required_when_set(monkeypatch):
    c = _client(monkeypatch, api_key="secret-key")
    assert c.get("/presets").status_code == 401
    assert c.get("/presets", headers={"Authorization": "Bearer wrong"}).status_code == 403
    ok = c.get("/presets", headers={"Authorization": "Bearer secret-key"})
    assert ok.status_code not in (401, 403)


def test_websocket_rejects_bad_token(monkeypatch):
    from starlette.websockets import WebSocketDisconnect

    c = _client(monkeypatch, api_key="secret-key")
    with pytest.raises(WebSocketDisconnect):
        with c.websocket_connect("/ws?token=wrong") as ws:
            ws.receive_text()


def test_no_cors_by_default(monkeypatch):
    c = _client(monkeypatch)
    r = c.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers


def test_cors_only_for_listed_origin(monkeypatch):
    c = _client(monkeypatch, cors_origins=["https://panel.example"])
    good = c.get("/health", headers={"Origin": "https://panel.example"})
    bad = c.get("/health", headers={"Origin": "https://evil.example"})
    assert good.headers.get("access-control-allow-origin") == "https://panel.example"
    assert "access-control-allow-origin" not in bad.headers
    assert good.headers.get("access-control-allow-credentials") is None
