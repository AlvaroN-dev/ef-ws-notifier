"""Environment-driven config for the WebSocket Notifier (additive)."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class WsConfig:
    enabled: bool
    kafka_enabled: bool
    kafka_bootstrap: str
    consumer_group: str
    host: str
    port: int

    @staticmethod
    def from_env() -> "WsConfig":
        return WsConfig(
            enabled=_bool("WS_NOTIFIER_ENABLED", False),
            kafka_enabled=_bool("KAFKA_ENABLED", False),
            kafka_bootstrap=os.getenv("KAFKA_BOOTSTRAP", "localhost:9092"),
            consumer_group=os.getenv("WS_NOTIFIER_GROUP", "ws-notifier"),
            host=os.getenv("WS_NOTIFIER_HOST", "0.0.0.0"),
            port=int(os.getenv("WS_NOTIFIER_PORT", "8200")),
        )
