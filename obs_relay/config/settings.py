"""
config/settings.py — Central configuration.

Priority, highest first:
    command-line flags  >  environment variables  >  config.yaml  >  defaults

Secure by default (v1.2.0): the API and OSC listen on this machine only
(127.0.0.1). To control OBS from a phone, tablet or another computer, set
api.host / osc.listen_host to 0.0.0.0 — the API then requires api.api_key,
and OSC only accepts messages from the addresses in osc.allowed_hosts.
"""

from __future__ import annotations

import ipaddress
import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class OBSSettings(BaseSettings):
    host: str = Field("localhost", description="OBS WebSocket host")
    port: int = Field(4455, description="OBS WebSocket port")
    password: str = Field("", description="OBS WebSocket password")
    reconnect_interval: float = Field(5.0, description="Seconds between reconnect attempts")
    max_reconnect_attempts: int = Field(10, description="Max reconnect attempts (0=infinite)")

    model_config = SettingsConfigDict(env_prefix="OBS_")


class APISettings(BaseSettings):
    host: str = Field("127.0.0.1", description="API server bind host (127.0.0.1 = this machine only)")
    port: int = Field(8080, description="API server port")
    api_key: Optional[str] = Field(None, description="Bearer token; required when host is not loopback")
    cors_origins: list[str] = Field([], description="Web origins allowed to call the API from a browser")
    log_level: str = Field("info", description="Log level")

    model_config = SettingsConfigDict(env_prefix="API_")


class OSCSettings(BaseSettings):
    enabled: bool = Field(True, description="Enable TouchOSC/OSC listener")
    listen_host: str = Field("127.0.0.1", description="OSC UDP listen host (127.0.0.1 = this machine only)")
    listen_port: int = Field(9000, description="OSC UDP listen port")
    reply_port: int = Field(9001, description="OSC UDP reply/feedback port")
    client_host: str = Field("127.0.0.1", description="Where OSC feedback is sent (your TouchOSC device IP)")
    allowed_hosts: list[str] = Field([], description="Sender IPs allowed to control OBS over OSC; required when listen_host is not loopback")

    model_config = SettingsConfigDict(env_prefix="OSC_")


class PlaylistSettings(BaseSettings):
    directory: Path = Field(Path("playlists"), description="Directory for .m3u playlist files")
    default_playlist: Optional[str] = Field(None, description="Auto-load playlist on startup")
    loop: bool = Field(True, description="Loop playlists by default")
    source_name: str = Field("MediaSource", description="OBS media source name for playlist items")

    model_config = SettingsConfigDict(env_prefix="PLAYLIST_")


class Settings(BaseSettings):
    obs: OBSSettings = Field(default_factory=OBSSettings)
    api: APISettings = Field(default_factory=APISettings)
    osc: OSCSettings = Field(default_factory=OSCSettings)
    playlist: PlaylistSettings = Field(default_factory=PlaylistSettings)
    config_file: Path = Field(Path("config.yaml"), description="Path to YAML config file")

    model_config = SettingsConfigDict(env_prefix="RELAY_")

    @classmethod
    def load(
        cls,
        config_path: Optional[Path] = None,
        overrides: Optional[dict[str, dict]] = None,
    ) -> "Settings":
        """Load settings: defaults < config.yaml < environment < overrides (CLI flags).

        pydantic-settings gives values passed to the constructor priority over
        environment variables, so YAML values are dropped for any field whose
        environment variable is set. Command-line overrides are applied last.
        """
        path = config_path or Path(os.environ.get("RELAY_CONFIG_FILE", "config.yaml"))
        yaml_data: dict = {}

        if path.exists():
            with open(path) as f:
                yaml_data = yaml.safe_load(f) or {}

        overrides = overrides or {}
        sections = {}
        for key, model in (("obs", OBSSettings), ("api", APISettings),
                           ("osc", OSCSettings), ("playlist", PlaylistSettings)):
            prefix = model.model_config.get("env_prefix", "")
            from_yaml = {
                k: v for k, v in (yaml_data.get(key) or {}).items()
                if not _env_is_set(prefix + k)
            }
            # An empty string in YAML for an optional value means "not set".
            from_yaml = {k: v for k, v in from_yaml.items() if not (v == "" and k in ("api_key", "default_playlist"))}
            from_cli = {k: v for k, v in (overrides.get(key) or {}).items() if v is not None}
            sections[key] = model(**{**from_yaml, **from_cli})

        return cls(**sections)

    def security_problems(self) -> list[str]:
        """Reasons the current settings would expose OBS control to the network."""
        problems = []
        if not is_loopback(self.api.host) and not self.api.api_key:
            problems.append(
                f"api.host is {self.api.host}, which other machines can reach, but no api.api_key is set. "
                "Run `python run.py gen-key`, put the key in config.yaml under api.api_key "
                "(or set API_API_KEY), or set api.host to 127.0.0.1."
            )
        if self.osc.enabled and not is_loopback(self.osc.listen_host) and not self.osc.allowed_hosts:
            problems.append(
                f"osc.listen_host is {self.osc.listen_host}, which other machines can reach, but osc.allowed_hosts "
                "is empty. List the IP address of each TouchOSC device under osc.allowed_hosts, "
                "or set osc.listen_host to 127.0.0.1."
            )
        return problems

    def to_yaml(self, path: Path) -> None:
        """Save current settings to YAML."""
        data = {
            "obs": self.obs.model_dump(),
            "api": self.api.model_dump(),
            "osc": self.osc.model_dump(),
            "playlist": {
                **self.playlist.model_dump(),
                "directory": str(self.playlist.directory),
            },
        }
        with open(path, "w") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)


def _env_is_set(name: str) -> bool:
    return any(k.upper() == name.upper() for k in os.environ)


def is_loopback(host: str) -> bool:
    """True if host only accepts connections from this machine."""
    if host in ("localhost", ""):
        return host == "localhost"
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


# Singleton accessor — call get_settings() anywhere in the app
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings.load()
    return _settings


def reload_settings(
    config_path: Optional[Path] = None,
    overrides: Optional[dict[str, dict]] = None,
) -> Settings:
    global _settings
    _settings = Settings.load(config_path, overrides)
    return _settings
