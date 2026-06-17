"""FastAPI app: a WebSocket endpoint per session + a Kafka consumer that
pushes emotion.ready events to the matching session's sockets.

This is the only real-time path to the client. With WS_NOTIFIER_ENABLED /
KAFKA_ENABLED off, the consumer does not start (the WS endpoint still accepts
connections but receives no pushes).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from ef_ws_notifier.config import WsConfig
from ef_ws_notifier.hub import ConnectionHub

logger = logging.getLogger("ws_notifier")


class _InMemoryDedupe:
    def __init__(self) -> None:
        self._seen: set[tuple[str, str]] = set()

    async def seen(self, consumer: str, event_id: str) -> bool:
        return (consumer, event_id) in self._seen

    async def record(self, consumer: str, event_id: str, session_id: str) -> None:
        self._seen.add((consumer, event_id))


def create_app(config: WsConfig | None = None) -> FastAPI:
    config = config or WsConfig.from_env()
    app = FastAPI(title="EF WebSocket Notifier")
    hub = ConnectionHub()
    app.state.hub = hub
    app.state.config = config
    app.state._consumer_task = None
    app.state._consumer = None

    @app.get("/healthz")
    async def healthz() -> dict:
        return {"status": "ok", "kafka_enabled": config.kafka_enabled}

    @app.websocket("/ws")
    async def ws_endpoint(websocket: WebSocket) -> None:
        session_id = websocket.query_params.get("session_id")
        if not session_id:
            await websocket.close(code=4000)
            return
        await websocket.accept()
        hub.register(session_id, websocket)
        logger.info("ws connected session=%s (total=%d)", session_id, hub.connection_count(session_id))
        try:
            while True:
                # We do not expect client messages; this await detects disconnects.
                await websocket.receive_text()
        except WebSocketDisconnect:
            pass
        finally:
            hub.unregister(session_id, websocket)

    async def _consume() -> None:
        from ef_shared_kafka import TOPIC_EMOTION_READY, IdempotentConsumer

        consumer = IdempotentConsumer(
            bootstrap_servers=config.kafka_bootstrap,
            group_id=config.consumer_group,
            topics=[TOPIC_EMOTION_READY],
            dedupe=_InMemoryDedupe(),
        )
        app.state._consumer = consumer
        await consumer.start()

        async def handler(topic: str, envelope, data) -> None:
            await hub.push(envelope.session_id, {"type": "emotion", **data.model_dump(mode="json")})

        await consumer.run(handler)

    @app.on_event("startup")
    async def _startup() -> None:
        if config.enabled and config.kafka_enabled:
            app.state._consumer_task = asyncio.create_task(_consume())
            logger.info("ws-notifier consuming emotion.ready (group=%s)", config.consumer_group)
        else:
            logger.info("ws-notifier consumer disabled (WS_NOTIFIER_ENABLED/KAFKA_ENABLED off)")

    @app.on_event("shutdown")
    async def _shutdown() -> None:
        if app.state._consumer is not None:
            await app.state._consumer.stop()
        task = app.state._consumer_task
        if task is not None:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    return app
