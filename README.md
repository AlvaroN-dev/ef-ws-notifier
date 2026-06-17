# ef-ws-notifier

Servicio nuevo y mínimo (Fase 5). Es la **única salida en tiempo real hacia el
cliente**: consume `emotion.ready` de Kafka y hace **push por WebSocket** al
frontend de la sesión activa.

- WebSocket: `GET /ws?session_id=<uuid>` — el navegador se suscribe a su sesión.
- Consumidor Kafka de `emotion.ready` (vía `ef-shared-kafka`); por cada evento
  hace `hub.push(session_id, data)` a todas las conexiones de esa sesión.
- `GET /healthz`.

Con `WS_NOTIFIER_ENABLED=false` o `KAFKA_ENABLED=false`, el consumidor **no
arranca** (el endpoint WS sigue aceptando conexiones, pero no recibe push), así
que desplegarlo es seguro aunque la Fase 5 aún no esté activa.

## Ejecutar

```bash
pip install -e . -e ../ef-shared-kafka
python -m ef_ws_notifier
```

## Tests

```bash
pip install -e ".[dev]"
pytest
```

> El `ConnectionHub` está desacoplado de FastAPI (acepta cualquier objeto con
> `send_json` async), por eso es testeable sin un socket real.
