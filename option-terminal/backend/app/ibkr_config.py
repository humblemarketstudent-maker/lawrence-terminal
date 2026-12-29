"""IBKR connection settings. Defaults to TWS paper trading on localhost:7497."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).resolve().parents[1] / "ibkr-config.json"

TRANSPORTS = ("cpgateway", "tws")


@dataclass
class IbkrConfig:
    transport: str = "tws"
    host: str = "127.0.0.1"
    port: int = 7497
    client_id: int = 19
    scheme: str = "https"

    def label(self) -> str:
        if self.transport == "tws":
            session = "paper" if self.port == 7497 else "live" if self.port == 7496 else "TWS"
            if session == "TWS":
                return f"TWS {self.host}:{self.port}"
            return f"TWS {session} {self.host}:{self.port}"
        return f"Client Portal Gateway {self.host}:{self.port}"

    def as_dict(self) -> dict[str, Any]:
        return {
            "transport": self.transport,
            "host": self.host,
            "port": self.port,
            "clientId": self.client_id,
            "scheme": self.scheme,
            "label": self.label(),
        }


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not str(raw).strip():
        return default
    try:
        return int(str(raw).strip())
    except ValueError:
        return default


def defaults() -> IbkrConfig:
    transport = (os.getenv("IBKR_TRANSPORT") or "tws").strip().lower()
    if transport not in TRANSPORTS:
        transport = "tws"
    default_port = 7497 if transport == "tws" else 5000
    scheme = (os.getenv("IBKR_SCHEME") or "https").strip().lower()
    if scheme not in {"http", "https"}:
        scheme = "https"
    return IbkrConfig(
        transport=transport,
        host=(os.getenv("IBKR_HOST") or "127.0.0.1").strip() or "127.0.0.1",
        port=_env_int("IBKR_PORT", default_port),
        client_id=_env_int("IBKR_CLIENT_ID", 19),
        scheme=scheme,
    )


def _from_file() -> dict[str, Any]:
    if not CONFIG_PATH.is_file():
        return {}
    try:
        payload = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def load() -> IbkrConfig:
    cfg = defaults()
    saved = _from_file()
    if not saved:
        return cfg
    # Environment variables win when they are set. A saved UI choice fills the rest.
    if not os.getenv("IBKR_TRANSPORT") and saved.get("transport") in TRANSPORTS:
        cfg.transport = str(saved["transport"])
    if not os.getenv("IBKR_HOST") and saved.get("host"):
        cfg.host = str(saved["host"]).strip() or cfg.host
    if not os.getenv("IBKR_PORT") and saved.get("port"):
        try:
            cfg.port = int(saved["port"])
        except (TypeError, ValueError):
            pass
    if not os.getenv("IBKR_CLIENT_ID") and saved.get("clientId"):
        try:
            cfg.client_id = int(saved["clientId"])
        except (TypeError, ValueError):
            pass
    if not os.getenv("IBKR_SCHEME") and saved.get("scheme") in {"http", "https"}:
        cfg.scheme = str(saved["scheme"])
    return cfg


_current = load()


def current() -> IbkrConfig:
    return _current


def update(payload: dict[str, Any]) -> IbkrConfig:
    global _current
    transport = str(payload.get("transport") or _current.transport).strip().lower()
    if transport not in TRANSPORTS:
        raise ValueError("Transport must be cpgateway or tws.")
    host = str(payload.get("host") or _current.host).strip()
    if not host:
        raise ValueError("Host is required.")
    try:
        port = int(payload.get("port") if payload.get("port") is not None else _current.port)
    except (TypeError, ValueError) as exc:
        raise ValueError("Port must be a number.") from exc
    if port < 1 or port > 65535:
        raise ValueError("Port must be between 1 and 65535.")
    client_id = _current.client_id
    if payload.get("clientId") is not None:
        try:
            client_id = int(payload["clientId"])
        except (TypeError, ValueError) as exc:
            raise ValueError("Client id must be a number.") from exc
    scheme = str(payload.get("scheme") or _current.scheme).strip().lower()
    if scheme not in {"http", "https"}:
        scheme = "https"
    _current = IbkrConfig(transport=transport, host=host, port=port, client_id=client_id, scheme=scheme)
    try:
        CONFIG_PATH.write_text(json.dumps(asdict(_current), indent=2), encoding="utf-8")
    except OSError:
        pass
    return _current
